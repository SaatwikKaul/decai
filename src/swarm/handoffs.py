from __future__ import annotations

import re
from typing import Annotated, Any

from langchain.tools import InjectedState, InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command
from langgraph_swarm.handoff import METADATA_KEY_HANDOFF_DESTINATION

from src.workflow.handoffs import hand_off
from src.workflow.state import WorkflowState, get_evidence_refs, get_workspace_summary


WHITESPACE_RE = re.compile(r"\s+")


def create_logged_handoff_tool(
    *,
    agent_name: str,
    name: str | None = None,
    description: str | None = None,
):
    if name is None:
        normalized_name = WHITESPACE_RE.sub("_", agent_name.strip()).lower()
        name = f"transfer_to_{normalized_name}"

    if description is None:
        description = f"Hand off to `{agent_name}` when that agent should take ownership of the next step."

    @tool(name, description=description)
    def handoff_to_agent(
        reason: str,
        state: Annotated[Any, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        workflow_state: WorkflowState = state["workflow_state"]
        active_agent = workflow_state.runtime.active_agent or "router"
        updated_workflow_state = hand_off(
            workflow_state,
            from_agent=active_agent,
            to_agent=agent_name,
            reason=reason,
            evidence_refs=get_evidence_refs(workflow_state),
            payload={
                "reason": reason,
                "workspace_summary": get_workspace_summary(workflow_state),
            },
        )

        tool_message = ToolMessage(
            content=f"Successfully transferred to {agent_name}: {reason}",
            name=name,
            tool_call_id=tool_call_id,
        )

        return Command(
            goto=agent_name,
            graph=Command.PARENT,
            update={
                "messages": [*state["messages"], tool_message],
                "active_agent": agent_name,
                "workflow_state": updated_workflow_state,
            },
        )

    handoff_to_agent.metadata = {METADATA_KEY_HANDOFF_DESTINATION: agent_name}
    return handoff_to_agent
