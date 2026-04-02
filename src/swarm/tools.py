from __future__ import annotations

import re
from uuid import uuid4
from typing import Annotated, Any

import pandas as pd
from langchain.tools import InjectedState, InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.analysis.evidence_synthesis import synthesize_evidence_findings
from src.analysis.question_brief import build_workspace_task_brief, summarize_task_brief
from src.analysis.report_synthesis import generate_workspace_report
from src.tools.chart_prep import prepare_bar_chart_data, prepare_line_chart_data
from src.tools.duckdb_workspace import (
    DuckDBSQLValidationError,
    DuckDBTransformationPreview,
    DuckDBWorkspace,
)
from src.tools.evidence import (
    dataframe_to_evidence_table,
    dataframe_to_records,
    package_evidence,
    records_to_evidence_table,
)
from src.tools.profiling import profile_dataframe
from src.workflow.handoffs import fail_runtime
from src.workflow.state import (
    ChartOutput,
    EvidenceTable,
    ExecutionState,
    PendingConfirmationState,
    QueryResultArtifact,
    SQLQueryRecord,
    SQLRequest,
    TransformationRecord,
    WorkflowState,
)


QUERY_PREVIEW_LIMIT = 200
SAFE_TRANSFORMATION_AGENT = "data_prep"


def create_inspect_schema_tool():
    @tool(
        "inspect_schema_summary",
        description="Inspect the current dataset schema summary from the workspace.",
    )
    def inspect_schema_summary(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        schema = workflow_state.data_context.schema_summary

        if schema is None:
            workflow_state = fail_runtime(
                workflow_state,
                agent="data_prep",
                detail="A schema summary is not available in the workspace yet.",
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="inspect_schema_summary",
                content=workflow_state.errors[-1],
                workflow_state=workflow_state,
            )

        content = (
            f"Schema has {schema.row_count} rows and {schema.column_count} columns. "
            f"Columns: {schema.column_names}"
        )
        _append_executed_tool(workflow_state, "inspect_schema_summary")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="inspect_schema_summary",
            content=content,
            workflow_state=workflow_state,
        )

    return inspect_schema_summary


def create_inspect_profile_tool():
    @tool(
        "inspect_dataset_profile",
        description="Inspect the dataset profile, including likely time, numeric, grouping, and missing-value patterns.",
    )
    def inspect_dataset_profile(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        profile = workflow_state.data_context.dataset_profile

        if profile is None:
            workflow_state = fail_runtime(
                workflow_state,
                agent="data_prep",
                detail="A dataset profile is not available in the workspace yet.",
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="inspect_dataset_profile",
                content=workflow_state.errors[-1],
                workflow_state=workflow_state,
            )

        content = (
            f"Likely time columns: {profile.likely_time_columns}. "
            f"Numeric columns: {profile.numeric_columns}. "
            f"Grouping columns: {profile.categorical_columns}. "
            f"Columns with missing values: {profile.columns_with_missing_values}."
        )
        _append_executed_tool(workflow_state, "inspect_dataset_profile")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="inspect_dataset_profile",
            content=content,
            workflow_state=workflow_state,
        )

    return inspect_dataset_profile


def create_build_task_brief_tool(*, llm_adapter: Any, callbacks: list[Any] | None = None):
    @tool(
        "build_workspace_task_brief",
        description="Build a bounded task brief from the current dataset question, schema, and profile.",
    )
    def build_workspace_task_brief_tool(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]

        validation_error = _validate_question_and_profile(workflow_state, agent="data_prep")
        if validation_error is not None:
            workflow_state = fail_runtime(
                workflow_state,
                agent="data_prep",
                detail=validation_error,
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="build_workspace_task_brief",
                content=workflow_state.errors[-1],
                workflow_state=workflow_state,
            )

        task_brief = build_workspace_task_brief(
            question=workflow_state.input.user_question.strip(),
            schema_summary=workflow_state.data_context.schema_summary,
            dataset_profile=workflow_state.data_context.dataset_profile,
            llm_provider=llm_adapter,
            callbacks=callbacks,
        )
        workflow_state.planning.task_brief = task_brief
        _append_executed_tool(workflow_state, "build_workspace_task_brief")

        if not task_brief.supported:
            workflow_state = fail_runtime(
                workflow_state,
                agent="data_prep",
                detail=task_brief.unsupported_reason
                or "The current question is outside the supported analysis scope.",
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="build_workspace_task_brief",
                content=workflow_state.errors[-1],
                workflow_state=workflow_state,
            )

        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="build_workspace_task_brief",
            content=f"Prepared a workspace task brief. {summarize_task_brief(task_brief)}",
            workflow_state=workflow_state,
        )

    return build_workspace_task_brief_tool


def create_analysis_sql_request_tool():
    @tool(
        "create_analysis_sql_request",
        description="Create a structured read-only analysis SQL request for the current analytical goal.",
    )
    def create_analysis_sql_request(
        goal: str,
        sql: str,
        expected_output: str = "table",
        state: Annotated[Any, InjectedState] = None,
        tool_call_id: Annotated[str, InjectedToolCallId] = "",
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        request = SQLRequest(
            mode="analysis_read_only",
            goal=goal.strip() or "Investigate the current analytical question.",
            sql=sql.strip(),
            expected_output="table",
            requires_confirmation=False,
            target_table=workflow_state.data_context.working_table_name,
        )
        workflow_state.execution.last_sql_request = request
        workflow_state.execution.last_validated_sql_request = None
        workflow_state.execution.tool_outputs["last_sql_request"] = request.model_dump(mode="json")
        _append_executed_tool(workflow_state, "create_analysis_sql_request")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="create_analysis_sql_request",
            content=f"Created an analysis SQL request for goal: {request.goal}",
            workflow_state=workflow_state,
        )

    return create_analysis_sql_request


def create_validate_analysis_sql_request_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "validate_analysis_sql_request",
        description="Validate the most recent structured analysis SQL request for safety, correctness, and read-only policy compliance.",
    )
    def validate_analysis_sql_request(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        request = workflow_state.execution.last_sql_request
        if request is None or request.mode != "analysis_read_only":
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="validate_analysis_sql_request",
                content="Create an analysis SQL request before validation.",
                workflow_state=workflow_state,
            )

        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent="analysis")
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="validate_analysis_sql_request",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        try:
            validated_sql = workspace.validate_read_only_sql(
                request.sql,
                allowed_table_names=workspace.list_tables(),
            )
            workspace.validate_query_compiles(validated_sql)
        except DuckDBSQLValidationError as exc:
            rewritten_sql = _maybe_rewrite_time_column_reference(
                workflow_state=workflow_state,
                sql=request.sql,
            )
            if rewritten_sql is None:
                _append_sql_query_record(
                    workflow_state.execution,
                    goal=request.goal,
                    sql=request.sql,
                    status="failed",
                    target_table=workflow_state.data_context.working_table_name,
                    error=str(exc),
                )
                return _tool_update(
                    state=state,
                    tool_call_id=tool_call_id,
                    tool_name="validate_analysis_sql_request",
                    content=f"Analysis SQL validation failed: {exc}",
                    workflow_state=workflow_state,
                )
            try:
                validated_sql = workspace.validate_read_only_sql(
                    rewritten_sql,
                    allowed_table_names=workspace.list_tables(),
                )
                workspace.validate_query_compiles(validated_sql)
            except Exception as rewrite_exc:
                _append_sql_query_record(
                    workflow_state.execution,
                    goal=request.goal,
                    sql=request.sql,
                    status="failed",
                    target_table=workflow_state.data_context.working_table_name,
                    error=str(rewrite_exc),
                )
                return _tool_update(
                    state=state,
                    tool_call_id=tool_call_id,
                    tool_name="validate_analysis_sql_request",
                    content=f"Analysis SQL validation failed: {rewrite_exc}",
                    workflow_state=workflow_state,
                )
        except Exception as exc:
            rewritten_sql = _maybe_rewrite_time_column_reference(
                workflow_state=workflow_state,
                sql=request.sql,
            )
            if rewritten_sql is None:
                _append_sql_query_record(
                    workflow_state.execution,
                    goal=request.goal,
                    sql=request.sql,
                    status="failed",
                    target_table=workflow_state.data_context.working_table_name,
                    error=str(exc),
                )
                return _tool_update(
                    state=state,
                    tool_call_id=tool_call_id,
                    tool_name="validate_analysis_sql_request",
                    content=f"Analysis SQL failed compilation checks: {exc}",
                    workflow_state=workflow_state,
                )
            try:
                validated_sql = workspace.validate_read_only_sql(
                    rewritten_sql,
                    allowed_table_names=workspace.list_tables(),
                )
                workspace.validate_query_compiles(validated_sql)
            except Exception as rewrite_exc:
                _append_sql_query_record(
                    workflow_state.execution,
                    goal=request.goal,
                    sql=request.sql,
                    status="failed",
                    target_table=workflow_state.data_context.working_table_name,
                    error=str(rewrite_exc),
                )
                return _tool_update(
                    state=state,
                    tool_call_id=tool_call_id,
                    tool_name="validate_analysis_sql_request",
                    content=f"Analysis SQL failed compilation checks: {rewrite_exc}",
                    workflow_state=workflow_state,
                )

        validated_request = request.model_copy(
            update={
                "sql": validated_sql,
                "target_table": workflow_state.data_context.working_table_name,
                "validation_notes": [
                    "Single read-only statement validated.",
                    "Referenced tables and columns compiled successfully in DuckDB.",
                    *(
                        [
                            f"Rewrote `time` to `{workflow_state.data_context.dataset_profile.likely_time_columns[0]}` using the detected likely time column."
                        ]
                        if validated_sql != request.sql
                        and workflow_state.data_context.dataset_profile is not None
                        and len(workflow_state.data_context.dataset_profile.likely_time_columns) == 1
                        else []
                    ),
                ],
                "requires_confirmation": False,
                "materiality": None,
            }
        )
        workflow_state.execution.last_validated_sql_request = validated_request
        workflow_state.execution.tool_outputs["last_validated_sql_request"] = validated_request.model_dump(mode="json")
        _append_sql_query_record(
            workflow_state.execution,
            goal=request.goal,
            sql=validated_sql,
            status="validated",
            target_table=workflow_state.data_context.working_table_name,
        )
        _append_executed_tool(workflow_state, "validate_analysis_sql_request")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="validate_analysis_sql_request",
            content=f"Validated the analysis SQL request for `{workflow_state.data_context.working_table_name}`.",
            workflow_state=workflow_state,
        )

    return validate_analysis_sql_request


def create_run_validated_analysis_sql_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "run_validated_analysis_sql",
        description="Execute the most recent validated analysis SQL request and store result metadata in the workspace.",
    )
    def run_validated_analysis_sql(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        request = workflow_state.execution.last_validated_sql_request
        if request is None or request.mode != "analysis_read_only":
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="run_validated_analysis_sql",
                content="Validate an analysis SQL request before execution.",
                workflow_state=workflow_state,
            )

        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent="analysis")
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="run_validated_analysis_sql",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        try:
            query_frame = workspace.execute_read_only_sql(
                f"SELECT * FROM ({request.sql}) AS query_result LIMIT {QUERY_PREVIEW_LIMIT}"
            )
            count_frame = workspace.execute_read_only_sql(
                f"SELECT COUNT(*) AS total_rows FROM ({request.sql}) AS query_result"
            )
        except Exception as exc:
            _append_sql_query_record(
                workflow_state.execution,
                sql=request.sql,
                status="failed",
                target_table=request.target_table,
                error=str(exc),
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="run_validated_analysis_sql",
                content=f"Analysis SQL execution failed: {exc}",
                workflow_state=workflow_state,
            )

        total_rows = int(count_frame["total_rows"].iloc[0]) if not count_frame.empty else len(query_frame)
        query_result = _store_query_result(
            workflow_state.execution,
            goal=request.goal,
            sql=request.sql,
            target_table=request.target_table,
            query_frame=query_frame,
            total_rows=total_rows,
        )
        _append_sql_query_record(
            workflow_state.execution,
            result_id=query_result.result_id,
            goal=request.goal,
            sql=request.sql,
            status="succeeded",
            target_table=request.target_table,
            row_count=total_rows,
            columns=query_result.columns,
        )
        _append_executed_tool(workflow_state, "run_validated_analysis_sql")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="run_validated_analysis_sql",
            content=(
                f"Executed the validated analysis SQL request successfully. "
                f"Result id: `{query_result.result_id}`. "
                f"Returned {query_result.preview_row_count} preview rows out of {total_rows} total rows. "
                f"Columns: {query_result.columns}. "
                f"Preview: {_format_query_result_preview(query_result)}"
            ),
            workflow_state=workflow_state,
        )

    return run_validated_analysis_sql


def create_transformation_sql_request_tool():
    @tool(
        "create_transformation_sql_request",
        description="Create a structured SQL-backed transformation request for the current working dataset.",
    )
    def create_transformation_sql_request(
        goal: str,
        sql: str,
        materiality: str | None = None,
        state: Annotated[Any, InjectedState] = None,
        tool_call_id: Annotated[str, InjectedToolCallId] = "",
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        normalized_materiality = materiality.strip().lower() if isinstance(materiality, str) else ""
        request = SQLRequest(
            mode="transformation",
            goal=goal.strip() or "Update the current working dataset.",
            sql=sql.strip(),
            expected_output="new_working_table",
            requires_confirmation=normalized_materiality == "guarded",
            materiality=normalized_materiality if normalized_materiality in {"safe", "guarded"} else None,
            target_table=workflow_state.data_context.working_table_name,
        )
        workflow_state.execution.last_sql_request = request
        workflow_state.execution.last_validated_sql_request = None
        workflow_state.execution.tool_outputs["last_sql_request"] = request.model_dump(mode="json")
        _append_executed_tool(workflow_state, "create_transformation_sql_request")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="create_transformation_sql_request",
            content=f"Created a transformation SQL request for goal: {request.goal}",
            workflow_state=workflow_state,
        )

    return create_transformation_sql_request


def create_validate_transformation_sql_request_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "validate_transformation_sql_request",
        description="Validate the most recent structured transformation SQL request for safety, workspace policy, and materiality.",
    )
    def validate_transformation_sql_request(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        request = workflow_state.execution.last_sql_request
        if request is None or request.mode != "transformation":
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="validate_transformation_sql_request",
                content="Create a transformation SQL request before validation.",
                workflow_state=workflow_state,
            )

        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent=SAFE_TRANSFORMATION_AGENT)
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="validate_transformation_sql_request",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        working_table_name = workflow_state.data_context.working_table_name
        try:
            validated_sql = workspace.validate_read_only_sql(
                request.sql,
                allowed_table_names=[working_table_name],
            )
            workspace.validate_query_compiles(validated_sql)
            preview = workspace.preview_working_table_transformation(
                validated_sql,
                source_table_name=working_table_name,
                current_working_version=workflow_state.data_context.working_table_version,
                allowed_table_names=[working_table_name],
            )
        except DuckDBSQLValidationError as exc:
            _append_sql_query_record(
                workflow_state.execution,
                goal=request.goal,
                sql=request.sql,
                status="failed",
                target_table=working_table_name,
                error=str(exc),
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="validate_transformation_sql_request",
                content=f"Transformation SQL validation failed: {exc}",
                workflow_state=workflow_state,
            )
        except Exception as exc:
            _append_sql_query_record(
                workflow_state.execution,
                goal=request.goal,
                sql=request.sql,
                status="failed",
                target_table=working_table_name,
                error=str(exc),
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="validate_transformation_sql_request",
                content=f"Transformation SQL failed compilation checks: {exc}",
                workflow_state=workflow_state,
            )

        materiality = _classify_transformation_materiality(
            request=request,
            preview=preview,
            current_columns=_get_working_table_columns(workspace, workflow_state),
        )
        notes = _build_transformation_validation_notes(preview=preview, materiality=materiality)
        validated_request = request.model_copy(
            update={
                "sql": validated_sql,
                "requires_confirmation": materiality == "guarded",
                "materiality": materiality,
                "target_table": preview.candidate_table_name,
                "validation_notes": notes,
            }
        )
        workflow_state.execution.last_validated_sql_request = validated_request
        workflow_state.execution.tool_outputs["last_validated_sql_request"] = {
            "request": validated_request.model_dump(mode="json"),
            "preview": {
                "candidate_table_name": preview.candidate_table_name,
                "source_row_count": preview.source_row_count,
                "result_row_count": preview.result_row_count,
                "result_columns": preview.result_columns,
            },
        }
        _append_sql_query_record(
            workflow_state.execution,
            goal=request.goal,
            sql=validated_sql,
            status="validated",
            target_table=preview.candidate_table_name,
        )
        _append_executed_tool(workflow_state, "validate_transformation_sql_request")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="validate_transformation_sql_request",
            content=(
                f"Validated the transformation SQL request. "
                f"Materiality: `{materiality}`. "
                f"Candidate working table: `{preview.candidate_table_name}`."
            ),
            workflow_state=workflow_state,
        )

    return validate_transformation_sql_request


def create_apply_validated_transformation_request_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "apply_validated_transformation_request",
        description="Apply the most recent validated transformation request. Safe changes apply immediately; guarded changes create a pending confirmation request.",
    )
    def apply_validated_transformation_request(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        request = workflow_state.execution.last_validated_sql_request
        if request is None or request.mode != "transformation":
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="apply_validated_transformation_request",
                content="Validate a transformation SQL request before applying it.",
                workflow_state=workflow_state,
            )

        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent=SAFE_TRANSFORMATION_AGENT)
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="apply_validated_transformation_request",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        if request.requires_confirmation:
            preview_data = workflow_state.execution.tool_outputs.get("last_validated_sql_request", {})
            preview_info = preview_data.get("preview", {}) if isinstance(preview_data, dict) else {}
            preview = DuckDBTransformationPreview(
                sql=request.sql,
                source_table_name=workflow_state.data_context.working_table_name,
                candidate_table_name=str(preview_info.get("candidate_table_name") or request.target_table or ""),
                source_row_count=int(preview_info.get("source_row_count") or 0),
                result_row_count=int(preview_info.get("result_row_count") or 0),
                result_columns=list(preview_info.get("result_columns") or []),
            )
            confirmation_prompt = _build_transformation_confirmation_prompt(
                preview,
                summary=request.goal,
            )
            workflow_state.pending_confirmation = PendingConfirmationState(
                action_name="apply_working_table_transformation",
                requested_by=SAFE_TRANSFORMATION_AGENT,
                prompt=confirmation_prompt,
                payload={
                    "sql": request.sql,
                    "summary": request.goal,
                    "transformation_action": "sql_transformation",
                    "source_table_name": workflow_state.data_context.working_table_name,
                    "candidate_table_name": preview.candidate_table_name,
                    "source_row_count": preview.source_row_count,
                    "result_row_count": preview.result_row_count,
                    "result_columns": preview.result_columns,
                },
            )
            _append_executed_tool(workflow_state, "apply_validated_transformation_request")
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="apply_validated_transformation_request",
                content=confirmation_prompt,
                workflow_state=workflow_state,
            )

        return _apply_immediate_transformation(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="apply_validated_transformation_request",
            workflow_state=workflow_state,
            workspace=workspace,
            sql=request.sql,
            action="sql_transformation",
            description=request.goal,
        )

    return apply_validated_transformation_request


def create_rename_column_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "rename_working_table_column",
        description="Rename a column in the current working dataset. This is a safe-by-default working-table update and applies immediately.",
    )
    def rename_working_table_column(
        old_name: str,
        new_name: str,
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent=SAFE_TRANSFORMATION_AGENT)
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="rename_working_table_column",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        old_column = old_name.strip()
        new_column = new_name.strip()
        if not old_column or not new_column:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="rename_working_table_column",
                content="Both `old_name` and `new_name` are required.",
                workflow_state=workflow_state,
            )
        if old_column == new_column:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="rename_working_table_column",
                content="The new column name must be different from the current one.",
                workflow_state=workflow_state,
            )

        columns = _get_working_table_columns(workspace, workflow_state)
        if old_column not in columns:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="rename_working_table_column",
                content=f"Column `{old_column}` does not exist in the current working dataset.",
                workflow_state=workflow_state,
            )
        if new_column in columns:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="rename_working_table_column",
                content=f"Column `{new_column}` already exists in the current working dataset.",
                workflow_state=workflow_state,
            )

        select_parts = [
            f'{_quote_identifier(column)} AS {_quote_identifier(new_column)}'
            if column == old_column
            else _quote_identifier(column)
            for column in columns
        ]
        sql = (
            f"SELECT {', '.join(select_parts)} "
            f"FROM {_quote_identifier(workflow_state.data_context.working_table_name)}"
        )
        return _apply_immediate_transformation(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="rename_working_table_column",
            workflow_state=workflow_state,
            workspace=workspace,
            sql=sql,
            action="rename_column",
            description=f"Renamed column `{old_column}` to `{new_column}`.",
        )

    return rename_working_table_column


def create_add_derived_column_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "add_derived_working_table_column",
        description="Add a derived column to the current working dataset using a DuckDB SQL expression. This is a safe-by-default working-table update and applies immediately.",
    )
    def add_derived_working_table_column(
        new_column_name: str,
        expression: str,
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent=SAFE_TRANSFORMATION_AGENT)
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="add_derived_working_table_column",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        new_column = new_column_name.strip()
        derived_expression = expression.strip()
        if not new_column or not derived_expression:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="add_derived_working_table_column",
                content="Both `new_column_name` and `expression` are required.",
                workflow_state=workflow_state,
            )

        columns = _get_working_table_columns(workspace, workflow_state)
        if new_column in columns:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="add_derived_working_table_column",
                content=f"Column `{new_column}` already exists in the current working dataset.",
                workflow_state=workflow_state,
            )

        sql = (
            f"SELECT *, ({derived_expression}) AS {_quote_identifier(new_column)} "
            f"FROM {_quote_identifier(workflow_state.data_context.working_table_name)}"
        )
        return _apply_immediate_transformation(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="add_derived_working_table_column",
            workflow_state=workflow_state,
            workspace=workspace,
            sql=sql,
            action="add_derived_column",
            description=f"Added derived column `{new_column}`.",
        )

    return add_derived_working_table_column


def create_filter_working_table_rows_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "filter_working_table_rows",
        description="Propose filtering the current working dataset with a DuckDB SQL WHERE clause. Because this materially changes rows, it requires confirmation before applying.",
    )
    def filter_working_table_rows(
        where_clause: str,
        summary: str | None = None,
        state: Annotated[Any, InjectedState] = None,
        tool_call_id: Annotated[str, InjectedToolCallId] = "",
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        clause = where_clause.strip()
        if not clause:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="filter_working_table_rows",
                content="A `where_clause` is required.",
                workflow_state=workflow_state,
            )
        sql = (
            f"SELECT * FROM {_quote_identifier(workflow_state.data_context.working_table_name)} "
            f"WHERE {clause}"
        )
        return _request_guarded_transformation(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="filter_working_table_rows",
            workflow_state=workflow_state,
            duckdb_workspace=duckdb_workspace,
            sql=sql,
            summary=(summary or f"Filtering rows with `{clause}` would materially change the current working dataset."),
            action="filter_rows",
        )

    return filter_working_table_rows


def create_fill_null_values_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "fill_working_table_nulls",
        description="Propose filling null values in one column of the current working dataset. Because this overwrites values, it requires confirmation before applying.",
    )
    def fill_working_table_nulls(
        column_name: str,
        fill_value: str,
        summary: str | None = None,
        state: Annotated[Any, InjectedState] = None,
        tool_call_id: Annotated[str, InjectedToolCallId] = "",
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent=SAFE_TRANSFORMATION_AGENT)
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="fill_working_table_nulls",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        column = column_name.strip()
        if not column:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="fill_working_table_nulls",
                content="A `column_name` is required.",
                workflow_state=workflow_state,
            )

        columns = _get_working_table_columns(workspace, workflow_state)
        if column not in columns:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="fill_working_table_nulls",
                content=f"Column `{column}` does not exist in the current working dataset.",
                workflow_state=workflow_state,
            )

        select_parts = [
            (
                f"COALESCE({_quote_identifier(column)}, {fill_value}) AS {_quote_identifier(column)}"
                if existing == column
                else _quote_identifier(existing)
            )
            for existing in columns
        ]
        sql = (
            f"SELECT {', '.join(select_parts)} "
            f"FROM {_quote_identifier(workflow_state.data_context.working_table_name)}"
        )
        return _request_guarded_transformation(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="fill_working_table_nulls",
            workflow_state=workflow_state,
            duckdb_workspace=duckdb_workspace,
            sql=sql,
            summary=(summary or f"Filling null values in `{column}` would overwrite values in the working dataset."),
            action="fill_nulls",
        )

    return fill_working_table_nulls


def create_cast_column_type_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "cast_working_table_column_type",
        description="Propose casting one column in the current working dataset to a new DuckDB type. Because this may be irreversible, it requires confirmation before applying.",
    )
    def cast_working_table_column_type(
        column_name: str,
        target_type: str,
        summary: str | None = None,
        state: Annotated[Any, InjectedState] = None,
        tool_call_id: Annotated[str, InjectedToolCallId] = "",
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent=SAFE_TRANSFORMATION_AGENT)
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="cast_working_table_column_type",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        column = column_name.strip()
        cast_type = target_type.strip()
        if not column or not cast_type:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="cast_working_table_column_type",
                content="Both `column_name` and `target_type` are required.",
                workflow_state=workflow_state,
            )

        columns = _get_working_table_columns(workspace, workflow_state)
        if column not in columns:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="cast_working_table_column_type",
                content=f"Column `{column}` does not exist in the current working dataset.",
                workflow_state=workflow_state,
            )

        select_parts = [
            (
                f"CAST({_quote_identifier(column)} AS {cast_type}) AS {_quote_identifier(column)}"
                if existing == column
                else _quote_identifier(existing)
            )
            for existing in columns
        ]
        sql = (
            f"SELECT {', '.join(select_parts)} "
            f"FROM {_quote_identifier(workflow_state.data_context.working_table_name)}"
        )
        return _request_guarded_transformation(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="cast_working_table_column_type",
            workflow_state=workflow_state,
            duckdb_workspace=duckdb_workspace,
            sql=sql,
            summary=(summary or f"Casting `{column}` to `{cast_type}` may be irreversible and requires confirmation."),
            action="cast_column_type",
        )

    return cast_working_table_column_type


def create_list_tables_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "list_workspace_tables",
        description="List available DuckDB tables in the current workspace and identify the active working table.",
    )
    def list_workspace_tables(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent="analysis")
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="list_workspace_tables",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        table_names = workspace.list_tables()
        workflow_state.execution.tool_outputs["workspace_tables"] = {
            "tables": table_names,
            "source_table_name": workflow_state.data_context.source_table_name,
            "working_table_name": workflow_state.data_context.working_table_name,
        }
        _append_executed_tool(workflow_state, "list_workspace_tables")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="list_workspace_tables",
            content=(
                f"Workspace tables: {table_names}. "
                f"Active working table: {workflow_state.data_context.working_table_name}."
            ),
            workflow_state=workflow_state,
        )

    return list_workspace_tables


def create_inspect_active_table_schema_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "inspect_active_table_schema",
        description="Inspect the schema of the current working DuckDB table.",
    )
    def inspect_active_table_schema(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent="analysis")
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="inspect_active_table_schema",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        working_table_name = workflow_state.data_context.working_table_name
        schema_rows = workspace.inspect_schema(working_table_name)
        schema_frame = pd.DataFrame(schema_rows)

        workflow_state.execution.tool_outputs["active_table_schema"] = {
            "table_name": working_table_name,
            "rows": schema_rows,
        }
        _upsert_evidence_table(
            workflow_state.execution,
            dataframe_to_evidence_table(
                schema_frame,
                title=f"Schema for {working_table_name}",
                description="DuckDB schema for the current working table.",
                max_rows=len(schema_frame),
            ),
        )
        _append_executed_tool(workflow_state, "inspect_active_table_schema")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="inspect_active_table_schema",
            content=f"Inspected the DuckDB schema for `{working_table_name}` and stored it as evidence.",
            workflow_state=workflow_state,
        )

    return inspect_active_table_schema


def create_preview_active_table_rows_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "preview_active_table_rows",
        description="Preview rows from the current working DuckDB table and store them as evidence.",
    )
    def preview_active_table_rows(
        rows: int = 8,
        state: Annotated[Any, InjectedState] = None,
        tool_call_id: Annotated[str, InjectedToolCallId] = "",
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent="analysis")
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="preview_active_table_rows",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        working_table_name = workflow_state.data_context.working_table_name
        preview = workspace.preview_rows(working_table_name, limit=rows)
        workflow_state.execution.tool_outputs["active_table_preview"] = {
            "table_name": working_table_name,
            "rows": preview.to_dict(orient="records"),
        }
        _upsert_evidence_table(
            workflow_state.execution,
            dataframe_to_evidence_table(
                preview,
                title=f"Preview of {working_table_name}",
                description="Preview rows from the current working table.",
                max_rows=len(preview),
            ),
        )
        _append_executed_tool(workflow_state, "preview_active_table_rows")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="preview_active_table_rows",
            content=f"Previewed {len(preview)} rows from `{working_table_name}` and stored them as evidence.",
            workflow_state=workflow_state,
        )

    return preview_active_table_rows


def create_validate_sql_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "validate_read_only_sql_query",
        description="Validate a read-only SQL query against the current workspace before execution.",
    )
    def validate_read_only_sql_query(
        sql: str,
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent="analysis")
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="validate_read_only_sql_query",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        try:
            validated_sql = workspace.validate_read_only_sql(
                sql,
                allowed_table_names=workspace.list_tables(),
            )
        except DuckDBSQLValidationError as exc:
            _append_sql_query_record(
                workflow_state.execution,
                goal="Direct read-only SQL query",
                sql=sql,
                status="failed",
                target_table=workflow_state.data_context.working_table_name,
                error=str(exc),
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="validate_read_only_sql_query",
                content=f"SQL validation failed: {exc}",
                workflow_state=workflow_state,
            )

        workflow_state.execution.tool_outputs["validated_sql"] = validated_sql
        _append_sql_query_record(
            workflow_state.execution,
            sql=validated_sql,
            status="validated",
            target_table=workflow_state.data_context.working_table_name,
        )
        _append_executed_tool(workflow_state, "validate_read_only_sql_query")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="validate_read_only_sql_query",
            content=f"Validated read-only SQL successfully for `{workflow_state.data_context.working_table_name}`.",
            workflow_state=workflow_state,
        )

    return validate_read_only_sql_query


def create_run_read_only_sql_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "run_read_only_sql_query",
        description="Run a validated read-only SQL query against DuckDB and store the result metadata in the workspace.",
    )
    def run_read_only_sql_query(
        sql: str,
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent="analysis")
        if isinstance(workspace, WorkflowState):
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="run_read_only_sql_query",
                content=workspace.errors[-1],
                workflow_state=workspace,
            )

        try:
            validated_sql = workspace.validate_read_only_sql(
                sql,
                allowed_table_names=workspace.list_tables(),
            )
            query_frame = workspace.execute_read_only_sql(
                f"SELECT * FROM ({validated_sql}) AS query_result LIMIT {QUERY_PREVIEW_LIMIT}"
            )
            count_frame = workspace.execute_read_only_sql(
                f"SELECT COUNT(*) AS total_rows FROM ({validated_sql}) AS query_result"
            )
        except DuckDBSQLValidationError as exc:
            _append_sql_query_record(
                workflow_state.execution,
                goal="Direct read-only SQL query",
                sql=sql,
                status="failed",
                target_table=workflow_state.data_context.working_table_name,
                error=str(exc),
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="run_read_only_sql_query",
                content=f"SQL validation failed: {exc}",
                workflow_state=workflow_state,
            )
        except Exception as exc:
            _append_sql_query_record(
                workflow_state.execution,
                sql=sql,
                status="failed",
                target_table=workflow_state.data_context.working_table_name,
                error=str(exc),
            )
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="run_read_only_sql_query",
                content=f"SQL execution failed: {exc}",
                workflow_state=workflow_state,
            )

        total_rows = int(count_frame["total_rows"].iloc[0]) if not count_frame.empty else len(query_frame)
        query_result = _store_query_result(
            workflow_state.execution,
            goal="Direct read-only SQL query",
            sql=validated_sql,
            target_table=workflow_state.data_context.working_table_name,
            query_frame=query_frame,
            total_rows=total_rows,
        )
        _append_sql_query_record(
            workflow_state.execution,
            result_id=query_result.result_id,
            goal="Direct read-only SQL query",
            sql=validated_sql,
            status="succeeded",
            target_table=workflow_state.data_context.working_table_name,
            row_count=total_rows,
            columns=query_result.columns,
        )
        _append_executed_tool(workflow_state, "run_read_only_sql_query")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="run_read_only_sql_query",
            content=(
                f"Executed read-only SQL successfully. "
                f"Result id: `{query_result.result_id}`. "
                f"Returned {query_result.preview_row_count} preview rows out of {total_rows} total rows. "
                f"Columns: {query_result.columns}. "
                f"Preview: {_format_query_result_preview(query_result)}"
            ),
            workflow_state=workflow_state,
        )

    return run_read_only_sql_query


def create_package_query_result_tool():
    @tool(
        "package_last_query_result",
        description="Convert the most recent SQL query result into structured evidence artifacts for the workspace.",
    )
    def package_last_query_result(
        title: str | None = None,
        query_result_id: str | None = None,
        state: Annotated[Any, InjectedState] = None,
        tool_call_id: Annotated[str, InjectedToolCallId] = "",
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        last_query_result = _get_query_result_artifact(
            workflow_state.execution,
            query_result_id=query_result_id,
        )

        if last_query_result is None or not last_query_result.columns:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="package_last_query_result",
                content="No SQL query result is available to package yet.",
                workflow_state=workflow_state,
            )

        preview_frame = pd.DataFrame(
            last_query_result.preview_rows,
            columns=last_query_result.columns,
        )
        evidence_title = title or _default_query_result_title(last_query_result)
        _upsert_evidence_table(
            workflow_state.execution,
            records_to_evidence_table(
                title=evidence_title,
                description=(
                    f"Preview of SQL result `{last_query_result.result_id}` "
                    f"against `{last_query_result.target_table}`."
                ),
                columns=last_query_result.columns,
                rows=last_query_result.preview_rows,
                source_result_id=last_query_result.result_id,
                source_sql_goal=last_query_result.goal,
                max_rows=last_query_result.preview_row_count or len(last_query_result.preview_rows),
            ),
        )
        chart_output = _build_chart_from_query_result(
            preview_frame,
            title=evidence_title,
        )
        if chart_output is not None:
            _upsert_chart_output(workflow_state.execution, chart_output)

        _append_executed_tool(workflow_state, "package_last_query_result")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="package_last_query_result",
            content=(
                f"Packaged query result `{last_query_result.result_id}` as evidence `{evidence_title}`. "
                f"Columns: {last_query_result.columns}. "
                f"Preview: {_format_query_result_preview(last_query_result)}"
            ),
            workflow_state=workflow_state,
        )

    return package_last_query_result


def create_synthesize_findings_tool(*, llm_adapter: Any, callbacks: list[Any] | None = None):
    @tool(
        "synthesize_grounded_findings",
        description="Synthesize grounded findings from the current evidence tables and chart artifacts and store them in the workspace.",
    )
    def synthesize_grounded_findings_tool(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        task_brief = workflow_state.planning.task_brief

        if task_brief is None or not workflow_state.execution.evidence_tables:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="synthesize_grounded_findings",
                content="Generate grounded evidence before synthesizing findings.",
                workflow_state=workflow_state,
            )

        packaged_evidence = package_evidence(
            workflow_state.execution.evidence_tables,
            workflow_state.execution.chart_outputs,
        )
        synthesis = synthesize_evidence_findings(
            question=workflow_state.input.user_question,
            task_brief=task_brief,
            packaged_evidence=packaged_evidence,
            llm_provider=llm_adapter,
            callbacks=callbacks,
        )

        workflow_state.execution.insight_summaries = synthesis["insight_summaries"]
        workflow_state.execution.candidate_conclusion = synthesis["candidate_conclusion"]
        _append_executed_tool(workflow_state, "synthesize_grounded_findings")
        workflow_state.runtime.last_completed_agent = "analysis"
        workflow_state.runtime.completion_note = "Updated grounded findings from the current workspace evidence."

        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="synthesize_grounded_findings",
            content=(
                "Synthesized grounded findings from the current workspace evidence. "
                f"Insights: {workflow_state.execution.insight_summaries[:3]}. "
                f"Conclusion: {workflow_state.execution.candidate_conclusion}"
            ),
            workflow_state=workflow_state,
        )

    return synthesize_grounded_findings_tool


def create_request_working_table_transformation_tool(*, duckdb_workspace: DuckDBWorkspace | None):
    @tool(
        "request_working_table_transformation",
        description="Propose a material transformation to the current working table. This stores a pending confirmation instead of applying the change immediately.",
    )
    def request_working_table_transformation(
        sql: str,
        summary: str,
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        return _request_guarded_transformation(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="request_working_table_transformation",
            workflow_state=workflow_state,
            duckdb_workspace=duckdb_workspace,
            sql=sql,
            summary=summary,
            action="apply_working_table_transformation",
        )

    return request_working_table_transformation


def create_generate_report_tool(*, llm_adapter: Any, callbacks: list[Any] | None = None):
    @tool(
        "generate_report_brief",
        description="Generate an on-demand markdown report from the current workspace artifacts.",
    )
    def generate_report_brief(
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]

        if not workflow_state.execution.evidence_tables and not workflow_state.execution.insight_summaries:
            return _tool_update(
                state=state,
                tool_call_id=tool_call_id,
                tool_name="generate_report_brief",
                content="Generate at least one evidence artifact before requesting a report.",
                workflow_state=workflow_state,
            )

        workflow_state.execution.report_markdown = generate_workspace_report(
            state=workflow_state,
            llm_provider=llm_adapter,
            callbacks=callbacks,
        )
        workflow_state.runtime.last_completed_agent = "report"
        workflow_state.runtime.completion_note = "Generated an on-demand analytical brief from the current workspace."
        _append_executed_tool(workflow_state, "generate_report_brief")
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name="generate_report_brief",
            content="Generated an on-demand markdown report from the current workspace artifacts.",
            workflow_state=workflow_state,
        )

    return generate_report_brief


def _validate_question_and_profile(workflow_state: WorkflowState, *, agent: str) -> str | None:
    if not workflow_state.input.uploaded_file_name:
        return "Upload a CSV before running the analysis flow."

    question = workflow_state.input.user_question.strip()
    if not question:
        return "Enter a natural-language question about the dataset before running the analysis flow."

    if workflow_state.data_context.load_error:
        return f"Dataset profiling could not complete: {workflow_state.data_context.load_error}"

    if (
        not workflow_state.data_context.dataset_loaded
        or workflow_state.data_context.schema_summary is None
        or workflow_state.data_context.dataset_profile is None
    ):
        return f"A valid dataset profile is required before the {agent} agent can proceed."

    if not workflow_state.data_context.duckdb_ready:
        return "The DuckDB workspace is not ready yet."

    return None


def _request_guarded_transformation(
    *,
    state: Any,
    tool_call_id: str,
    tool_name: str,
    workflow_state: WorkflowState,
    duckdb_workspace: DuckDBWorkspace | None,
    sql: str,
    summary: str,
    action: str,
) -> Command:
    workspace = _require_duckdb_workspace(workflow_state, duckdb_workspace, agent=SAFE_TRANSFORMATION_AGENT)
    if isinstance(workspace, WorkflowState):
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name=tool_name,
            content=workspace.errors[-1],
            workflow_state=workspace,
        )

    working_table_name = workflow_state.data_context.working_table_name
    try:
        preview = workspace.preview_working_table_transformation(
            sql,
            source_table_name=working_table_name,
            current_working_version=workflow_state.data_context.working_table_version,
            allowed_table_names=[working_table_name],
        )
    except DuckDBSQLValidationError as exc:
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name=tool_name,
            content=f"Transformation request failed validation: {exc}",
            workflow_state=workflow_state,
        )

    confirmation_prompt = _build_transformation_confirmation_prompt(preview, summary=summary)
    workflow_state.pending_confirmation = PendingConfirmationState(
        action_name="apply_working_table_transformation",
        requested_by=SAFE_TRANSFORMATION_AGENT,
        prompt=confirmation_prompt,
        payload={
            "sql": preview.sql,
            "summary": summary,
            "transformation_action": action,
            "source_table_name": preview.source_table_name,
            "candidate_table_name": preview.candidate_table_name,
            "source_row_count": preview.source_row_count,
            "result_row_count": preview.result_row_count,
            "result_columns": preview.result_columns,
        },
    )
    _append_executed_tool(workflow_state, tool_name)
    return _tool_update(
        state=state,
        tool_call_id=tool_call_id,
        tool_name=tool_name,
        content=confirmation_prompt,
        workflow_state=workflow_state,
    )


def _apply_immediate_transformation(
    *,
    state: Any,
    tool_call_id: str,
    tool_name: str,
    workflow_state: WorkflowState,
    workspace: DuckDBWorkspace,
    sql: str,
    action: str,
    description: str,
) -> Command:
    working_table_name = workflow_state.data_context.working_table_name
    try:
        result = workspace.apply_working_table_transformation(
            sql,
            source_table_name=working_table_name,
            current_working_version=workflow_state.data_context.working_table_version,
            allowed_table_names=[working_table_name],
        )
    except DuckDBSQLValidationError as exc:
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name=tool_name,
            content=f"Transformation failed validation: {exc}",
            workflow_state=workflow_state,
        )
    except Exception as exc:
        return _tool_update(
            state=state,
            tool_call_id=tool_call_id,
            tool_name=tool_name,
            content=f"Transformation failed: {exc}",
            workflow_state=workflow_state,
        )

    _refresh_workspace_after_transformation(
        workflow_state=workflow_state,
        workspace=workspace,
        result=result,
        action=action,
        description=description,
        agent=SAFE_TRANSFORMATION_AGENT,
    )
    _append_executed_tool(workflow_state, tool_name)
    return _tool_update(
        state=state,
        tool_call_id=tool_call_id,
        tool_name=tool_name,
        content=(
            f"{description} The working dataset is now "
            f"`{result.working_table_name}` at version `{result.working_table_version}`."
        ),
        workflow_state=workflow_state,
    )


def _require_duckdb_workspace(
    workflow_state: WorkflowState,
    duckdb_workspace: DuckDBWorkspace | None,
    *,
    agent: str,
) -> DuckDBWorkspace | WorkflowState:
    validation_error = _validate_question_and_profile(workflow_state, agent=agent)
    if validation_error is not None:
        return fail_runtime(
            workflow_state,
            agent=agent,
            detail=validation_error,
        )

    if duckdb_workspace is None:
        return fail_runtime(
            workflow_state,
            agent=agent,
            detail="The live DuckDB workspace is not available in the current session.",
        )

    return duckdb_workspace


def _append_executed_tool(workflow_state: WorkflowState, tool_name: str) -> None:
    workflow_state.execution.executed_tools.append(tool_name)


def _append_sql_query_record(
    execution_state: ExecutionState,
    *,
    result_id: str | None = None,
    goal: str | None = None,
    sql: str,
    status: str,
    target_table: str | None,
    row_count: int | None = None,
    columns: list[str] | None = None,
    error: str | None = None,
) -> None:
    execution_state.sql_query_history.append(
        SQLQueryRecord(
            result_id=result_id,
            goal=goal,
            sql=sql,
            status=status,
            target_table=target_table,
            row_count=row_count,
            columns=columns or [],
            error=error,
        )
    )


def _maybe_rewrite_time_column_reference(
    *,
    workflow_state: WorkflowState,
    sql: str,
) -> str | None:
    profile = workflow_state.data_context.dataset_profile
    if profile is None or len(profile.likely_time_columns) != 1:
        return None

    question_lower = workflow_state.input.user_question.lower()
    request_lower = sql.lower()
    if "time" not in question_lower and "time" not in request_lower:
        return None

    if not re.search(r"\btime\b", request_lower):
        return None

    likely_time_column = profile.likely_time_columns[0]
    return re.sub(
        r"\btime\b",
        _quote_identifier(likely_time_column),
        sql,
        flags=re.IGNORECASE,
    )


def _store_query_result(
    execution_state: ExecutionState,
    *,
    goal: str | None,
    sql: str,
    target_table: str | None,
    query_frame: pd.DataFrame,
    total_rows: int,
) -> QueryResultArtifact:
    query_result = QueryResultArtifact(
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
    execution_state.query_results.append(query_result)
    execution_state.last_query_result_id = query_result.result_id
    execution_state.tool_outputs["last_query_result"] = query_result.model_dump(mode="json")
    execution_state.tool_outputs["last_query_result_id"] = query_result.result_id
    execution_state.tool_outputs["query_results"] = [
        result.model_dump(mode="json") for result in execution_state.query_results[-10:]
    ]
    return query_result


def _get_query_result_artifact(
    execution_state: ExecutionState,
    *,
    query_result_id: str | None = None,
) -> QueryResultArtifact | None:
    target_id = query_result_id or execution_state.last_query_result_id
    if target_id is None:
        return None
    for query_result in reversed(execution_state.query_results):
        if query_result.result_id == target_id:
            return query_result
    return None


def _default_query_result_title(query_result: QueryResultArtifact) -> str:
    if query_result.goal:
        return query_result.goal
    return f"SQL query result {query_result.result_id}"


def _format_query_result_preview(query_result: QueryResultArtifact, *, limit: int = 2) -> str:
    if not query_result.preview_rows:
        return "No preview rows were returned."
    preview_rows = query_result.preview_rows[:limit]
    return str(preview_rows)


def _classify_transformation_materiality(
    *,
    request: SQLRequest,
    preview: DuckDBTransformationPreview,
    current_columns: list[str],
) -> str:
    if request.materiality in {"safe", "guarded"}:
        requested_materiality = request.materiality
    else:
        requested_materiality = None

    sql_lower = request.sql.lower()
    result_columns = preview.result_columns
    row_count_changed = preview.result_row_count != preview.source_row_count
    dropped_columns = [column for column in current_columns if column not in result_columns]
    added_columns = [column for column in result_columns if column not in current_columns]
    rename_like_change = (
        not row_count_changed
        and len(current_columns) == len(result_columns)
        and len(dropped_columns) == 1
        and len(added_columns) == 1
    )
    risky_patterns = any(
        pattern in sql_lower
        for pattern in [" where ", " cast(", " coalesce(", " nullif(", " distinct ", " group by "]
    )

    if requested_materiality == "guarded":
        return "guarded"
    if rename_like_change:
        return "safe"
    if row_count_changed or dropped_columns or risky_patterns:
        return "guarded"
    return "safe"


def _build_transformation_validation_notes(
    *,
    preview: DuckDBTransformationPreview,
    materiality: str,
) -> list[str]:
    notes = [
        "Transformation SQL compiled successfully in DuckDB.",
        f"Preview rows: {preview.source_row_count} -> {preview.result_row_count}.",
        f"Result columns: {preview.result_columns}.",
    ]
    if materiality == "guarded":
        notes.append("The validator classified this transformation as guarded and confirmation is required.")
    else:
        notes.append("The validator classified this transformation as safe for immediate application.")
    return notes


def _refresh_workspace_after_transformation(
    *,
    workflow_state: WorkflowState,
    workspace: DuckDBWorkspace,
    result: Any,
    action: str,
    description: str,
    agent: str,
) -> None:
    transformed_frame = workspace.execute_read_only_sql(
        f"SELECT * FROM {_quote_identifier(result.working_table_name)}"
    )
    schema_summary, dataset_profile = profile_dataframe(transformed_frame)
    workflow_state.data_context.schema_summary = schema_summary
    workflow_state.data_context.dataset_profile = dataset_profile
    workflow_state.data_context.working_table_name = result.working_table_name
    workflow_state.data_context.working_table_version = result.working_table_version
    workflow_state.execution.transformation_history.append(
        TransformationRecord(
            version=result.working_table_version,
            agent=agent,
            action=action,
            description=description,
            source_table_name=result.source_table_name,
            target_table_name=result.working_table_name,
        )
    )
    workflow_state.runtime.active_agent = agent
    workflow_state.runtime.last_completed_agent = agent
    workflow_state.runtime.completion_note = description
    workflow_state.status = "running"


def _get_working_table_columns(
    workspace: DuckDBWorkspace,
    workflow_state: WorkflowState,
) -> list[str]:
    return workspace.get_table_columns(workflow_state.data_context.working_table_name)


def _quote_identifier(identifier: str | None) -> str:
    if identifier is None:
        raise ValueError("Identifier cannot be None.")
    escaped = identifier.replace('"', '""')
    return f'"{escaped}"'


def _build_transformation_confirmation_prompt(
    preview: DuckDBTransformationPreview,
    *,
    summary: str,
) -> str:
    source_rows = max(preview.source_row_count, 1)
    row_delta = preview.source_row_count - preview.result_row_count
    row_delta_pct = abs(row_delta) / source_rows
    material_change_note = (
        f"This would change the working dataset from {preview.source_row_count} rows "
        f"to {preview.result_row_count} rows ({row_delta_pct:.0%} change)."
    )
    return (
        f"{summary.strip()} {material_change_note} "
        "Reply `yes` to apply the transformation or `no` to cancel it."
    )


def _build_chart_from_query_result(dataframe: pd.DataFrame, *, title: str) -> ChartOutput | None:
    if dataframe.empty or len(dataframe.columns) < 2:
        return None

    x_field = str(dataframe.columns[0])
    numeric_columns = [
        str(column)
        for column in dataframe.columns[1:]
        if pd.api.types.is_numeric_dtype(dataframe[column])
    ]
    if not numeric_columns:
        return None
    y_field = numeric_columns[0]

    if pd.api.types.is_datetime64_any_dtype(dataframe[x_field]):
        return prepare_line_chart_data(
            dataframe,
            title=title,
            x_field=x_field,
            y_field=y_field,
            description="Chart prepared from the latest SQL query result.",
        )

    return prepare_bar_chart_data(
        dataframe,
        title=title,
        x_field=x_field,
        y_field=y_field,
        description="Chart prepared from the latest SQL query result.",
    )


def _upsert_evidence_table(execution_state: ExecutionState, evidence_table: EvidenceTable) -> None:
    execution_state.evidence_tables = [
        table
        for table in execution_state.evidence_tables
        if (table.source_result_id or table.title) != (evidence_table.source_result_id or evidence_table.title)
    ]
    execution_state.evidence_tables.append(evidence_table)


def _upsert_chart_output(execution_state: ExecutionState, chart_output: ChartOutput) -> None:
    execution_state.chart_outputs = [
        chart for chart in execution_state.chart_outputs if chart.title != chart_output.title
    ]
    execution_state.chart_outputs.append(chart_output)


def _tool_update(
    *,
    state: Any,
    tool_call_id: str,
    tool_name: str,
    content: str,
    workflow_state: WorkflowState,
) -> Command:
    return Command(
        update={
            "messages": [
                *state["messages"],
                ToolMessage(
                    content=content,
                    name=tool_name,
                    tool_call_id=tool_call_id,
                )
            ],
            "workflow_state": workflow_state,
            "active_agent": workflow_state.runtime.active_agent,
        }
    )
