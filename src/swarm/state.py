from __future__ import annotations

from typing import Annotated, Any

from langgraph_swarm import SwarmState

from src.workflow.state import (
    AgentActivity,
    ChartOutput,
    CritiqueNote,
    DeterministicFinding,
    ConversationMessage,
    EvidenceTable,
    HandoffRecord,
    PendingConfirmationState,
    QueryResultArtifact,
    SQLQueryRecord,
    TransformationRecord,
    WorkflowState,
)


STATUS_PRIORITY = {
    "idle": 0,
    "running": 1,
    "completed": 2,
    "error": 3,
}


def _merge_active_agent(left: str | None, right: str | None) -> str | None:
    return right


def _merge_workflow_state(left: WorkflowState, right: WorkflowState) -> WorkflowState:
    if left is None:
        return right
    if right is None:
        return left

    merged = left.model_copy(deep=True)
    merged.input = right.input if right.input != left.input else merged.input
    merged.data_context = right.data_context if right.data_context != left.data_context else merged.data_context
    merged.planning.task_brief = right.planning.task_brief or merged.planning.task_brief

    merged.execution.executed_tools = _merge_scalar_list(
        merged.execution.executed_tools,
        right.execution.executed_tools,
    )
    merged.execution.tool_outputs = {
        **merged.execution.tool_outputs,
        **right.execution.tool_outputs,
    }
    merged.execution.last_sql_request = (
        right.execution.last_sql_request or merged.execution.last_sql_request
    )
    merged.execution.last_validated_sql_request = (
        right.execution.last_validated_sql_request or merged.execution.last_validated_sql_request
    )
    merged.execution.sql_query_history = _merge_model_list(
        merged.execution.sql_query_history,
        right.execution.sql_query_history,
        key_fn=lambda record: (
            record.result_id,
            record.goal,
            record.sql,
            record.status,
            record.target_table,
            record.row_count,
            tuple(record.columns),
            record.error,
        ),
    )
    merged.execution.query_results = _merge_model_list(
        merged.execution.query_results,
        right.execution.query_results,
        key_fn=lambda result: result.result_id,
    )
    merged.execution.last_query_result_id = (
        right.execution.last_query_result_id or merged.execution.last_query_result_id
    )
    merged.execution.evidence_tables = _merge_model_list(
        merged.execution.evidence_tables,
        right.execution.evidence_tables,
        key_fn=lambda table: table.source_result_id or table.title,
    )
    merged.execution.chart_outputs = _merge_model_list(
        merged.execution.chart_outputs,
        right.execution.chart_outputs,
        key_fn=lambda chart: chart.title,
    )
    merged.execution.deterministic_findings = _merge_model_list(
        merged.execution.deterministic_findings,
        right.execution.deterministic_findings,
        key_fn=lambda finding: finding.finding_id,
    )
    merged.execution.critique_notes = _merge_model_list(
        merged.execution.critique_notes,
        right.execution.critique_notes,
        key_fn=lambda note: note.note_id,
    )
    merged.execution.insight_summaries = _merge_scalar_list(
        merged.execution.insight_summaries,
        right.execution.insight_summaries,
    )
    merged.execution.candidate_conclusion = (
        right.execution.candidate_conclusion or merged.execution.candidate_conclusion
    )
    merged.execution.transformation_history = _merge_model_list(
        merged.execution.transformation_history,
        right.execution.transformation_history,
        key_fn=lambda record: (
            record.version,
            record.agent,
            record.action,
            record.target_table_name,
        ),
    )
    merged.execution.report_markdown = right.execution.report_markdown or merged.execution.report_markdown

    merged.conversation.messages = _merge_model_list(
        merged.conversation.messages,
        right.conversation.messages,
        key_fn=lambda message: (message.role, message.agent, message.content),
    )

    if right.status in {"completed", "error"}:
        merged.runtime.active_agent = right.runtime.active_agent
    elif right.runtime.active_agent is not None:
        merged.runtime.active_agent = right.runtime.active_agent
    merged.runtime.turn_count = max(merged.runtime.turn_count, right.runtime.turn_count)
    merged.runtime.max_turns = max(merged.runtime.max_turns, right.runtime.max_turns)
    merged.runtime.activity_log = _merge_model_list(
        merged.runtime.activity_log,
        right.runtime.activity_log,
        key_fn=lambda activity: (activity.agent, activity.action, activity.detail),
    )
    merged.runtime.handoff_history = _merge_model_list(
        merged.runtime.handoff_history,
        right.runtime.handoff_history,
        key_fn=lambda handoff: (
            handoff.from_agent,
            handoff.to_agent,
            handoff.reason,
            handoff.turn_index,
        ),
    )
    merged.runtime.last_completed_agent = (
        right.runtime.last_completed_agent or merged.runtime.last_completed_agent
    )
    merged.runtime.completion_note = right.runtime.completion_note or merged.runtime.completion_note
    if right.pending_confirmation != left.pending_confirmation:
        merged.pending_confirmation = right.pending_confirmation

    merged.status = (
        right.status
        if STATUS_PRIORITY[right.status] >= STATUS_PRIORITY[merged.status]
        else merged.status
    )
    merged.errors = _merge_scalar_list(merged.errors, right.errors)
    return merged


def _merge_scalar_list(left: list[Any], right: list[Any]) -> list[Any]:
    merged: list[Any] = []
    for item in [*left, *right]:
        if item not in merged:
            merged.append(item)
    return merged


def _merge_model_list(left: list[Any], right: list[Any], *, key_fn: Any) -> list[Any]:
    ordered_keys: list[Any] = []
    merged_map: dict[Any, Any] = {}

    for item in left:
        key = key_fn(item)
        if key not in merged_map:
            ordered_keys.append(key)
        merged_map[key] = item

    for item in right:
        key = key_fn(item)
        if key not in merged_map:
            ordered_keys.append(key)
        merged_map[key] = item

    return [merged_map[key] for key in ordered_keys]


class RuntimeSwarmState(SwarmState):
    active_agent: Annotated[str | None, _merge_active_agent]
    workflow_state: Annotated[WorkflowState, _merge_workflow_state]
