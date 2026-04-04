from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.analysis.evidence_synthesis import synthesize_evidence_findings
from src.analysis.question_brief import build_workspace_task_brief
from src.tools.chart_prep import prepare_bar_chart_data, prepare_line_chart_data
from src.tools.dataframe_ops import compare_periods, compare_segments, rank_contributors
from src.tools.evidence import dataframe_to_evidence_table, package_evidence
from src.workflow.state import DatasetProfile, SchemaSummary


HERO_DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "hero_retail.csv"


class FakeLLMProvider:
    model_name = "fake-api-json-adapter"

    def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
        callbacks: list[object] | None = None,
    ) -> dict[str, object]:
        if "candidate_value_columns" in system_prompt and "analysis_goals" in system_prompt:
            if "prices" in user_prompt.lower():
                return {
                    "analysis_objective": "Clarify what the user is asking for.",
                    "candidate_value_columns": [],
                    "candidate_grouping_columns": [],
                    "candidate_time_fields": [],
                    "requested_deliverable": "answer",
                    "needs_transformation": False,
                    "transformation_goals": [],
                    "analysis_goals": [],
                    "supported": False,
                    "unsupported_reason": "The uploaded CSV does not contain a matching `price` field for this request.",
                    "notes": [],
                }
            return {
                "analysis_objective": "Summarize the key numeric columns and compare the most relevant groupings in the uploaded dataset.",
                "candidate_value_columns": ["profit", "revenue", "cost"],
                "candidate_grouping_columns": ["region", "category"],
                "candidate_time_fields": ["order_date"],
                "requested_deliverable": "grounded summary",
                "needs_transformation": False,
                "transformation_goals": [],
                "analysis_goals": [
                    "Summarize the key numeric columns available in the dataset.",
                    "Compare grouped totals across the most relevant categorical columns.",
                ],
                "supported": True,
                "unsupported_reason": None,
                "notes": ["Use grouping and time fields when they help clarify the answer."],
            }
        return {
            "insight_summaries": [
                "Profit declined in the latest quarter.",
                "Region and category evidence isolate the biggest negative contributors.",
            ],
            "candidate_conclusion": "The decline is concentrated in West/Furniture and should be investigated first.",
        }


def test_task_brief_is_generic_and_structured() -> None:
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

    task_brief = build_workspace_task_brief(
        question="Summarize the important numeric columns, compare the main groupings, and show what looks most notable in this dataset.",
        schema_summary=schema_summary,
        dataset_profile=dataset_profile,
        llm_provider=FakeLLMProvider(),
    )

    assert task_brief.supported is True
    assert task_brief.analysis_objective
    assert task_brief.candidate_value_columns[0] == "profit"
    assert task_brief.candidate_time_fields == ["order_date"]
    assert "region" in task_brief.candidate_grouping_columns


def test_task_brief_rejects_meaningless_input() -> None:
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

    task_brief = build_workspace_task_brief(
        question="asd",
        schema_summary=schema_summary,
        dataset_profile=dataset_profile,
        llm_provider=FakeLLMProvider(),
    )

    assert task_brief.supported is False
    assert task_brief.unsupported_reason is not None


def test_task_brief_rejects_unmatched_metric_request() -> None:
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

    task_brief = build_workspace_task_brief(
        question="What are the prices?",
        schema_summary=schema_summary,
        dataset_profile=dataset_profile,
        llm_provider=FakeLLMProvider(),
    )

    assert task_brief.supported is False
    assert task_brief.unsupported_reason is not None
    assert "price" in task_brief.unsupported_reason.lower()


def test_synthesize_findings_returns_grounded_output_for_hero_evidence() -> None:
    dataframe = pd.read_csv(HERO_DATASET_PATH)
    task_brief = build_workspace_task_brief(
        question="Summarize the important numeric columns, compare the main groupings, and show what looks most notable in this dataset.",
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

    period_outputs = compare_periods(
        dataframe,
        time_column="order_date",
        metric_columns=["profit", "revenue", "cost"],
        time_grain="quarter",
    )
    region_comparison = compare_segments(
        dataframe,
        time_column="order_date",
        metric_column="profit",
        segment_column="region",
        time_grain="quarter",
        current_period="2024Q4",
        previous_period="2024Q3",
    )
    ranked = rank_contributors(region_comparison, top_n=3)
    packaged_evidence = package_evidence(
        [
            dataframe_to_evidence_table(period_outputs["period_comparison"], title="Profit period comparison"),
            dataframe_to_evidence_table(ranked, title="Ranked region contributors"),
        ],
        [
            prepare_line_chart_data(
                period_outputs["time_series"],
                title="Profit trend",
                x_field="__analysis_period_label",
                y_field="profit",
            ),
            prepare_bar_chart_data(
                ranked,
                title="Largest negative contributors",
                x_field="region",
                y_field="delta_abs",
            ),
        ],
    )

    result = synthesize_evidence_findings(
        question="Summarize the important numeric columns, compare the main groupings, and show what looks most notable in this dataset.",
        task_brief=task_brief,
        packaged_evidence=packaged_evidence,
        llm_provider=FakeLLMProvider(),
    )

    assert result["insight_summaries"]
    assert result["candidate_conclusion"]
