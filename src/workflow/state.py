from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


StageStatus = Literal["not_started", "running", "completed", "error"]
WorkflowStatus = Literal["idle", "running", "completed", "error"]
SemanticType = Literal["numeric", "categorical", "datetime", "boolean", "text", "unknown"]
ChartType = Literal["line", "bar"]


STAGE_SPECS: list[tuple[str, str]] = [
    ("input_intake", "Input Intake"),
    ("dataset_profiling", "Dataset Profiling"),
    ("question_interpretation", "Question Interpretation"),
    ("analysis_planning", "Analysis Planning"),
    ("analysis_execution", "Analysis Execution"),
    ("branch_generation", "Branch Generation"),
    ("human_decision_wait_state", "Human Decision Wait State"),
    ("follow_up_execution", "Follow-Up Execution"),
    ("critic_pass", "Critic Pass"),
    ("brief_generation", "Brief Generation"),
    ("final_packaging", "Final Packaging"),
]


class StageState(BaseModel):
    key: str
    label: str
    status: StageStatus = "not_started"
    detail: str | None = None


def build_default_stage_states() -> dict[str, StageState]:
    return {
        key: StageState(key=key, label=label)
        for key, label in STAGE_SPECS
    }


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


class QuestionInterpretation(BaseModel):
    analysis_type: str
    analysis_objective: str
    focus_metric: str | None = None
    supporting_metrics: list[str] = Field(default_factory=list)
    time_column: str | None = None
    time_grain: str | None = None
    comparison_basis: str = "previous_period"
    segment_columns: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    supported: bool = True
    unsupported_reason: str | None = None


class ToolPlanStep(BaseModel):
    name: str
    purpose: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class PlanningState(BaseModel):
    question_interpretation: QuestionInterpretation | None = None
    analysis_objective: str | None = None
    analysis_plan: list[str] = Field(default_factory=list)
    tool_plan: list[ToolPlanStep] = Field(default_factory=list)


class EvidenceTable(BaseModel):
    title: str
    description: str | None = None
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


class ExecutionState(BaseModel):
    executed_tools: list[str] = Field(default_factory=list)
    tool_outputs: dict[str, Any] = Field(default_factory=dict)
    evidence_tables: list[EvidenceTable] = Field(default_factory=list)
    chart_outputs: list[ChartOutput] = Field(default_factory=list)
    insight_summaries: list[str] = Field(default_factory=list)
    candidate_conclusion: str | None = None
    follow_up_placeholder: str | None = None


class BranchingState(BaseModel):
    branch_placeholder: str | None = None
    wait_state_placeholder: str | None = None


class CriticState(BaseModel):
    critic_placeholder: str | None = None


class ArtifactState(BaseModel):
    brief_placeholder: str | None = None
    packaging_placeholder: str | None = None


class WorkflowState(BaseModel):
    session_id: str = Field(default_factory=lambda: uuid4().hex)
    input: SessionInputState = Field(default_factory=SessionInputState)
    data_context: DataContextState = Field(default_factory=DataContextState)
    planning: PlanningState = Field(default_factory=PlanningState)
    execution: ExecutionState = Field(default_factory=ExecutionState)
    branching: BranchingState = Field(default_factory=BranchingState)
    critic: CriticState = Field(default_factory=CriticState)
    artifact: ArtifactState = Field(default_factory=ArtifactState)
    stages: dict[str, StageState] = Field(default_factory=build_default_stage_states)
    stage_outputs: dict[str, str] = Field(default_factory=dict)
    current_step: str | None = None
    status: WorkflowStatus = "idle"
    errors: list[str] = Field(default_factory=list)
