from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.agents.analysis_orchestrator import execute_analysis
from src.agents.interpreter_planner import build_tool_plan, interpret_question, synthesize_analysis_plan
from src.workflow.state import DatasetProfile, SchemaSummary


HERO_DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "hero_retail.csv"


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
                "notes": ["Use the latest quarter versus the previous quarter."],
                "supported": True,
                "unsupported_reason": None,
            }
        if "analysis_plan_steps" in system_prompt:
            return {
                "analysis_plan_steps": [
                    "Measure the latest quarter versus the previous quarter for profit, revenue, and cost.",
                    "Break the decline down by region and category.",
                    "Rank the biggest negative contributors and package chart-ready evidence.",
                ]
            }
        return {
            "insight_summaries": [
                "Profit declined in the latest quarter.",
                "Region and category evidence isolate the biggest negative contributors.",
            ],
            "candidate_conclusion": "The decline is concentrated in West/Furniture and should be investigated first.",
        }


def test_question_interpretation_and_tool_plan_are_structured() -> None:
    schema_summary = SchemaSummary(
        row_count=12,
        column_count=7,
        column_names=["order_date", "region", "category", "customer_segment", "revenue", "cost", "profit"],
    )
    dataset_profile = DatasetProfile(
        likely_time_columns=["order_date"],
        numeric_columns=["revenue", "cost", "profit"],
        categorical_columns=["region", "category", "customer_segment"],
    )

    interpretation = interpret_question(
        question="Why did profit decline last quarter, what are the main drivers, and where should we investigate first?",
        schema_summary=schema_summary,
        dataset_profile=dataset_profile,
        llm_provider=FakeLLMProvider(),
    )
    tool_plan = build_tool_plan(interpretation)
    analysis_plan = synthesize_analysis_plan(
        interpretation=interpretation,
        tool_plan=tool_plan,
        llm_provider=FakeLLMProvider(),
    )

    assert interpretation.supported is True
    assert interpretation.analysis_type == "change_diagnosis"
    assert interpretation.focus_metric == "profit"
    assert interpretation.time_column == "order_date"
    assert tool_plan
    assert tool_plan[0].name == "compare_periods"
    assert analysis_plan


def test_question_interpretation_rejects_meaningless_input() -> None:
    schema_summary = SchemaSummary(
        row_count=12,
        column_count=7,
        column_names=["order_date", "region", "category", "customer_segment", "revenue", "cost", "profit"],
    )
    dataset_profile = DatasetProfile(
        likely_time_columns=["order_date"],
        numeric_columns=["revenue", "cost", "profit"],
        categorical_columns=["region", "category", "customer_segment"],
    )

    interpretation = interpret_question(
        question="asd",
        schema_summary=schema_summary,
        dataset_profile=dataset_profile,
        llm_provider=FakeLLMProvider(),
    )

    assert interpretation.supported is False
    assert interpretation.unsupported_reason is not None


def test_question_interpretation_rejects_unmatched_metric_request() -> None:
    schema_summary = SchemaSummary(
        row_count=12,
        column_count=7,
        column_names=["order_date", "region", "category", "customer_segment", "revenue", "cost", "profit"],
    )
    dataset_profile = DatasetProfile(
        likely_time_columns=["order_date"],
        numeric_columns=["revenue", "cost", "profit"],
        categorical_columns=["region", "category", "customer_segment"],
    )

    interpretation = interpret_question(
        question="What are the prices?",
        schema_summary=schema_summary,
        dataset_profile=dataset_profile,
        llm_provider=FakeLLMProvider(),
    )

    assert interpretation.supported is False
    assert interpretation.unsupported_reason is not None
    assert "price" in interpretation.unsupported_reason.lower()


def test_execute_analysis_returns_grounded_findings_for_hero_flow() -> None:
    dataframe = pd.read_csv(HERO_DATASET_PATH)
    interpretation = interpret_question(
        question="Why did profit decline last quarter, what are the main drivers, and where should we investigate first?",
        schema_summary=SchemaSummary(
            row_count=len(dataframe),
            column_count=len(dataframe.columns),
            column_names=list(dataframe.columns),
        ),
        dataset_profile=DatasetProfile(
            likely_time_columns=["order_date"],
            numeric_columns=["revenue", "cost", "profit"],
            categorical_columns=["region", "category", "customer_segment"],
        ),
        llm_provider=FakeLLMProvider(),
    )
    tool_plan = build_tool_plan(interpretation)

    result = execute_analysis(
        dataframe=dataframe,
        question="Why did profit decline last quarter, what are the main drivers, and where should we investigate first?",
        interpretation=interpretation,
        tool_plan=tool_plan,
        llm_provider=FakeLLMProvider(),
    )

    assert result.executed_tools
    assert result.evidence_tables
    assert result.chart_outputs
    assert result.insight_summaries
    assert "West" in str(result.evidence_tables[1].rows[0])
    assert result.candidate_conclusion
