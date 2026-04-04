from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph_swarm import create_swarm

from src.observability.terminal_trace import TerminalTraceSession
from src.swarm.agents import build_analysis_agent, build_data_prep_agent, build_router_agent
from src.swarm.state import RuntimeSwarmState
from src.workflow.state import (
    RuntimeState,
    WorkflowState,
    render_prompt_workspace_summary,
)


@dataclass(frozen=True)
class SwarmTurnResult:
    workflow_state: WorkflowState
    assistant_response: str


def run_swarm_runtime(
    state: WorkflowState,
    *,
    chat_model: Any,
    llm_adapter: Any,
    duckdb_workspace: Any | None = None,
    checkpointer: InMemorySaver | None = None,
) -> SwarmTurnResult:
    working_state = _prepare_runtime_state(state)
    trace_session = TerminalTraceSession.create()
    app = _build_compiled_swarm(
        chat_model=chat_model,
        llm_adapter=llm_adapter,
        duckdb_workspace=duckdb_workspace,
        callbacks=trace_session.callbacks,
        checkpointer=checkpointer,
    )
    active_agent = working_state.runtime.active_agent or "router"
    user_message = _build_runtime_user_message(working_state)
    invoke_kwargs: dict[str, Any] = {}
    invoke_config: dict[str, Any] = {
        "configurable": {"thread_id": working_state.session_id},
        "recursion_limit": 20,
    }
    if trace_session.callbacks:
        invoke_config["callbacks"] = trace_session.callbacks
    invoke_kwargs["config"] = invoke_config
    result = app.invoke(
        {
            "messages": [{"role": "user", "content": user_message}],
            "active_agent": active_agent,
            "workflow_state": working_state,
        },
        **invoke_kwargs,
    )
    trace_session.print_summary()
    return SwarmTurnResult(
        workflow_state=result["workflow_state"],
        assistant_response=_extract_latest_assistant_response(result.get("messages", [])),
    )


def _prepare_runtime_state(state: WorkflowState) -> WorkflowState:
    working_state = state.model_copy(deep=True)
    working_state.status = "running"
    working_state.errors = []
    if working_state.runtime.active_agent is None:
        working_state.runtime = RuntimeState(
            active_agent="router",
            turn_count=max(1, working_state.runtime.turn_count),
            activity_log=working_state.runtime.activity_log,
            handoff_history=working_state.runtime.handoff_history,
            last_completed_agent=working_state.runtime.last_completed_agent,
            completion_note=working_state.runtime.completion_note,
        )
    return working_state


def _build_runtime_user_message(state: WorkflowState) -> str:
    recent_conversation = state.conversation.messages[:-1] if state.conversation.messages else []
    recent_lines = []
    for message in recent_conversation[-3:]:
        speaker = message.agent or message.role
        recent_lines.append(f"{speaker}: {_truncate_text(message.content, limit=140)}")
    rendered_conversation = "\n".join(recent_lines) if recent_lines else "No prior conversation."

    return (
        f"Latest user message:\n{state.input.user_question.strip()}\n\n"
        "Recent conversation:\n"
        f"{rendered_conversation}\n\n"
        "Relevant workspace summary:\n"
        f"{render_prompt_workspace_summary(state)}\n\n"
        "Use the workspace summary and recent conversation as bounded context. Do not assume missing fields exist."
    )


def _truncate_text(text: str, *, limit: int) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3] + "..."


def _build_compiled_swarm(
    *,
    chat_model: Any,
    llm_adapter: Any,
    duckdb_workspace: Any | None,
    callbacks: list[Any] | None,
    checkpointer: InMemorySaver | None,
) -> Any:
    swarm_builder = create_swarm(
        [
            build_router_agent(chat_model=chat_model),
            build_data_prep_agent(
                chat_model=chat_model,
                llm_adapter=llm_adapter,
                duckdb_workspace=duckdb_workspace,
                callbacks=callbacks,
            ),
            build_analysis_agent(
                chat_model=chat_model,
                llm_adapter=llm_adapter,
                duckdb_workspace=duckdb_workspace,
                callbacks=callbacks,
            ),
        ],
        default_active_agent="router",
        state_schema=RuntimeSwarmState,
    )
    return swarm_builder.compile(checkpointer=checkpointer)


def _extract_latest_assistant_response(messages: list[Any]) -> str:
    for message in reversed(messages):
        if isinstance(message, AIMessage):
            content = getattr(message, "content", "")
            if isinstance(content, str) and content.strip():
                return content.strip()
            if isinstance(content, list):
                text_parts: list[str] = []
                for item in content:
                    if isinstance(item, str) and item.strip():
                        text_parts.append(item.strip())
                    elif isinstance(item, dict) and item.get("type") == "text":
                        text = str(item.get("text", "")).strip()
                        if text:
                            text_parts.append(text)
                if text_parts:
                    return "\n".join(text_parts)
    return "The workspace was updated for this turn."
