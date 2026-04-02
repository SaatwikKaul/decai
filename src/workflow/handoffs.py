from __future__ import annotations

from typing import Any

from src.workflow.state import AgentName, AgentActivity, HandoffRecord, WorkflowState


def log_agent_activity(
    state: WorkflowState,
    *,
    agent: AgentName,
    action: str,
    detail: str,
) -> WorkflowState:
    state.runtime.activity_log.append(
        AgentActivity(
            agent=agent,
            action=action,
            detail=detail,
        )
    )
    return state


def hand_off(
    state: WorkflowState,
    *,
    from_agent: AgentName,
    to_agent: AgentName,
    reason: str,
    evidence_refs: list[str] | None = None,
    payload: dict[str, Any] | None = None,
) -> WorkflowState:
    record = HandoffRecord(
        from_agent=from_agent,
        to_agent=to_agent,
        reason=reason,
        turn_index=state.runtime.turn_count,
        evidence_refs=evidence_refs or [],
        payload=payload or {},
    )
    state.runtime.handoff_history.append(record)
    state.runtime.active_agent = to_agent
    log_agent_activity(
        state,
        agent=from_agent,
        action="handoff",
        detail=f"Handed off to `{to_agent}`: {reason}",
    )
    return state


def fail_runtime(state: WorkflowState, *, agent: AgentName, detail: str) -> WorkflowState:
    state.status = "error"
    state.runtime.active_agent = agent
    state.runtime.last_completed_agent = agent
    state.runtime.completion_note = detail
    if detail not in state.errors:
        state.errors.append(detail)
    log_agent_activity(
        state,
        agent=agent,
        action="error",
        detail=detail,
    )
    return state


def complete_runtime(state: WorkflowState, *, agent: AgentName, note: str) -> WorkflowState:
    state.status = "completed"
    state.runtime.last_completed_agent = agent
    state.runtime.completion_note = note
    state.runtime.active_agent = None
    log_agent_activity(
        state,
        agent=agent,
        action="completed",
        detail=note,
    )
    return state
