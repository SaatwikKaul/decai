from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver

from src.analysis.decomposition import (
    build_bounded_analysis_query_specs,
    derive_deterministic_findings,
)
from src.analysis.evidence_synthesis import synthesize_evidence_findings
from src.analysis.question_brief import build_workspace_task_brief
from src.llm.chat_model import build_chat_model_bundle
from src.tools.duckdb_workspace import DuckDBWorkspace, DuckDBWorkspaceError
from src.tools.evidence import dataframe_to_records, package_evidence, records_to_evidence_table
from src.tools.data_loader import DataLoadingError, load_csv_bytes
from src.tools.profiling import profile_dataframe
from src.swarm.runtime import run_swarm_runtime
from src.workflow.state import (
    ExecutionState,
    PendingConfirmationState,
    PlanningState,
    QueryResultArtifact,
    RuntimeState,
    TransformationRecord,
    WorkflowState,
    append_conversation_message,
)


STATE_KEY = "workflow_state"
UPLOADED_FILE_BYTES_KEY = "uploaded_file_bytes"
DUCKDB_WORKSPACE_KEY = "duckdb_workspace"
SWARM_CHECKPOINTER_KEY = "swarm_checkpointer"


class AppController:
    """Thin bridge between Streamlit session state and the API-backed swarm runtime."""

    def __init__(
        self,
        session_state: MutableMapping[str, Any],
        *,
        chat_model: Any | None = None,
        llm_adapter: Any | None = None,
    ) -> None:
        self._session_state = session_state
        if chat_model is not None and llm_adapter is not None:
            self._chat_model = chat_model
            self._llm_adapter = llm_adapter
        elif chat_model is None and llm_adapter is None:
            self._chat_model, self._llm_adapter = build_chat_model_bundle()
        else:
            raise ValueError(
                "AppController requires both `chat_model` and `llm_adapter` when overriding the default API-backed model bundle."
            )
        self._ensure_state()

    def get_state(self) -> WorkflowState:
        raw_state = self._session_state.get(STATE_KEY)
        if isinstance(raw_state, WorkflowState):
            return raw_state
        if isinstance(raw_state, dict):
            state = WorkflowState.model_validate(raw_state)
            self._session_state[STATE_KEY] = state
            return state
        state = WorkflowState()
        self._session_state[STATE_KEY] = state
        return state

    def get_model_name(self) -> str:
        return getattr(self._llm_adapter, "model_name", "api-model")

    def save_state(self, state: WorkflowState) -> WorkflowState:
        self._session_state[STATE_KEY] = state
        return state

    def sync_uploaded_file(self, uploaded_file: Any | None) -> WorkflowState:
        state = self.get_state()

        if uploaded_file is None:
            if state.input.uploaded_file_name is not None:
                self._session_state.pop(UPLOADED_FILE_BYTES_KEY, None)
                self._clear_duckdb_workspace()
                self._clear_swarm_checkpointer()
                state.input.uploaded_file_name = None
                state.input.uploaded_file_size = None
                self._reset_dataset_context(state)
                self._reset_run_state(state)
            return self.save_state(state)

        file_bytes = uploaded_file.getvalue()
        previous_bytes = self._session_state.get(UPLOADED_FILE_BYTES_KEY)
        file_changed = (
            previous_bytes != file_bytes
            or state.input.uploaded_file_name != uploaded_file.name
        )

        self._session_state[UPLOADED_FILE_BYTES_KEY] = file_bytes
        state.input.uploaded_file_name = uploaded_file.name
        state.input.uploaded_file_size = len(file_bytes)

        if file_changed:
            self._clear_duckdb_workspace()
            self._clear_swarm_checkpointer()
            self._reset_dataset_context(state)
            self._reset_run_state(state)

        return self.save_state(state)

    def sync_inputs(self, uploaded_file: Any | None, question: str) -> WorkflowState:
        state = self.sync_uploaded_file(uploaded_file)
        state.input.user_question = question
        return self.save_state(state)

    def ensure_dataset_profile(self) -> WorkflowState:
        state = self.get_state()

        if not state.input.uploaded_file_name:
            self._reset_dataset_context(state)
            return self.save_state(state)

        if (
            state.data_context.dataset_loaded
            and state.data_context.schema_summary is not None
            and state.data_context.dataset_profile is not None
            and state.data_context.load_error is None
            and state.data_context.duckdb_ready
            and self.get_duckdb_workspace() is not None
        ):
            return state

        raw_bytes = self._session_state.get(UPLOADED_FILE_BYTES_KEY)
        if not isinstance(raw_bytes, (bytes, bytearray)):
            self._reset_dataset_context(state)
            state.data_context.load_error = (
                "The uploaded CSV is no longer available in session state. Re-upload the file."
            )
            return self.save_state(state)

        try:
            dataframe = load_csv_bytes(bytes(raw_bytes), file_name=state.input.uploaded_file_name)
            schema_summary, dataset_profile = profile_dataframe(dataframe)
            duckdb_workspace = self._get_or_create_duckdb_workspace(force_new=not state.data_context.duckdb_ready)
            workspace_info = duckdb_workspace.initialize_from_dataframe(
                dataframe,
                file_name=state.input.uploaded_file_name,
            )
        except DataLoadingError as exc:
            self._reset_dataset_context(state)
            state.data_context.load_error = str(exc)
            return self.save_state(state)
        except DuckDBWorkspaceError as exc:
            self._reset_dataset_context(state)
            state.data_context.load_error = str(exc)
            return self.save_state(state)

        state.data_context.dataset_loaded = True
        state.data_context.load_error = None
        state.data_context.schema_summary = schema_summary
        state.data_context.dataset_profile = dataset_profile
        state.data_context.duckdb_ready = True
        state.data_context.source_table_name = workspace_info.source_table_name
        state.data_context.working_table_name = workspace_info.working_table_name
        state.data_context.working_table_version = workspace_info.working_table_version
        return self.save_state(state)

    def submit_user_message(self, message: str) -> WorkflowState:
        state = self.ensure_dataset_profile()
        message_text = message.strip()

        if not message_text:
            return state

        state.input.user_question = message_text
        state.runtime.turn_count += 1
        append_conversation_message(state, role="user", content=message_text)

        if state.pending_confirmation is not None:
            state = self._handle_pending_confirmation_turn(state, message_text)
            return self.save_state(state)

        turn_result = run_swarm_runtime(
            state,
            chat_model=self._chat_model,
            llm_adapter=self._llm_adapter,
            duckdb_workspace=self.get_duckdb_workspace(),
            checkpointer=self._get_or_create_swarm_checkpointer(),
        )
        updated_state = turn_result.workflow_state
        assistant_response = self._finalize_turn_response(
            updated_state,
            original_response=turn_result.assistant_response,
        )
        append_conversation_message(
            updated_state,
            role="assistant",
            content=assistant_response,
            agent=updated_state.runtime.active_agent or updated_state.runtime.last_completed_agent,
        )
        return self.save_state(updated_state)

    def run_workflow_shell(self) -> WorkflowState:
        state = self.get_state()
        if not state.input.user_question.strip():
            return state
        return self.submit_user_message(state.input.user_question)

    def _ensure_state(self) -> None:
        if STATE_KEY not in self._session_state:
            self._session_state[STATE_KEY] = WorkflowState()

    def get_duckdb_workspace(self) -> DuckDBWorkspace | None:
        workspace = self._session_state.get(DUCKDB_WORKSPACE_KEY)
        if isinstance(workspace, DuckDBWorkspace):
            return workspace
        return None

    def _get_or_create_swarm_checkpointer(self) -> InMemorySaver:
        checkpointer = self._session_state.get(SWARM_CHECKPOINTER_KEY)
        if isinstance(checkpointer, InMemorySaver):
            return checkpointer

        checkpointer = InMemorySaver()
        self._session_state[SWARM_CHECKPOINTER_KEY] = checkpointer
        return checkpointer

    def _get_or_create_duckdb_workspace(self, *, force_new: bool = False) -> DuckDBWorkspace:
        workspace = None if force_new else self.get_duckdb_workspace()
        if workspace is not None:
            return workspace

        if force_new:
            self._clear_duckdb_workspace()

        workspace = DuckDBWorkspace.create_default()
        self._session_state[DUCKDB_WORKSPACE_KEY] = workspace
        return workspace

    def _clear_duckdb_workspace(self) -> None:
        workspace = self._session_state.pop(DUCKDB_WORKSPACE_KEY, None)
        if isinstance(workspace, DuckDBWorkspace):
            workspace.close()

    def _clear_swarm_checkpointer(self) -> None:
        self._session_state.pop(SWARM_CHECKPOINTER_KEY, None)

    @staticmethod
    def _reset_dataset_context(state: WorkflowState) -> None:
        state.data_context.dataset_loaded = False
        state.data_context.load_error = None
        state.data_context.schema_summary = None
        state.data_context.dataset_profile = None
        state.data_context.duckdb_ready = False
        state.data_context.source_table_name = None
        state.data_context.working_table_name = None
        state.data_context.working_table_version = 0

    @staticmethod
    def _reset_run_state(state: WorkflowState) -> None:
        state.planning = PlanningState()
        state.execution = ExecutionState()
        state.runtime = RuntimeState()
        state.conversation.messages = []
        state.pending_confirmation = None
        state.status = "idle"
        state.errors = []

    @staticmethod
    def _should_preserve_active_owner(state: WorkflowState) -> bool:
        return state.status == "running" and state.runtime.active_agent is not None

    def _handle_pending_confirmation_turn(
        self,
        state: WorkflowState,
        user_message: str,
    ) -> WorkflowState:
        pending = state.pending_confirmation
        if pending is None:
            return state

        normalized = user_message.strip().lower()
        if normalized in {"yes", "y", "approve", "approved", "proceed", "do it", "apply it", "apply"}:
            self._clear_swarm_checkpointer()
            return self._apply_pending_transformation(state, pending)
        if normalized in {"no", "n", "cancel", "stop", "don't", "do not", "nope"}:
            self._clear_swarm_checkpointer()
            state.pending_confirmation = None
            append_conversation_message(
                state,
                role="assistant",
                content="Understood. I did not apply the pending transformation.",
                agent=pending.requested_by,
            )
            return state

        append_conversation_message(
            state,
            role="assistant",
            content=f"{pending.prompt} Please reply with `yes` or `no`.",
            agent=pending.requested_by,
        )
        return state

    def _apply_pending_transformation(
        self,
        state: WorkflowState,
        pending: PendingConfirmationState,
    ) -> WorkflowState:
        if pending.action_name != "apply_working_table_transformation":
            state.pending_confirmation = None
            append_conversation_message(
                state,
                role="assistant",
                content="The pending action could not be applied because it is no longer supported.",
                agent=pending.requested_by,
            )
            return state

        workspace = self.get_duckdb_workspace()
        if workspace is None:
            state.pending_confirmation = None
            state.errors.append("The live DuckDB workspace is no longer available.")
            append_conversation_message(
                state,
                role="assistant",
                content="The DuckDB workspace is no longer available, so I could not apply the pending transformation.",
                agent=pending.requested_by,
            )
            return state

        source_table_name = str(pending.payload["source_table_name"])
        sql = str(pending.payload["sql"])
        result = workspace.apply_working_table_transformation(
            sql,
            source_table_name=source_table_name,
            current_working_version=state.data_context.working_table_version,
            allowed_table_names=[source_table_name],
        )
        transformed_frame = workspace.execute_read_only_sql(
            f'SELECT * FROM "{result.working_table_name}"'
        )
        schema_summary, dataset_profile = profile_dataframe(transformed_frame)

        state.data_context.schema_summary = schema_summary
        state.data_context.dataset_profile = dataset_profile
        state.data_context.working_table_name = result.working_table_name
        state.data_context.working_table_version = result.working_table_version
        state.pending_confirmation = None
        state.status = "running"
        state.runtime.active_agent = pending.requested_by
        state.execution.transformation_history.append(
            TransformationRecord(
                version=result.working_table_version,
                agent=pending.requested_by,
                action=str(
                    pending.payload.get("transformation_action")
                    or "apply_working_table_transformation"
                ),
                description=str(
                    pending.payload.get("summary")
                    or "Applied a working-table transformation."
                ),
                source_table_name=source_table_name,
                target_table_name=result.working_table_name,
            )
        )
        append_conversation_message(
            state,
            role="assistant",
            content=(
                f"Applied the requested transformation. The working dataset is now "
                f"`{result.working_table_name}` at version `{result.working_table_version}`."
            ),
            agent=pending.requested_by,
        )
        return state

    def _finalize_turn_response(
        self,
        state: WorkflowState,
        *,
        original_response: str,
    ) -> str:
        display_intent = _looks_like_display_intent(state.input.user_question)
        analysis_intent = _looks_like_analysis_intent(state.input.user_question)

        if display_intent:
            display_response = _build_display_response(state)
            if display_response is not None:
                return display_response

        if analysis_intent and _has_sufficient_evidence_for_answer(state):
            self._supplement_analysis_evidence(state)
            if not state.execution.insight_summaries:
                self._synthesize_workspace_findings(state)
            grounded_response = _build_grounded_analysis_response(state)
            if grounded_response is not None:
                return grounded_response

        return original_response

    def _synthesize_workspace_findings(self, state: WorkflowState) -> None:
        if not state.execution.evidence_tables:
            return

        if (
            state.planning.task_brief is None
            and state.data_context.schema_summary is not None
            and state.data_context.dataset_profile is not None
        ):
            try:
                state.planning.task_brief = build_workspace_task_brief(
                    question=state.input.user_question,
                    schema_summary=state.data_context.schema_summary,
                    dataset_profile=state.data_context.dataset_profile,
                    llm_provider=self._llm_adapter,
                )
            except Exception:
                return

        if state.planning.task_brief is None:
            return

        packaged_evidence = package_evidence(
            state.execution.evidence_tables,
            state.execution.chart_outputs,
        )
        synthesis = synthesize_evidence_findings(
            question=state.input.user_question,
            task_brief=state.planning.task_brief,
            packaged_evidence=packaged_evidence,
            llm_provider=self._llm_adapter,
        )
        state.execution.insight_summaries = synthesis["insight_summaries"]
        state.execution.candidate_conclusion = synthesis["candidate_conclusion"]
        if "synthesize_grounded_findings" not in state.execution.executed_tools:
            state.execution.executed_tools.append("synthesize_grounded_findings")
        state.runtime.last_completed_agent = "analysis"
        state.runtime.completion_note = "Updated grounded findings from the current workspace evidence."

    def _supplement_analysis_evidence(self, state: WorkflowState) -> None:
        workspace = self.get_duckdb_workspace()
        if workspace is None or state.data_context.working_table_name is None:
            return

        if (
            state.planning.task_brief is None
            and state.data_context.schema_summary is not None
            and state.data_context.dataset_profile is not None
        ):
            try:
                state.planning.task_brief = build_workspace_task_brief(
                    question=state.input.user_question,
                    schema_summary=state.data_context.schema_summary,
                    dataset_profile=state.data_context.dataset_profile,
                    llm_provider=self._llm_adapter,
                )
            except Exception:
                pass

        profile = state.data_context.dataset_profile
        if profile is None:
            return

        query_specs = build_bounded_analysis_query_specs(
            question=state.input.user_question,
            working_table_name=state.data_context.working_table_name,
            task_brief=state.planning.task_brief,
            numeric_columns=profile.numeric_columns,
            categorical_columns=profile.categorical_columns,
            likely_time_columns=profile.likely_time_columns,
            existing_goals={result.goal or "" for result in state.execution.query_results},
        )

        for spec in query_specs:
            try:
                query_frame = workspace.execute_read_only_sql(spec.sql)
            except Exception:
                continue
            query_result = _append_query_result_artifact(
                state,
                goal=spec.goal,
                sql=spec.sql,
                target_table=state.data_context.working_table_name,
                query_frame=query_frame,
                total_rows=len(query_frame),
            )
            state.execution.evidence_tables = [
                table
                for table in state.execution.evidence_tables
                if (table.source_result_id or table.title) != (query_result.result_id or spec.title)
            ]
            state.execution.evidence_tables.append(
                records_to_evidence_table(
                    title=spec.title,
                    description=f"Deterministic decomposition result for `{spec.goal}`.",
                    columns=query_result.columns,
                    rows=query_result.preview_rows,
                    source_result_id=query_result.result_id,
                    source_sql_goal=query_result.goal,
                    max_rows=min(8, len(query_result.preview_rows)),
                )
            )

        deterministic_insights, deterministic_conclusion = derive_deterministic_findings(
            state.execution.query_results,
        )
        state.execution.deterministic_findings = deterministic_insights
        if deterministic_conclusion:
            state.execution.candidate_conclusion = deterministic_conclusion


def _looks_like_display_intent(message: str) -> bool:
    lowered = message.lower()
    display_markers = [
        "show me",
        "show ",
        "preview",
        "display",
        "table",
        "rows",
        "new table",
        "yes please show",
    ]
    return any(marker in lowered for marker in display_markers) or lowered.strip() == "yes"


def _looks_like_analysis_intent(message: str) -> bool:
    lowered = message.lower()
    analysis_markers = [
        "summarize",
        "summary",
        "compare",
        "explain",
        "vary",
        "variation",
        "trend",
        "what changed",
        "what stands out",
        "analy",
        "insight",
        "why",
        "how does",
        "how do",
    ]
    return any(marker in lowered for marker in analysis_markers)


def _has_sufficient_evidence_for_answer(state: WorkflowState) -> bool:
    return bool(state.execution.query_results or state.execution.evidence_tables)


def _build_display_response(state: WorkflowState) -> str | None:
    preview = state.execution.tool_outputs.get("active_table_preview")
    if isinstance(preview, dict) and isinstance(preview.get("rows"), list) and preview["rows"]:
        rows = preview["rows"][:8]
        columns = list(rows[0].keys())
        return (
            f"Here is a preview of `{preview.get('table_name', 'the current working table')}`:\n\n"
            f"{_render_markdown_table(columns, rows)}"
        )

    latest_result = _get_latest_query_result(state)
    if latest_result is not None and latest_result.preview_rows:
        return (
            f"Here is a preview of the latest SQL result for `{latest_result.goal or latest_result.result_id}`:\n\n"
            f"{_render_markdown_table(latest_result.columns, latest_result.preview_rows[:8])}"
        )

    latest_evidence_table = next(
        (
            table
            for table in reversed(state.execution.evidence_tables)
            if table.rows and table.columns
        ),
        None,
    )
    if latest_evidence_table is not None:
        return (
            f"Here is a preview from `{latest_evidence_table.title}`:\n\n"
            f"{_render_markdown_table(latest_evidence_table.columns, latest_evidence_table.rows[:8])}"
        )
    return None


def _build_grounded_analysis_response(state: WorkflowState) -> str | None:
    deterministic_insights = [finding.summary for finding in state.execution.deterministic_findings]
    conclusion = state.execution.candidate_conclusion

    if not conclusion:
        return None

    lines = [str(conclusion)]
    combined_insights: list[str] = []
    for insight in [*(deterministic_insights if isinstance(deterministic_insights, list) else []), *state.execution.insight_summaries]:
        if isinstance(insight, str) and insight not in combined_insights:
            combined_insights.append(insight)

    if combined_insights:
        lines.append("")
        lines.extend(f"- {summary}" for summary in combined_insights[:5])

    latest_result = _get_latest_query_result(state)
    if latest_result is not None and latest_result.preview_rows:
        lines.append("")
        lines.append("Latest supporting rows:")
        lines.append(_render_markdown_table(latest_result.columns, latest_result.preview_rows[:5]))

    return "\n".join(lines)


def _get_latest_query_result(state: WorkflowState) -> QueryResultArtifact | None:
    if not state.execution.query_results:
        return None
    return state.execution.query_results[-1]


def _append_query_result_artifact(
    state: WorkflowState,
    *,
    goal: str,
    sql: str,
    target_table: str,
    query_frame: Any,
    total_rows: int,
) -> QueryResultArtifact:
    artifact = QueryResultArtifact(
        result_id=f"query_{uuid4().hex[:8]}",
        goal=goal,
        sql=sql,
        target_table=target_table,
        columns=[str(column) for column in query_frame.columns],
        preview_rows=dataframe_to_records(query_frame),
        preview_row_count=len(query_frame),
        total_row_count=total_rows,
        truncated=total_rows > len(query_frame),
    )
    state.execution.query_results.append(artifact)
    state.execution.last_query_result_id = artifact.result_id
    state.execution.tool_outputs["last_query_result"] = artifact.model_dump(mode="json")
    state.execution.tool_outputs["last_query_result_id"] = artifact.result_id
    state.execution.tool_outputs["query_results"] = [
        result.model_dump(mode="json") for result in state.execution.query_results[-10:]
    ]
    return artifact


def _render_markdown_table(columns: list[str], rows: list[dict[str, Any]]) -> str:
    if not columns:
        return "_No columns available._"
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join("---" for _ in columns) + " |"
    body = []
    for row in rows:
        body.append(
            "| " + " | ".join(_stringify_table_value(row.get(column)) for column in columns) + " |"
        )
    return "\n".join([header, separator, *body])


def _stringify_table_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)
