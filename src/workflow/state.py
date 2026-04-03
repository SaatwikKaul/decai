from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


WorkflowStatus = Literal["idle", "running", "completed", "error"]
SemanticType = Literal["numeric", "categorical", "datetime", "boolean", "text", "unknown"]
ChartType = Literal["line", "bar"]
AgentName = Literal["router", "data_prep", "analysis", "critic", "report"]
ChatRole = Literal["user", "assistant"]
SQLRequestMode = Literal["analysis_read_only", "transformation"]
SQLMateriality = Literal["safe", "guarded"]
FindingKind = Literal["summary", "trend", "comparison", "caveat"]
CritiqueSeverity = Literal["info", "warning", "critical"]


class SessionInputState(BaseModel):
    uploaded_file_name: str | None = None
    uploaded_file_size: int | None = None
    user_question: str = ""


class ColumnProfile(BaseModel):
    name: str
    inferred_dtype: str
    semantic_type: SemanticType
    non_null_count: int
    missing_count: int
    missing_pct: float


class SchemaSummary(BaseModel):
    row_count: int
    column_count: int
    column_names: list[str] = Field(default_factory=list)
    columns: list[ColumnProfile] = Field(default_factory=list)


class DatasetProfile(BaseModel):
    missing_values_total: int = 0
    columns_with_missing_values: list[str] = Field(default_factory=list)
    likely_time_columns: list[str] = Field(default_factory=list)
    numeric_columns: list[str] = Field(default_factory=list)
    categorical_columns: list[str] = Field(default_factory=list)
    data_quality_issues: list[str] = Field(default_factory=list)


class DataContextState(BaseModel):
    dataset_loaded: bool = False
    load_error: str | None = None
    schema_summary: SchemaSummary | None = None
    dataset_profile: DatasetProfile | None = None
    duckdb_ready: bool = False
    source_table_name: str | None = None
    working_table_name: str | None = None
    working_table_version: int = 0


class TransformationRecord(BaseModel):
    version: int
    agent: AgentName
    action: str
    description: str
    source_table_name: str
    target_table_name: str


class SQLQueryRecord(BaseModel):
    result_id: str | None = None
    goal: str | None = None
    sql: str
    status: Literal["validated", "succeeded", "failed"]
    target_table: str | None = None
    row_count: int | None = None
    columns: list[str] = Field(default_factory=list)
    error: str | None = None


class SQLRequest(BaseModel):
    mode: SQLRequestMode
    goal: str
    sql: str
    expected_output: Literal["table", "new_working_table"] = "table"
    requires_confirmation: bool = False
    materiality: SQLMateriality | None = None
    target_table: str | None = None
    validation_notes: list[str] = Field(default_factory=list)


class WorkspaceTaskBrief(BaseModel):
    analysis_objective: str
    candidate_value_columns: list[str] = Field(default_factory=list)
    candidate_grouping_columns: list[str] = Field(default_factory=list)
    candidate_time_fields: list[str] = Field(default_factory=list)
    requested_deliverable: str | None = None
    needs_transformation: bool = False
    transformation_goals: list[str] = Field(default_factory=list)
    analysis_goals: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    supported: bool = True
    unsupported_reason: str | None = None


class PlanningState(BaseModel):
    task_brief: WorkspaceTaskBrief | None = None


class EvidenceTable(BaseModel):
    title: str
    description: str | None = None
    source_result_id: str | None = None
    source_sql_goal: str | None = None
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)


class ChartOutput(BaseModel):
    chart_type: ChartType
    title: str
    x_field: str
    y_field: str
    description: str | None = None
    series_field: str | None = None
    data: list[dict[str, Any]] = Field(default_factory=list)


class QueryResultArtifact(BaseModel):
    result_id: str
    goal: str | None = None
    sql: str
    target_table: str | None = None
    columns: list[str] = Field(default_factory=list)
    preview_rows: list[dict[str, Any]] = Field(default_factory=list)
    preview_row_count: int = 0
    total_row_count: int = 0
    truncated: bool = False


class DeterministicFinding(BaseModel):
    finding_id: str
    kind: FindingKind
    title: str
    summary: str
    source_result_ids: list[str] = Field(default_factory=list)
    source_sql_goals: list[str] = Field(default_factory=list)


class CritiqueNote(BaseModel):
    note_id: str
    severity: CritiqueSeverity = "info"
    summary: str
    detail: str | None = None
    source_result_ids: list[str] = Field(default_factory=list)
    status: Literal["planned", "active", "resolved"] = "planned"


class ExecutionState(BaseModel):
    executed_tools: list[str] = Field(default_factory=list)
    tool_outputs: dict[str, Any] = Field(default_factory=dict)
    last_sql_request: SQLRequest | None = None
    last_validated_sql_request: SQLRequest | None = None
    sql_query_history: list[SQLQueryRecord] = Field(default_factory=list)
    query_results: list[QueryResultArtifact] = Field(default_factory=list)
    last_query_result_id: str | None = None
    evidence_tables: list[EvidenceTable] = Field(default_factory=list)
    chart_outputs: list[ChartOutput] = Field(default_factory=list)
    deterministic_findings: list[DeterministicFinding] = Field(default_factory=list)
    critique_notes: list[CritiqueNote] = Field(default_factory=list)
    insight_summaries: list[str] = Field(default_factory=list)
    candidate_conclusion: str | None = None
    transformation_history: list[TransformationRecord] = Field(default_factory=list)
    report_markdown: str | None = None


class ConversationMessage(BaseModel):
    role: ChatRole
    content: str
    agent: AgentName | None = None


class ConversationState(BaseModel):
    messages: list[ConversationMessage] = Field(default_factory=list)


class PendingConfirmationState(BaseModel):
    action_name: str
    requested_by: AgentName
    prompt: str
    payload: dict[str, Any] = Field(default_factory=dict)


class AgentActivity(BaseModel):
    agent: AgentName
    action: str
    detail: str


class HandoffRecord(BaseModel):
    from_agent: AgentName
    to_agent: AgentName
    reason: str
    turn_index: int
    evidence_refs: list[str] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)


class RuntimeState(BaseModel):
    active_agent: AgentName | None = None
    turn_count: int = 0
    max_turns: int = 8
    activity_log: list[AgentActivity] = Field(default_factory=list)
    handoff_history: list[HandoffRecord] = Field(default_factory=list)
    last_completed_agent: AgentName | None = None
    completion_note: str | None = None


class WorkflowState(BaseModel):
    session_id: str = Field(default_factory=lambda: uuid4().hex)
    input: SessionInputState = Field(default_factory=SessionInputState)
    data_context: DataContextState = Field(default_factory=DataContextState)
    planning: PlanningState = Field(default_factory=PlanningState)
    execution: ExecutionState = Field(default_factory=ExecutionState)
    conversation: ConversationState = Field(default_factory=ConversationState)
    runtime: RuntimeState = Field(default_factory=RuntimeState)
    pending_confirmation: PendingConfirmationState | None = None
    status: WorkflowStatus = "idle"
    errors: list[str] = Field(default_factory=list)


def get_workspace_summary(state: WorkflowState) -> dict[str, Any]:
    """Return a bounded summary of the current workspace for prompt/runtime use."""
    schema = state.data_context.schema_summary
    profile = state.data_context.dataset_profile
    task_brief = state.planning.task_brief

    return {
        "active_agent": state.runtime.active_agent,
        "status": state.status,
        "uploaded_file_name": state.input.uploaded_file_name,
        "question": state.input.user_question,
        "dataset_loaded": state.data_context.dataset_loaded,
        "duckdb_ready": state.data_context.duckdb_ready,
        "source_table_name": state.data_context.source_table_name,
        "working_table_name": state.data_context.working_table_name,
        "working_table_version": state.data_context.working_table_version,
        "row_count": schema.row_count if schema else None,
        "column_count": schema.column_count if schema else None,
        "likely_time_columns": profile.likely_time_columns[:3] if profile else [],
        "numeric_columns": profile.numeric_columns[:5] if profile else [],
        "categorical_columns": profile.categorical_columns[:5] if profile else [],
        "analysis_objective": task_brief.analysis_objective if task_brief else None,
        "candidate_value_columns": task_brief.candidate_value_columns[:3] if task_brief else [],
        "candidate_grouping_columns": task_brief.candidate_grouping_columns[:3] if task_brief else [],
        "candidate_time_fields": task_brief.candidate_time_fields[:3] if task_brief else [],
        "recent_executed_tools": state.execution.executed_tools[-5:],
        "last_sql_request": (
            {
                "mode": state.execution.last_sql_request.mode,
                "goal": state.execution.last_sql_request.goal,
                "materiality": state.execution.last_sql_request.materiality,
                "requires_confirmation": state.execution.last_sql_request.requires_confirmation,
            }
            if state.execution.last_sql_request is not None
            else None
        ),
        "transformation_history": [
            {
                "version": record.version,
                "agent": record.agent,
                "action": record.action,
                "target_table_name": record.target_table_name,
            }
            for record in state.execution.transformation_history[-3:]
        ],
        "recent_sql_queries": [
            {
                "result_id": record.result_id,
                "goal": record.goal,
                "status": record.status,
                "target_table": record.target_table,
                "row_count": record.row_count,
                "columns": record.columns[:5],
            }
            for record in state.execution.sql_query_history[-3:]
        ],
        "evidence_titles": [table.title for table in state.execution.evidence_tables[-3:]],
        "deterministic_findings": [
            finding.summary for finding in state.execution.deterministic_findings[-3:]
        ],
        "critique_notes": [
            note.summary for note in state.execution.critique_notes[-3:]
        ],
        "candidate_conclusion": state.execution.candidate_conclusion,
        "report_available": bool(state.execution.report_markdown),
        "pending_confirmation": (
            {
                "action_name": state.pending_confirmation.action_name,
                "requested_by": state.pending_confirmation.requested_by,
                "prompt": state.pending_confirmation.prompt,
            }
            if state.pending_confirmation is not None
            else None
        ),
        "recent_handoffs": [
            f"{record.from_agent}->{record.to_agent}: {record.reason}"
            for record in state.runtime.handoff_history[-3:]
        ],
        "errors": state.errors[-3:],
    }


def render_workspace_summary(state: WorkflowState) -> str:
    summary = get_workspace_summary(state)
    return (
        f"Active owner: {summary['active_agent'] or 'none'}\n"
        f"Status: {summary['status']}\n"
        f"Dataset: {summary['uploaded_file_name'] or 'none'} "
        f"(rows={summary['row_count']}, cols={summary['column_count']})\n"
        f"DuckDB ready: {summary['duckdb_ready']}\n"
        f"Source table: {summary['source_table_name']}\n"
        f"Working table: {summary['working_table_name']} "
        f"(version={summary['working_table_version']})\n"
        f"Likely time columns: {summary['likely_time_columns']}\n"
        f"Likely numeric columns: {summary['numeric_columns']}\n"
        f"Likely grouping columns: {summary['categorical_columns']}\n"
        f"Analysis objective: {summary['analysis_objective']}\n"
        f"Candidate value columns: {summary['candidate_value_columns']}\n"
        f"Candidate grouping columns: {summary['candidate_grouping_columns']}\n"
        f"Candidate time fields: {summary['candidate_time_fields']}\n"
        f"Recent tools: {summary['recent_executed_tools']}\n"
        f"Recent transformations: {summary['transformation_history']}\n"
        f"Recent SQL query metadata: {summary['recent_sql_queries']}\n"
        f"Evidence titles: {summary['evidence_titles']}\n"
        f"Deterministic findings: {summary['deterministic_findings']}\n"
        f"Critique notes: {summary['critique_notes']}\n"
        f"Pending confirmation: {summary['pending_confirmation']}\n"
        f"Report available: {summary['report_available']}\n"
        f"Recent handoffs: {summary['recent_handoffs']}\n"
        f"Current conclusion: {summary['candidate_conclusion']}\n"
        f"Recent errors: {summary['errors']}"
    )


def render_prompt_workspace_summary(state: WorkflowState) -> str:
    summary = get_workspace_summary(state)
    lines = [
        f"owner={summary['active_agent'] or 'none'} status={summary['status']}",
        (
            f"dataset={summary['uploaded_file_name'] or 'none'} "
            f"working={summary['working_table_name'] or 'none'} "
            f"v{summary['working_table_version']} "
            f"rows={summary['row_count']} cols={summary['column_count']}"
        ),
    ]

    if summary["analysis_objective"]:
        lines.append(f"objective={summary['analysis_objective']}")
    if summary["last_sql_request"] is not None:
        lines.append(f"last_sql_request={summary['last_sql_request']}")
    if summary["candidate_value_columns"]:
        lines.append(f"value_cols={summary['candidate_value_columns']}")
    if summary["candidate_grouping_columns"]:
        lines.append(f"group_cols={summary['candidate_grouping_columns']}")
    if summary["candidate_time_fields"]:
        lines.append(f"time_cols={summary['candidate_time_fields']}")
    if summary["pending_confirmation"] is not None:
        pending = summary["pending_confirmation"]
        lines.append(
            "pending_confirmation="
            f"{pending['action_name']} by {pending['requested_by']}"
        )
    if summary["recent_sql_queries"]:
        lines.append(f"recent_sql={summary['recent_sql_queries'][-1]}")
    if summary["evidence_titles"]:
        lines.append(f"evidence={summary['evidence_titles'][-2:]}")
    if summary["deterministic_findings"]:
        lines.append(f"findings={summary['deterministic_findings'][-2:]}")
    if summary["critique_notes"]:
        lines.append(f"critique={summary['critique_notes'][-2:]}")
    if summary["errors"]:
        lines.append(f"errors={summary['errors'][-1]}")

    return "\n".join(lines)


def get_evidence_refs(state: WorkflowState) -> list[str]:
    return [table.title for table in state.execution.evidence_tables[-5:]]


def append_conversation_message(
    state: WorkflowState,
    *,
    role: ChatRole,
    content: str,
    agent: AgentName | None = None,
) -> WorkflowState:
    text = content.strip()
    if text:
        state.conversation.messages.append(
            ConversationMessage(role=role, content=text, agent=agent)
        )
    return state


def render_recent_conversation(state: WorkflowState, *, limit: int = 6) -> str:
    recent_messages = state.conversation.messages[-limit:]
    if not recent_messages:
        return "No prior conversation."

    rendered_lines: list[str] = []
    for message in recent_messages:
        speaker = message.agent or message.role
        rendered_lines.append(f"{speaker}: {message.content}")
    return "\n".join(rendered_lines)
