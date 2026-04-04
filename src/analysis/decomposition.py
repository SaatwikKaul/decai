from __future__ import annotations

from dataclasses import dataclass

from src.workflow.state import DeterministicFinding, QueryResultArtifact, WorkspaceTaskBrief


@dataclass(frozen=True)
class AnalysisQuerySpec:
    kind: str
    title: str
    goal: str
    sql: str


def build_bounded_analysis_query_specs(
    *,
    question: str,
    working_table_name: str,
    task_brief: WorkspaceTaskBrief | None,
    numeric_columns: list[str],
    categorical_columns: list[str],
    likely_time_columns: list[str],
    existing_goals: set[str],
) -> list[AnalysisQuerySpec]:
    lower_question = question.lower()
    value_column = _pick_primary_value_column(
        question=lower_question,
        task_brief=task_brief,
        numeric_columns=numeric_columns,
    )
    if value_column is None:
        return []

    specs: list[AnalysisQuerySpec] = []
    quoted_table = _quote_identifier(working_table_name)
    quoted_value = _quote_identifier(value_column)

    wants_summary = any(
        token in lower_question
        for token in ["summary", "summarize", "overview", "explain", "what stands out", "average", "avg"]
    )
    wants_time = any(token in lower_question for token in ["over time", "by time", "trend", "over date", "by date"])
    wants_group = any(
        token in lower_question
        for token in ["by region", "regions", "by category", "categories", "compare", "across", "group", "segment"]
    )

    if wants_summary or (wants_time or wants_group):
        goal = f"Overall summary of {value_column}"
        if goal not in existing_goals:
            specs.append(
                AnalysisQuerySpec(
                    kind="summary",
                    title=f"Overall summary of {value_column}",
                    goal=goal,
                    sql=(
                        f"SELECT COUNT(*) AS row_count, "
                        f"AVG({quoted_value}) AS avg_{value_column}, "
                        f"MIN({quoted_value}) AS min_{value_column}, "
                        f"MAX({quoted_value}) AS max_{value_column} "
                        f"FROM {quoted_table}"
                    ),
                )
            )

    time_column = _pick_primary_time_column(
        question=lower_question,
        task_brief=task_brief,
        likely_time_columns=likely_time_columns,
    )
    if wants_time and time_column is not None:
        goal = f"{value_column} over {time_column}"
        if goal not in existing_goals:
            specs.append(
                AnalysisQuerySpec(
                    kind="time",
                    title=f"{value_column} over {time_column}",
                    goal=goal,
                    sql=(
                        f"SELECT {_quote_identifier(time_column)} AS time_value, "
                        f"AVG({quoted_value}) AS avg_{value_column}, "
                        f"COUNT(*) AS row_count "
                        f"FROM {quoted_table} "
                        f"GROUP BY {_quote_identifier(time_column)} "
                        f"ORDER BY {_quote_identifier(time_column)}"
                    ),
                )
            )

    grouping_column = _pick_primary_grouping_column(
        question=lower_question,
        task_brief=task_brief,
        categorical_columns=categorical_columns,
    )
    if wants_group and grouping_column is not None:
        goal = f"{value_column} by {grouping_column}"
        if goal not in existing_goals:
            specs.append(
                AnalysisQuerySpec(
                    kind="group",
                    title=f"{value_column} by {grouping_column}",
                    goal=goal,
                    sql=(
                        f"SELECT {_quote_identifier(grouping_column)} AS group_value, "
                        f"AVG({quoted_value}) AS avg_{value_column}, "
                        f"COUNT(*) AS row_count "
                        f"FROM {quoted_table} "
                        f"GROUP BY {_quote_identifier(grouping_column)} "
                        f"ORDER BY avg_{value_column} DESC, group_value"
                    ),
                )
            )

    return specs[:3]


def derive_deterministic_findings(
    query_results: list[QueryResultArtifact],
) -> tuple[list[DeterministicFinding], str | None]:
    findings: list[DeterministicFinding] = []
    conclusion_parts: list[str] = []

    for result in query_results:
        if not result.preview_rows:
            continue
        lower_goal = (result.goal or "").lower()
        first_row = result.preview_rows[0]
        if lower_goal.startswith("overall summary of "):
            metric_name = _extract_metric_name_from_columns(result.columns, prefix="avg_")
            if metric_name is None:
                continue
            avg_value = first_row.get(f"avg_{metric_name}")
            min_value = first_row.get(f"min_{metric_name}")
            max_value = first_row.get(f"max_{metric_name}")
            row_count = first_row.get("row_count")
            findings.append(
                DeterministicFinding(
                    finding_id=f"{result.result_id}:summary",
                    kind="summary",
                    title=f"Overall summary of {metric_name}",
                    summary=(
                        f"Overall, {metric_name} averages {_fmt(avg_value)}, ranging from "
                        f"{_fmt(min_value)} to {_fmt(max_value)} across {row_count} rows."
                    ),
                    source_result_ids=[result.result_id],
                    source_sql_goals=[result.goal] if result.goal else [],
                )
            )
            conclusion_parts.append(
                f"{metric_name} averages {_fmt(avg_value)} overall"
            )
        elif " over " in lower_goal and "time_value" in result.columns:
            metric_name = _extract_metric_name_from_columns(result.columns, prefix="avg_")
            if metric_name is None:
                continue
            start_row = result.preview_rows[0]
            end_row = result.preview_rows[-1]
            findings.append(
                DeterministicFinding(
                    finding_id=f"{result.result_id}:trend",
                    kind="trend",
                    title=f"{metric_name} over time",
                    summary=(
                        f"Over time, avg {metric_name} moves from "
                        f"{_fmt(start_row.get(f'avg_{metric_name}'))} on {start_row.get('time_value')} "
                        f"to {_fmt(end_row.get(f'avg_{metric_name}'))} on {end_row.get('time_value')}."
                    ),
                    source_result_ids=[result.result_id],
                    source_sql_goals=[result.goal] if result.goal else [],
                )
            )
            if all((row.get("row_count") == 1 for row in result.preview_rows)):
                findings.append(
                    DeterministicFinding(
                        finding_id=f"{result.result_id}:caveat:sparse",
                        kind="caveat",
                        title=f"Sparse {metric_name} time buckets",
                        summary=(
                            f"Each {result.columns[0].replace('_value', '')} bucket contains a single row, "
                            "so the time trend is sparse and should be interpreted cautiously."
                        ),
                        source_result_ids=[result.result_id],
                        source_sql_goals=[result.goal] if result.goal else [],
                    )
                )
        elif " by " in lower_goal and "group_value" in result.columns:
            metric_name = _extract_metric_name_from_columns(result.columns, prefix="avg_")
            if metric_name is None:
                continue
            top_row = result.preview_rows[0]
            bottom_row = result.preview_rows[-1]
            findings.append(
                DeterministicFinding(
                    finding_id=f"{result.result_id}:comparison",
                    kind="comparison",
                    title=f"{metric_name} by group",
                    summary=(
                        f"By group, {top_row.get('group_value')} has the highest avg {metric_name} at "
                        f"{_fmt(top_row.get(f'avg_{metric_name}'))}, while "
                        f"{bottom_row.get('group_value')} is lowest at {_fmt(bottom_row.get(f'avg_{metric_name}'))}."
                    ),
                    source_result_ids=[result.result_id],
                    source_sql_goals=[result.goal] if result.goal else [],
                )
            )
            conclusion_parts.append(
                f"{top_row.get('group_value')} is highest and {bottom_row.get('group_value')} is lowest on avg {metric_name}"
            )

    conclusion = None
    if conclusion_parts:
        conclusion = " and ".join(conclusion_parts[:2]) + "."
    return findings, conclusion


def _pick_primary_value_column(
    *,
    question: str,
    task_brief: WorkspaceTaskBrief | None,
    numeric_columns: list[str],
) -> str | None:
    for column in numeric_columns:
        normalized = column.lower().replace("_", " ")
        if column.lower() in question or normalized in question:
            return column
    if task_brief and task_brief.candidate_value_columns:
        for column in task_brief.candidate_value_columns:
            if column in numeric_columns:
                return column
    return numeric_columns[0] if numeric_columns else None


def _pick_primary_grouping_column(
    *,
    question: str,
    task_brief: WorkspaceTaskBrief | None,
    categorical_columns: list[str],
) -> str | None:
    for column in categorical_columns:
        singular = column.lower().rstrip("s")
        normalized = column.lower().replace("_", " ")
        if column.lower() in question or normalized in question or singular in question:
            return column
    if task_brief and task_brief.candidate_grouping_columns:
        for column in task_brief.candidate_grouping_columns:
            if column in categorical_columns:
                return column
    return categorical_columns[0] if categorical_columns else None


def _pick_primary_time_column(
    *,
    question: str,
    task_brief: WorkspaceTaskBrief | None,
    likely_time_columns: list[str],
) -> str | None:
    for column in likely_time_columns:
        normalized = column.lower().replace("_", " ")
        if column.lower() in question or normalized in question:
            return column
    if task_brief and task_brief.candidate_time_fields:
        for column in task_brief.candidate_time_fields:
            if column in likely_time_columns:
                return column
    if len(likely_time_columns) == 1:
        return likely_time_columns[0]
    return likely_time_columns[0] if likely_time_columns else None


def _quote_identifier(identifier: str) -> str:
    escaped = identifier.replace('"', '""')
    return f'"{escaped}"'


def _extract_metric_name_from_columns(columns: list[str], *, prefix: str) -> str | None:
    for column in columns:
        if column.startswith(prefix):
            return column[len(prefix):]
    return None


def _fmt(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)
