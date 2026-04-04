from __future__ import annotations

from typing import Any

from src.llm.chat_model import ChatModelError
from src.workflow.state import DatasetProfile, SchemaSummary, WorkspaceTaskBrief


def build_workspace_task_brief(
    *,
    question: str,
    schema_summary: SchemaSummary,
    dataset_profile: DatasetProfile,
    llm_provider: Any,
    callbacks: list[Any] | None = None,
) -> WorkspaceTaskBrief:
    system_prompt = (
        "You are a bounded planning helper inside a tabular-data copilot. "
        "Use only the provided schema and profile. "
        "Output JSON only with these keys: "
        "analysis_objective, candidate_value_columns, candidate_grouping_columns, candidate_time_fields, "
        "requested_deliverable, needs_transformation, transformation_goals, analysis_goals, "
        "supported, unsupported_reason, notes."
    )
    user_prompt = (
        f"User question: {question}\n"
        f"All columns: {schema_summary.column_names}\n"
        f"Likely time columns: {dataset_profile.likely_time_columns}\n"
        f"Numeric columns: {dataset_profile.numeric_columns}\n"
        f"Categorical columns: {dataset_profile.categorical_columns}\n"
        "Return the most relevant columns and goals for the current question."
    )

    raw_brief = llm_provider.generate_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=384,
        callbacks=callbacks,
    )
    return _normalize_task_brief(
        raw_brief=raw_brief,
        question=question,
        schema_summary=schema_summary,
        dataset_profile=dataset_profile,
    )


def _normalize_task_brief(
    *,
    raw_brief: dict[str, Any],
    question: str,
    schema_summary: SchemaSummary,
    dataset_profile: DatasetProfile,
) -> WorkspaceTaskBrief:
    question_lower = question.lower().strip()
    available_columns = schema_summary.column_names
    numeric_columns = dataset_profile.numeric_columns
    categorical_columns = dataset_profile.categorical_columns
    likely_time_columns = dataset_profile.likely_time_columns

    candidate_value_columns = _pick_columns(
        raw_values=raw_brief.get("candidate_value_columns", raw_brief.get("candidate_metrics")),
        available_columns=numeric_columns,
        fallback_mentions=_detect_column_mentions(question_lower, numeric_columns),
        limit=4,
    )
    candidate_grouping_columns = _pick_columns(
        raw_values=raw_brief.get("candidate_grouping_columns", raw_brief.get("candidate_dimensions")),
        available_columns=categorical_columns,
        fallback_mentions=_detect_column_mentions(question_lower, categorical_columns),
        limit=4,
    )
    candidate_time_fields = _pick_columns(
        raw_values=raw_brief.get("candidate_time_fields"),
        available_columns=likely_time_columns or available_columns,
        fallback_mentions=_detect_column_mentions(question_lower, likely_time_columns or available_columns),
        limit=3,
    )

    supported = bool(raw_brief.get("supported", True))
    unsupported_reason = _normalize_optional_text(raw_brief.get("unsupported_reason"))

    if _looks_meaningless_question(question_lower):
        supported = False
        unsupported_reason = (
            "The question could not be understood. Ask a clearer question about the uploaded data."
        )

    objective = _normalize_optional_text(raw_brief.get("analysis_objective"))
    if not objective:
        objective = "Investigate the user's question against the uploaded tabular data."

    requested_deliverable = _normalize_optional_text(raw_brief.get("requested_deliverable"))
    needs_transformation = bool(raw_brief.get("needs_transformation", False))
    transformation_goals = _normalize_string_list(raw_brief.get("transformation_goals"))
    analysis_goals = _normalize_string_list(raw_brief.get("analysis_goals"))
    notes = _normalize_string_list(raw_brief.get("notes"))

    return WorkspaceTaskBrief(
        analysis_objective=objective,
        candidate_value_columns=candidate_value_columns,
        candidate_grouping_columns=candidate_grouping_columns,
        candidate_time_fields=candidate_time_fields,
        requested_deliverable=requested_deliverable,
        needs_transformation=needs_transformation,
        transformation_goals=transformation_goals,
        analysis_goals=analysis_goals,
        notes=notes,
        supported=supported,
        unsupported_reason=unsupported_reason,
    )


def summarize_task_brief(task_brief: WorkspaceTaskBrief) -> str:
    return (
        f"Objective: {task_brief.analysis_objective}. "
        f"Candidate value columns: {task_brief.candidate_value_columns}. "
        f"Candidate grouping columns: {task_brief.candidate_grouping_columns}. "
        f"Candidate time fields: {task_brief.candidate_time_fields}. "
        f"Needs transformation: {task_brief.needs_transformation}. "
        f"Analysis goals: {task_brief.analysis_goals}."
    )


def _pick_columns(
    *,
    raw_values: Any,
    available_columns: list[str],
    fallback_mentions: list[str],
    limit: int,
) -> list[str]:
    chosen: list[str] = []
    raw_items = raw_values if isinstance(raw_values, list) else []

    for raw_item in raw_items:
        column = _match_column(str(raw_item), available_columns)
        if column and column not in chosen:
            chosen.append(column)
        if len(chosen) >= limit:
            return chosen

    for column in fallback_mentions:
        if column not in chosen:
            chosen.append(column)
        if len(chosen) >= limit:
            return chosen

    return chosen


def _match_column(raw_value: str, available_columns: list[str]) -> str | None:
    raw_text = raw_value.strip()
    if not raw_text:
        return None

    lowered_columns = {column.lower(): column for column in available_columns}
    if raw_text in available_columns:
        return raw_text
    if raw_text.lower() in lowered_columns:
        return lowered_columns[raw_text.lower()]

    for column in available_columns:
        lowered_column = column.lower()
        if raw_text.lower() in lowered_column or lowered_column in raw_text.lower():
            return column
    return None


def _detect_column_mentions(question_lower: str, columns: list[str]) -> list[str]:
    matches: list[str] = []
    for column in columns:
        lowered = column.lower()
        normalized = lowered.replace("_", " ")
        if lowered in question_lower or normalized in question_lower:
            matches.append(column)
    return matches


def _normalize_optional_text(value: Any) -> str | None:
    text = str(value).strip() if value is not None else ""
    return text or None


def _normalize_string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _looks_meaningless_question(question_lower: str) -> bool:
    if len(question_lower) < 4:
        return True
    alpha_tokens = [token for token in question_lower.replace("?", " ").split() if any(char.isalpha() for char in token)]
    return len(alpha_tokens) == 0
