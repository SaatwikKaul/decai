from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from src.tools.chart_prep import prepare_bar_chart_data, prepare_line_chart_data
from src.tools.dataframe_ops import compare_periods, compare_segments, rank_contributors
from src.tools.evidence import dataframe_to_evidence_table, package_evidence
from src.workflow.state import ChartOutput, EvidenceTable, QuestionInterpretation, ToolPlanStep


@dataclass
class AnalysisExecutionResult:
    executed_tools: list[str]
    tool_outputs: dict[str, Any]
    evidence_tables: list[EvidenceTable]
    chart_outputs: list[ChartOutput]
    insight_summaries: list[str]
    candidate_conclusion: str


def execute_analysis(
    *,
    dataframe: pd.DataFrame,
    question: str,
    interpretation: QuestionInterpretation,
    tool_plan: list[ToolPlanStep],
    llm_provider: Any,
) -> AnalysisExecutionResult:
    focus_metric = interpretation.focus_metric
    time_column = interpretation.time_column
    time_grain = interpretation.time_grain or "quarter"
    supporting_metrics = [
        metric for metric in interpretation.supporting_metrics if metric in dataframe.columns and metric != focus_metric
    ]
    metric_columns = [focus_metric] + supporting_metrics if focus_metric else supporting_metrics

    period_outputs = compare_periods(
        dataframe,
        time_column=time_column,
        metric_columns=metric_columns,
        time_grain=time_grain,
    )
    current_period = str(period_outputs["current_period"])
    previous_period = str(period_outputs["previous_period"])
    time_series = period_outputs["time_series"]
    overall_period_comparison = period_outputs["period_comparison"]

    evidence_tables = [
        dataframe_to_evidence_table(
            overall_period_comparison,
            title=f"{focus_metric} period comparison",
            description=f"Latest {time_grain} versus the previous {time_grain}.",
        )
    ]

    chart_outputs = [
        prepare_line_chart_data(
            time_series,
            title=f"{focus_metric} trend by {time_grain}",
            x_field="__analysis_period_label",
            y_field=focus_metric,
            description="Time trend for the focus metric across the detected periods.",
        )
    ]

    segment_outputs: dict[str, Any] = {}
    primary_driver_chart_source: pd.DataFrame | None = None
    primary_driver_column: str | None = None

    for segment_column in interpretation.segment_columns[:2]:
        comparison = compare_segments(
            dataframe,
            time_column=time_column,
            metric_column=focus_metric,
            segment_column=segment_column,
            time_grain=time_grain,
            current_period=current_period,
            previous_period=previous_period,
        )
        ranked = rank_contributors(comparison, top_n=5, sort_column="delta_abs", ascending=True)

        segment_outputs[segment_column] = {
            "comparison": comparison.to_dict(orient="records"),
            "ranked_contributors": ranked.to_dict(orient="records"),
        }

        evidence_tables.append(
            dataframe_to_evidence_table(
                ranked,
                title=f"Top {focus_metric} contributors by {segment_column}",
                description=f"Biggest negative contributors from {previous_period} to {current_period}.",
            )
        )

        if primary_driver_chart_source is None and not ranked.empty:
            primary_driver_chart_source = ranked
            primary_driver_column = segment_column

    if primary_driver_chart_source is not None and primary_driver_column is not None:
        chart_outputs.append(
            prepare_bar_chart_data(
                primary_driver_chart_source,
                title=f"Largest negative {focus_metric} contributors by {primary_driver_column}",
                x_field=primary_driver_column,
                y_field="delta_abs",
                description="Negative values indicate the largest downward contribution to the latest-period change.",
            )
        )

    tool_outputs = {
        "period_outputs": {
            "current_period": current_period,
            "previous_period": previous_period,
            "time_series": time_series.to_dict(orient="records"),
            "overall_period_comparison": overall_period_comparison.to_dict(orient="records"),
        },
        "segment_outputs": segment_outputs,
    }

    packaged_evidence = package_evidence(evidence_tables, chart_outputs)
    synthesis = synthesize_findings(
        question=question,
        interpretation=interpretation,
        packaged_evidence=packaged_evidence,
        llm_provider=llm_provider,
    )

    return AnalysisExecutionResult(
        executed_tools=[step.name for step in tool_plan],
        tool_outputs=tool_outputs,
        evidence_tables=evidence_tables,
        chart_outputs=chart_outputs,
        insight_summaries=synthesis["insight_summaries"],
        candidate_conclusion=synthesis["candidate_conclusion"],
    )


def synthesize_findings(
    *,
    question: str,
    interpretation: QuestionInterpretation,
    packaged_evidence: dict[str, Any],
    llm_provider: Any,
) -> dict[str, Any]:
    system_prompt = (
        "You are a grounded analytics copilot. Summarize only from the provided evidence. "
        "Output JSON only with keys: insight_summaries, candidate_conclusion."
    )
    user_prompt = (
        f"Question: {question}\n"
        f"Objective: {interpretation.analysis_objective}\n"
        f"Interpretation: {interpretation.model_dump(mode='json')}\n"
        f"Evidence: {packaged_evidence}"
    )

    try:
        response = llm_provider.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=384,
        )
    except ValueError:
        return _fallback_synthesis(packaged_evidence)

    insight_summaries = response.get("insight_summaries", [])
    candidate_conclusion = str(response.get("candidate_conclusion") or "").strip()

    if not isinstance(insight_summaries, list) or not insight_summaries or not candidate_conclusion:
        return _fallback_synthesis(packaged_evidence)

    return {
        "insight_summaries": [str(item).strip() for item in insight_summaries if str(item).strip()],
        "candidate_conclusion": candidate_conclusion,
    }


def _fallback_synthesis(packaged_evidence: dict[str, Any]) -> dict[str, Any]:
    first_table = packaged_evidence["tables"][0] if packaged_evidence["tables"] else {}
    top_row = first_table.get("rows", [{}])[0] if first_table.get("rows") else {}
    metric = top_row.get("metric", "the focus metric")
    delta_abs = top_row.get("delta_abs")
    current_period = top_row.get("current_period", "the latest period")
    previous_period = top_row.get("previous_period", "the previous period")

    insights = [
        f"{metric} changed by {delta_abs} between {previous_period} and {current_period}.",
        "The deterministic evidence tables show the latest versus previous period totals and the largest negative segment contributors.",
        "Use the segment tables to identify where the decline is concentrated before moving to branch-driven follow-up analysis.",
    ]
    conclusion = (
        f"The latest-period {metric} decline is real in the uploaded data, and the leading negative segment contributors "
        "shown in the evidence tables are the first places to investigate."
    )
    return {
        "insight_summaries": insights,
        "candidate_conclusion": conclusion,
    }
