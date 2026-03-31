from __future__ import annotations

from typing import Any

from src.llm.local_provider import LocalLLMError
from src.workflow.state import DatasetProfile, QuestionInterpretation, SchemaSummary, ToolPlanStep


SUPPORTED_ANALYSIS_TYPES = {
    "change_diagnosis",
    "trend_summary",
    "segment_comparison",
}

CHANGE_DIAGNOSIS_KEYWORDS = [
    "why",
    "driver",
    "drivers",
    "decline",
    "drop",
    "decrease",
    "increase",
    "changed",
    "change",
]
TREND_KEYWORDS = [
    "trend",
    "over time",
    "over-time",
    "monthly",
    "quarterly",
    "yearly",
    "week over week",
    "month over month",
    "year over year",
    "yoy",
    "qoq",
]
COMPARISON_KEYWORDS = ["compare", "comparison", "versus", "vs"]
SEGMENT_DIMENSION_KEYWORDS = [
    "region",
    "category",
    "segment",
    "customer",
    "product",
]
KNOWN_METRIC_TERMS: dict[str, list[str]] = {
    "profit": ["profit", "profits"],
    "revenue": ["revenue", "revenues", "sales"],
    "cost": ["cost", "costs", "expense", "expenses"],
    "price": ["price", "prices", "pricing", "unit price", "unit-price"],
    "margin": ["margin", "margins"],
    "quantity": ["quantity", "quantities", "units", "volume"],
}


def interpret_question(
    *,
    question: str,
    schema_summary: SchemaSummary,
    dataset_profile: DatasetProfile,
    llm_provider: Any,
) -> QuestionInterpretation:
    system_prompt = (
        "You are the planning model inside a bounded analytics copilot. "
        "Use only the provided schema. Output JSON only with these keys: "
        "analysis_type, analysis_objective, focus_metric, supporting_metrics, "
        "time_column, comparison_basis, segment_columns, notes, supported, unsupported_reason."
    )
    user_prompt = (
        f"User question: {question}\n"
        f"Numeric columns: {dataset_profile.numeric_columns}\n"
        f"Categorical columns: {dataset_profile.categorical_columns}\n"
        f"Likely time columns: {dataset_profile.likely_time_columns}\n"
        f"All columns: {schema_summary.column_names}\n"
        "Supported analysis types: change_diagnosis, trend_summary, segment_comparison.\n"
        "Prefer a profit/revenue/cost change diagnosis when the question asks why a metric changed."
    )

    raw_interpretation = llm_provider.generate_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=384,
    )

    return _normalize_interpretation(
        raw_interpretation=raw_interpretation,
        question=question,
        schema_summary=schema_summary,
        dataset_profile=dataset_profile,
    )


def synthesize_analysis_plan(
    *,
    interpretation: QuestionInterpretation,
    tool_plan: list[ToolPlanStep],
    llm_provider: Any,
) -> list[str]:
    system_prompt = (
        "You turn a bounded analytics tool plan into 3 to 5 concise plan bullets. "
        "Output JSON only with a single key: analysis_plan_steps."
    )
    user_prompt = (
        f"Objective: {interpretation.analysis_objective}\n"
        f"Analysis type: {interpretation.analysis_type}\n"
        f"Focus metric: {interpretation.focus_metric}\n"
        f"Tool plan: {[step.model_dump(mode='json') for step in tool_plan]}"
    )

    try:
        response = llm_provider.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=256,
        )
    except ValueError:
        return _build_fallback_plan(tool_plan)
    except LocalLLMError:
        raise

    plan_steps = response.get("analysis_plan_steps", [])
    if not isinstance(plan_steps, list) or not plan_steps:
        return _build_fallback_plan(tool_plan)

    return [str(step).strip() for step in plan_steps if str(step).strip()]


def build_tool_plan(interpretation: QuestionInterpretation) -> list[ToolPlanStep]:
    if not interpretation.supported:
        return []

    steps = [
        ToolPlanStep(
            name="compare_periods",
            purpose="Measure the latest period against the previous period for the focus metric and supporting metrics.",
            parameters={
                "focus_metric": interpretation.focus_metric,
                "supporting_metrics": interpretation.supporting_metrics,
                "time_column": interpretation.time_column,
                "time_grain": interpretation.time_grain,
            },
        ),
        ToolPlanStep(
            name="prepare_time_series",
            purpose="Build trend-ready metric totals across the detected time grain.",
            parameters={
                "focus_metric": interpretation.focus_metric,
                "time_column": interpretation.time_column,
                "time_grain": interpretation.time_grain,
            },
        ),
    ]

    for segment_column in interpretation.segment_columns[:2]:
        steps.append(
            ToolPlanStep(
                name="compare_segments",
                purpose=f"Compare the focus metric by `{segment_column}` across the latest two periods.",
                parameters={
                    "segment_column": segment_column,
                    "focus_metric": interpretation.focus_metric,
                },
            )
        )
        steps.append(
            ToolPlanStep(
                name="rank_contributors",
                purpose=f"Rank the largest negative contributors by `{segment_column}`.",
                parameters={
                    "segment_column": segment_column,
                    "focus_metric": interpretation.focus_metric,
                },
            )
        )

    steps.append(
        ToolPlanStep(
            name="prepare_chart_data",
            purpose="Prepare lightweight line and bar chart payloads from the deterministic outputs.",
        )
    )
    steps.append(
        ToolPlanStep(
            name="package_evidence",
            purpose="Package evidence tables and chart-ready outputs for grounded synthesis.",
        )
    )
    return steps


def _normalize_interpretation(
    *,
    raw_interpretation: dict[str, Any],
    question: str,
    schema_summary: SchemaSummary,
    dataset_profile: DatasetProfile,
) -> QuestionInterpretation:
    numeric_columns = dataset_profile.numeric_columns
    categorical_columns = dataset_profile.categorical_columns
    likely_time_columns = dataset_profile.likely_time_columns
    question_lower = question.lower()
    requested_metric = _resolve_requested_metric(question_lower, numeric_columns)
    requested_segments = _resolve_requested_segments(question_lower, categorical_columns)
    detected_analysis_type = _detect_supported_analysis_type(question_lower, requested_segments)

    analysis_type = detected_analysis_type or str(raw_interpretation.get("analysis_type") or "").strip().lower()
    if analysis_type not in SUPPORTED_ANALYSIS_TYPES:
        analysis_type = "change_diagnosis"

    focus_metric = requested_metric["column"]

    supporting_metrics = _pick_columns(
        raw_values=raw_interpretation.get("supporting_metrics"),
        available_columns=numeric_columns,
        preferred_keywords=_supporting_metric_keywords(focus_metric),
        limit=3,
        exclude={focus_metric} if focus_metric else set(),
    )

    time_column = _pick_column(
        raw_value=raw_interpretation.get("time_column"),
        available_columns=likely_time_columns or schema_summary.column_names,
        preferred_keywords=["date", "time", "month", "quarter", "year"],
    )

    if not time_column and likely_time_columns:
        time_column = likely_time_columns[0]

    segment_columns = _pick_columns(
        raw_values=raw_interpretation.get("segment_columns"),
        available_columns=categorical_columns,
        preferred_keywords=requested_segments or ["region", "category", "segment", "customer"],
        limit=3,
    )

    supported = True
    unsupported_reason: str | None = None

    if _looks_meaningless_question(question_lower):
        supported = False
        unsupported_reason = (
            "The question could not be understood. Ask a business question about a named metric such as profit, revenue, or cost."
        )
    elif requested_metric["requested_term"] and not focus_metric:
        supported = False
        unsupported_reason = (
            f"The question asks about `{requested_metric['requested_term']}`, but the uploaded CSV does not contain a matching numeric metric."
        )
    elif detected_analysis_type is None:
        supported = False
        unsupported_reason = (
            "The current MVP supports change diagnosis, trend summaries, and segment comparisons over a named metric."
        )
    elif not focus_metric:
        supported = False
        unsupported_reason = (
            "The current MVP needs a question that names a supported metric such as profit, revenue, or cost."
        )
    elif analysis_type in {"change_diagnosis", "trend_summary"} and not time_column:
        supported = False
        unsupported_reason = "The question requires a usable time column, but none was detected in the uploaded CSV."

    if not segment_columns and analysis_type == "change_diagnosis":
        segment_columns = categorical_columns[:2]

    time_grain = None
    if time_column:
        time_grain = raw_interpretation.get("time_grain")
        if time_grain not in {"quarter", "month", "day"}:
            time_grain = _infer_time_grain_from_question(question_lower)

    objective = str(raw_interpretation.get("analysis_objective") or "").strip()
    if not objective:
        objective = _fallback_objective(
            analysis_type=analysis_type,
            focus_metric=focus_metric,
            time_grain=time_grain,
        )

    notes = raw_interpretation.get("notes") or []
    if not isinstance(notes, list):
        notes = []

    return QuestionInterpretation(
        analysis_type=analysis_type,
        analysis_objective=objective,
        focus_metric=focus_metric,
        supporting_metrics=supporting_metrics,
        time_column=time_column,
        time_grain=time_grain,
        comparison_basis=str(raw_interpretation.get("comparison_basis") or "previous_period"),
        segment_columns=segment_columns,
        notes=[str(note) for note in notes if str(note).strip()],
        supported=supported,
        unsupported_reason=unsupported_reason,
    )


def _build_fallback_plan(tool_plan: list[ToolPlanStep]) -> list[str]:
    return [step.purpose for step in tool_plan]


def _resolve_requested_metric(question_lower: str, numeric_columns: list[str]) -> dict[str, str | None]:
    normalized_columns = {column.lower(): column for column in numeric_columns}

    for column in numeric_columns:
        lowered = column.lower()
        if lowered in question_lower:
            return {"requested_term": lowered, "column": column}

    for canonical_metric, aliases in KNOWN_METRIC_TERMS.items():
        if any(alias in question_lower for alias in aliases):
            for column in numeric_columns:
                lowered_column = column.lower()
                if canonical_metric in lowered_column:
                    return {"requested_term": canonical_metric, "column": column}
                if any(alias in lowered_column for alias in aliases):
                    return {"requested_term": canonical_metric, "column": column}
            return {"requested_term": canonical_metric, "column": None}

    return {"requested_term": None, "column": None}


def _resolve_requested_segments(question_lower: str, categorical_columns: list[str]) -> list[str]:
    resolved: list[str] = []
    for keyword in SEGMENT_DIMENSION_KEYWORDS:
        if keyword not in question_lower:
            continue
        for column in categorical_columns:
            if keyword in column.lower() and column not in resolved:
                resolved.append(column)
    return resolved


def _detect_supported_analysis_type(question_lower: str, requested_segments: list[str]) -> str | None:
    if any(keyword in question_lower for keyword in CHANGE_DIAGNOSIS_KEYWORDS):
        return "change_diagnosis"
    if any(keyword in question_lower for keyword in TREND_KEYWORDS):
        return "trend_summary"
    if any(keyword in question_lower for keyword in COMPARISON_KEYWORDS):
        return "segment_comparison"
    if " by " in question_lower and requested_segments:
        return "segment_comparison"
    return None


def _looks_meaningless_question(question_lower: str) -> bool:
    stripped = question_lower.strip()
    if len(stripped) < 4:
        return True
    alpha_tokens = [token for token in stripped.replace("?", " ").split() if any(char.isalpha() for char in token)]
    if not alpha_tokens:
        return True
    return len(alpha_tokens) == 1 and alpha_tokens[0] not in {
        "price",
        "prices",
        "profit",
        "revenue",
        "sales",
        "cost",
        "margin",
    }


def _supporting_metric_keywords(focus_metric: str | None) -> list[str]:
    if focus_metric is None:
        return []
    lowered = focus_metric.lower()
    if "profit" in lowered:
        return ["revenue", "sales", "cost", "expense"]
    if "revenue" in lowered or "sales" in lowered:
        return ["profit", "cost", "expense"]
    if "cost" in lowered or "expense" in lowered:
        return ["profit", "revenue", "sales"]
    return []


def _pick_column(
    *,
    raw_value: Any,
    available_columns: list[str],
    preferred_keywords: list[str],
) -> str | None:
    raw_text = str(raw_value).strip()
    if raw_text in available_columns:
        return raw_text

    lowered_columns = {column.lower(): column for column in available_columns}
    if raw_text.lower() in lowered_columns:
        return lowered_columns[raw_text.lower()]

    for keyword in preferred_keywords:
        for column in available_columns:
            if keyword in column.lower():
                return column

    return None


def _pick_columns(
    *,
    raw_values: Any,
    available_columns: list[str],
    preferred_keywords: list[str],
    limit: int,
    exclude: set[str] | None = None,
) -> list[str]:
    chosen: list[str] = []
    exclude = exclude or set()
    raw_items = raw_values if isinstance(raw_values, list) else []

    for raw_item in raw_items:
        column = _pick_column(
            raw_value=raw_item,
            available_columns=available_columns,
            preferred_keywords=[],
        )
        if column and column not in chosen and column not in exclude:
            chosen.append(column)
        if len(chosen) >= limit:
            return chosen

    for keyword in preferred_keywords:
        for column in available_columns:
            if column in exclude or column in chosen:
                continue
            if keyword in column.lower():
                chosen.append(column)
            if len(chosen) >= limit:
                return chosen

    return chosen


def _fallback_objective(*, analysis_type: str, focus_metric: str | None, time_grain: str | None) -> str:
    metric = focus_metric or "the primary metric"
    if analysis_type == "change_diagnosis":
        return f"Diagnose why {metric} changed in the latest {time_grain or 'time'} period."
    if analysis_type == "segment_comparison":
        return f"Compare {metric} across the available business segments."
    return f"Summarize the trend of {metric} over time."


def _infer_time_grain_from_question(question_lower: str) -> str:
    if "quarter" in question_lower:
        return "quarter"
    if "month" in question_lower:
        return "month"
    return "quarter"
