from __future__ import annotations

from typing import Any

from src.agents.analysis_orchestrator import execute_analysis
from src.agents.interpreter_planner import build_tool_plan, interpret_question, synthesize_analysis_plan
from src.llm.local_provider import LocalLLMError
from src.tools.data_loader import DataLoadingError, load_csv_bytes
from src.workflow.state import ExecutionState, PlanningState, WorkflowState


def _mark_stage_completed(state: WorkflowState, stage_key: str, detail: str) -> WorkflowState:
    stage = state.stages[stage_key]
    stage.status = "completed"
    stage.detail = detail
    state.current_step = stage_key
    state.stage_outputs[stage_key] = detail
    return state


def _mark_stage_error(state: WorkflowState, stage_key: str, detail: str) -> WorkflowState:
    stage = state.stages[stage_key]
    stage.status = "error"
    stage.detail = detail
    state.current_step = stage_key
    state.stage_outputs[stage_key] = detail
    if detail not in state.errors:
        state.errors.append(detail)
    return state


def run_input_intake(state: WorkflowState) -> WorkflowState:
    if not state.input.uploaded_file_name:
        return _mark_stage_error(state, "input_intake", "Upload a CSV before running the analysis flow.")

    question = state.input.user_question.strip()
    if not question:
        return _mark_stage_error(state, "input_intake", "Enter a natural-language business question before running the analysis flow.")

    detail = f"Captured `{state.input.uploaded_file_name}` and the question `{question}`."
    return _mark_stage_completed(state, "input_intake", detail)


def run_dataset_profiling(state: WorkflowState) -> WorkflowState:
    if state.data_context.load_error:
        detail = f"Dataset profiling could not complete: {state.data_context.load_error}"
        return _mark_stage_error(state, "dataset_profiling", detail)

    if (
        state.data_context.dataset_loaded
        and state.data_context.schema_summary is not None
        and state.data_context.dataset_profile is not None
    ):
        schema = state.data_context.schema_summary
        profile = state.data_context.dataset_profile
        detail = (
            f"Profiled `{state.input.uploaded_file_name}` with {schema.row_count} rows, "
            f"{schema.column_count} columns, {len(profile.numeric_columns)} numeric columns, "
            f"and {len(profile.likely_time_columns)} likely time columns."
        )
        return _mark_stage_completed(state, "dataset_profiling", detail)

    return _mark_stage_error(
        state,
        "dataset_profiling",
        "No dataset profile is available yet. Upload a valid CSV to generate one.",
    )


def run_question_interpretation(state: WorkflowState, llm_provider: Any) -> WorkflowState:
    if state.data_context.schema_summary is None or state.data_context.dataset_profile is None:
        return _mark_stage_error(
            state,
            "question_interpretation",
            "Question interpretation requires a valid dataset profile first.",
        )

    try:
        interpretation = interpret_question(
            question=state.input.user_question,
            schema_summary=state.data_context.schema_summary,
            dataset_profile=state.data_context.dataset_profile,
            llm_provider=llm_provider,
        )
    except LocalLLMError as exc:
        return _mark_stage_error(state, "question_interpretation", str(exc))

    state.planning = PlanningState(question_interpretation=interpretation)

    if not interpretation.supported:
        return _mark_stage_error(
            state,
            "question_interpretation",
            interpretation.unsupported_reason or "The current question is outside the supported Milestone 3 analysis scope.",
        )

    detail = (
        f"Interpreted the question as `{interpretation.analysis_type}` on `{interpretation.focus_metric}` "
        f"using `{interpretation.time_column}` with candidate segment columns {interpretation.segment_columns or ['None']}."
    )
    return _mark_stage_completed(state, "question_interpretation", detail)


def run_analysis_planning(state: WorkflowState, llm_provider: Any) -> WorkflowState:
    interpretation = state.planning.question_interpretation
    if interpretation is None:
        return _mark_stage_error(
            state,
            "analysis_planning",
            "Analysis planning requires a completed question interpretation.",
        )

    tool_plan = build_tool_plan(interpretation)
    try:
        analysis_plan = synthesize_analysis_plan(
            interpretation=interpretation,
            tool_plan=tool_plan,
            llm_provider=llm_provider,
        )
    except LocalLLMError as exc:
        return _mark_stage_error(state, "analysis_planning", str(exc))

    state.planning.analysis_objective = interpretation.analysis_objective
    state.planning.tool_plan = tool_plan
    state.planning.analysis_plan = analysis_plan

    detail = f"Built a deterministic tool plan with {len(tool_plan)} steps for the initial hero analysis flow."
    return _mark_stage_completed(state, "analysis_planning", detail)


def run_analysis_execution(
    state: WorkflowState,
    dataset_bytes: bytes | None,
    llm_provider: Any,
) -> WorkflowState:
    interpretation = state.planning.question_interpretation
    if interpretation is None or not state.planning.tool_plan:
        return _mark_stage_error(
            state,
            "analysis_execution",
            "Analysis execution requires a completed interpretation and tool plan.",
        )

    if dataset_bytes is None:
        return _mark_stage_error(
            state,
            "analysis_execution",
            "The uploaded CSV bytes were not available for deterministic analysis execution.",
        )

    try:
        dataframe = load_csv_bytes(dataset_bytes, file_name=state.input.uploaded_file_name)
        execution_result = execute_analysis(
            dataframe=dataframe,
            question=state.input.user_question,
            interpretation=interpretation,
            tool_plan=state.planning.tool_plan,
            llm_provider=llm_provider,
        )
    except (DataLoadingError, LocalLLMError, ValueError) as exc:
        return _mark_stage_error(state, "analysis_execution", str(exc))

    state.execution = ExecutionState(
        executed_tools=execution_result.executed_tools,
        tool_outputs=execution_result.tool_outputs,
        evidence_tables=execution_result.evidence_tables,
        chart_outputs=execution_result.chart_outputs,
        insight_summaries=execution_result.insight_summaries,
        candidate_conclusion=execution_result.candidate_conclusion,
    )

    detail = (
        f"Executed {len(execution_result.executed_tools)} deterministic tool steps and produced "
        f"{len(execution_result.evidence_tables)} evidence tables plus {len(execution_result.chart_outputs)} charts."
    )
    return _mark_stage_completed(state, "analysis_execution", detail)


def run_branch_generation(state: WorkflowState) -> WorkflowState:
    state.branching.branch_placeholder = (
        "Milestone 3 stops after the first grounded analysis pass. Meaningful branch options arrive in Milestone 4."
    )
    return _mark_stage_completed(
        state,
        "branch_generation",
        state.branching.branch_placeholder,
    )


def run_human_decision_wait_state(state: WorkflowState) -> WorkflowState:
    state.branching.wait_state_placeholder = (
        "No branch pause is active yet. The first user-steerable branch is deferred to Milestone 4."
    )
    return _mark_stage_completed(
        state,
        "human_decision_wait_state",
        state.branching.wait_state_placeholder,
    )


def run_follow_up_execution(state: WorkflowState) -> WorkflowState:
    state.execution.follow_up_placeholder = (
        "No follow-up execution runs in Milestone 3. The hero flow currently ends after the first analysis pass."
    )
    return _mark_stage_completed(
        state,
        "follow_up_execution",
        state.execution.follow_up_placeholder,
    )


def run_critic_pass(state: WorkflowState) -> WorkflowState:
    state.critic.critic_placeholder = (
        "Critic and audit behavior is intentionally deferred until Milestone 5."
    )
    return _mark_stage_completed(
        state,
        "critic_pass",
        state.critic.critic_placeholder,
    )


def run_brief_generation(state: WorkflowState) -> WorkflowState:
    state.artifact.brief_placeholder = (
        "Final decision brief generation is intentionally deferred until Milestone 6."
    )
    return _mark_stage_completed(
        state,
        "brief_generation",
        state.artifact.brief_placeholder,
    )


def run_final_packaging(state: WorkflowState) -> WorkflowState:
    state.artifact.packaging_placeholder = (
        "Artifact packaging is intentionally deferred until the reporting milestone."
    )
    return _mark_stage_completed(
        state,
        "final_packaging",
        state.artifact.packaging_placeholder,
    )
