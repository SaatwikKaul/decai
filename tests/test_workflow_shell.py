from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.app.controller import AppController
from src.workflow.graph import WORKFLOW_STEPS, run_workflow_shell
from src.workflow.state import STAGE_SPECS, WorkflowState


HERO_DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "hero_retail.csv"


@dataclass
class FakeUploadedFile:
    name: str
    content: bytes

    def getvalue(self) -> bytes:
        return self.content


class FakeLLMProvider:
    model_name = "fake-local-model"

    def generate_json(self, *, system_prompt: str, user_prompt: str, max_tokens: int | None = None) -> dict[str, object]:
        if "analysis_type" in system_prompt:
            return {
                "analysis_type": "change_diagnosis",
                "analysis_objective": "Diagnose the latest quarter profit decline and identify the main drivers.",
                "focus_metric": "profit",
                "supporting_metrics": ["revenue", "cost"],
                "time_column": "order_date",
                "comparison_basis": "previous_period",
                "segment_columns": ["region", "category"],
                "notes": ["Focus on the latest quarter versus the previous quarter."],
                "supported": True,
                "unsupported_reason": None,
            }
        if "analysis_plan_steps" in system_prompt:
            return {
                "analysis_plan_steps": [
                    "Compare the latest quarter against the previous quarter for profit, revenue, and cost.",
                    "Break the profit change down by region and category.",
                    "Rank the largest negative contributors and package the evidence for synthesis.",
                ]
            }
        return {
            "insight_summaries": [
                "Profit fell in the latest quarter relative to the previous quarter.",
                "West region and Furniture are the largest negative contributors in the packaged evidence.",
            ],
            "candidate_conclusion": "The profit decline is concentrated in the West/Furniture mix shown in the evidence tables.",
        }


def test_workflow_state_defaults_include_all_stages() -> None:
    state = WorkflowState()

    assert list(state.stages) == [key for key, _ in STAGE_SPECS]
    assert state.status == "idle"
    assert state.current_step is None


def test_workflow_shell_completes_all_stages_in_order() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController({}, llm_provider=FakeLLMProvider())
    controller.sync_inputs(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
        "Why did profit decline last quarter, what are the main drivers, and where should we investigate first?",
    )
    controller.ensure_dataset_profile()
    state = controller.get_state()

    completed_state = run_workflow_shell(
        state,
        dataset_bytes=dataset_bytes,
        llm_provider=FakeLLMProvider(),
    )

    assert completed_state.status == "completed"
    assert completed_state.current_step == "final_packaging"
    assert WORKFLOW_STEPS == [key for key, _ in STAGE_SPECS]
    assert all(stage.status == "completed" for stage in completed_state.stages.values())
    assert completed_state.execution.evidence_tables
    assert completed_state.execution.candidate_conclusion


def test_controller_persists_inputs_and_outputs_across_reload() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    session_state: dict[str, object] = {}
    controller = AppController(session_state, llm_provider=FakeLLMProvider())

    controller.sync_inputs(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
        "Why did profit decline?",
    )
    controller.ensure_dataset_profile()
    controller.run_workflow_shell()

    reloaded_controller = AppController(session_state, llm_provider=FakeLLMProvider())
    reloaded_state = reloaded_controller.get_state()

    assert reloaded_state.input.uploaded_file_name == "hero_retail.csv"
    assert reloaded_state.input.user_question == "Why did profit decline?"
    assert reloaded_state.data_context.dataset_loaded is True
    assert reloaded_state.execution.evidence_tables
    assert reloaded_state.status == "completed"


def test_workflow_shell_fails_clearly_for_unsupported_question() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController({}, llm_provider=FakeLLMProvider())
    controller.sync_inputs(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
        "What are the prices?",
    )
    controller.ensure_dataset_profile()
    state = controller.get_state()

    completed_state = run_workflow_shell(
        state,
        dataset_bytes=dataset_bytes,
        llm_provider=FakeLLMProvider(),
    )

    assert completed_state.status == "error"
    assert completed_state.current_step == "question_interpretation"
    assert completed_state.errors
    assert "price" in completed_state.errors[0].lower() or "supports" in completed_state.errors[0].lower()
