from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.workflow import nodes
from src.workflow.state import (
    ArtifactState,
    BranchingState,
    CriticState,
    ExecutionState,
    PlanningState,
    WorkflowState,
    build_default_stage_states,
)


WORKFLOW_STEPS: list[str] = [
    "input_intake",
    "dataset_profiling",
    "question_interpretation",
    "analysis_planning",
    "analysis_execution",
    "branch_generation",
    "human_decision_wait_state",
    "follow_up_execution",
    "critic_pass",
    "brief_generation",
    "final_packaging",
]


@dataclass
class WorkflowRuntimeContext:
    dataset_bytes: bytes | None = None
    llm_provider: Any | None = None


def run_workflow_shell(
    state: WorkflowState,
    *,
    dataset_bytes: bytes | None = None,
    llm_provider: Any | None = None,
) -> WorkflowState:
    """Run the simple staged workflow for the current MVP milestone."""

    working_state = state.model_copy(deep=True)
    working_state.status = "running"
    working_state.current_step = None
    working_state.errors = []
    working_state.stages = build_default_stage_states()
    working_state.stage_outputs = {}
    working_state.planning = PlanningState()
    working_state.execution = ExecutionState()
    working_state.branching = BranchingState()
    working_state.critic = CriticState()
    working_state.artifact = ArtifactState()

    runtime = WorkflowRuntimeContext(
        dataset_bytes=dataset_bytes,
        llm_provider=llm_provider,
    )

    for stage_key in WORKFLOW_STEPS:
        working_state.stages[stage_key].status = "running"
        working_state = _run_stage(working_state, stage_key, runtime)
        if working_state.stages[stage_key].status == "error":
            working_state.status = "error"
            return working_state

    working_state.status = "completed"
    return working_state


def _run_stage(
    state: WorkflowState,
    stage_key: str,
    runtime: WorkflowRuntimeContext,
) -> WorkflowState:
    if stage_key == "input_intake":
        return nodes.run_input_intake(state)
    if stage_key == "dataset_profiling":
        return nodes.run_dataset_profiling(state)
    if stage_key == "question_interpretation":
        return nodes.run_question_interpretation(state, runtime.llm_provider)
    if stage_key == "analysis_planning":
        return nodes.run_analysis_planning(state, runtime.llm_provider)
    if stage_key == "analysis_execution":
        return nodes.run_analysis_execution(state, runtime.dataset_bytes, runtime.llm_provider)
    if stage_key == "branch_generation":
        return nodes.run_branch_generation(state)
    if stage_key == "human_decision_wait_state":
        return nodes.run_human_decision_wait_state(state)
    if stage_key == "follow_up_execution":
        return nodes.run_follow_up_execution(state)
    if stage_key == "critic_pass":
        return nodes.run_critic_pass(state)
    if stage_key == "brief_generation":
        return nodes.run_brief_generation(state)
    if stage_key == "final_packaging":
        return nodes.run_final_packaging(state)
    raise ValueError(f"Unknown workflow stage: {stage_key}")
