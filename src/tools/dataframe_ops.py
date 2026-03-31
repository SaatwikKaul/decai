from __future__ import annotations

from collections.abc import Sequence

import pandas as pd


PERIOD_COLUMN = "__analysis_period"
PERIOD_LABEL_COLUMN = "__analysis_period_label"


def filter_dataframe(dataframe: pd.DataFrame, filters: dict[str, object]) -> pd.DataFrame:
    filtered = dataframe.copy()

    for column, value in filters.items():
        if value is None:
            continue
        if isinstance(value, (list, tuple, set)):
            filtered = filtered[filtered[column].isin(list(value))]
        else:
            filtered = filtered[filtered[column] == value]

    return filtered.copy()


def group_and_aggregate(
    dataframe: pd.DataFrame,
    group_by: Sequence[str],
    metrics: Sequence[str],
) -> pd.DataFrame:
    grouped = dataframe.groupby(list(group_by), dropna=False)[list(metrics)].sum().reset_index()
    return grouped


def compare_periods(
    dataframe: pd.DataFrame,
    *,
    time_column: str,
    metric_columns: Sequence[str],
    time_grain: str,
) -> dict[str, object]:
    prepared = with_period_columns(dataframe, time_column=time_column, time_grain=time_grain)
    period_lookup = _get_period_lookup(prepared)

    if len(period_lookup) < 2:
        raise ValueError("At least two complete periods are required for change diagnosis.")

    current_label = period_lookup.iloc[-1][PERIOD_LABEL_COLUMN]
    previous_label = period_lookup.iloc[-2][PERIOD_LABEL_COLUMN]

    time_series = group_and_aggregate(
        prepared,
        group_by=[PERIOD_LABEL_COLUMN],
        metrics=metric_columns,
    )
    time_series = (
        period_lookup[[PERIOD_LABEL_COLUMN]]
        .merge(time_series, on=PERIOD_LABEL_COLUMN, how="left")
        .fillna(0)
    )

    current_rows = filter_dataframe(prepared, {PERIOD_LABEL_COLUMN: current_label})
    previous_rows = filter_dataframe(prepared, {PERIOD_LABEL_COLUMN: previous_label})

    comparison_rows: list[dict[str, object]] = []
    for metric in metric_columns:
        current_value = float(current_rows[metric].sum())
        previous_value = float(previous_rows[metric].sum())
        delta_abs = current_value - previous_value
        delta_pct = ((delta_abs / previous_value) * 100.0) if previous_value else None
        comparison_rows.append(
            {
                "metric": metric,
                "current_period": current_label,
                "previous_period": previous_label,
                "current_value": round(current_value, 2),
                "previous_value": round(previous_value, 2),
                "delta_abs": round(delta_abs, 2),
                "delta_pct": round(delta_pct, 2) if delta_pct is not None else None,
            }
        )

    comparison = pd.DataFrame(comparison_rows)

    return {
        "time_series": time_series,
        "period_comparison": comparison,
        "current_period": current_label,
        "previous_period": previous_label,
    }


def compare_segments(
    dataframe: pd.DataFrame,
    *,
    time_column: str,
    metric_column: str,
    segment_column: str,
    time_grain: str,
    current_period: str,
    previous_period: str,
) -> pd.DataFrame:
    prepared = with_period_columns(dataframe, time_column=time_column, time_grain=time_grain)
    filtered = filter_dataframe(
        prepared,
        {PERIOD_LABEL_COLUMN: [current_period, previous_period]},
    )

    grouped = group_and_aggregate(
        filtered,
        group_by=[segment_column, PERIOD_LABEL_COLUMN],
        metrics=[metric_column],
    )

    pivoted = (
        grouped.pivot(index=segment_column, columns=PERIOD_LABEL_COLUMN, values=metric_column)
        .fillna(0)
        .reset_index()
    )

    if current_period not in pivoted.columns:
        pivoted[current_period] = 0.0
    if previous_period not in pivoted.columns:
        pivoted[previous_period] = 0.0

    current_values = pivoted[current_period].astype(float)
    previous_values = pivoted[previous_period].astype(float)
    delta_abs = current_values - previous_values
    delta_pct = delta_abs.divide(previous_values.where(previous_values != 0)).mul(100.0)

    result = pd.DataFrame(
        {
            segment_column: pivoted[segment_column],
            "current_period": current_period,
            "previous_period": previous_period,
            "current_value": current_values.round(2),
            "previous_value": previous_values.round(2),
            "delta_abs": delta_abs.round(2),
            "delta_pct": delta_pct.round(2),
        }
    )

    return result.sort_values("delta_abs", ascending=True, na_position="last").reset_index(drop=True)


def rank_contributors(
    comparison_dataframe: pd.DataFrame,
    *,
    top_n: int = 5,
    sort_column: str = "delta_abs",
    ascending: bool = True,
) -> pd.DataFrame:
    ranked = comparison_dataframe.sort_values(sort_column, ascending=ascending, na_position="last")
    return ranked.head(top_n).reset_index(drop=True)


def with_period_columns(
    dataframe: pd.DataFrame,
    *,
    time_column: str,
    time_grain: str,
) -> pd.DataFrame:
    prepared = dataframe.copy()
    prepared[time_column] = pd.to_datetime(prepared[time_column], errors="coerce")
    prepared = prepared.dropna(subset=[time_column]).copy()

    if prepared.empty:
        raise ValueError(f"The selected time column `{time_column}` does not contain parseable dates.")

    if time_grain == "quarter":
        prepared[PERIOD_COLUMN] = prepared[time_column].dt.to_period("Q")
    elif time_grain == "month":
        prepared[PERIOD_COLUMN] = prepared[time_column].dt.to_period("M")
    else:
        prepared[PERIOD_COLUMN] = prepared[time_column].dt.to_period("D")

    prepared[PERIOD_LABEL_COLUMN] = prepared[PERIOD_COLUMN].astype(str)
    return prepared


def infer_time_grain(question: str, time_column_values: pd.Series) -> str:
    question_lower = question.lower()
    if "quarter" in question_lower:
        return "quarter"
    if "month" in question_lower:
        return "month"

    parsed = pd.to_datetime(time_column_values, errors="coerce").dropna()
    if parsed.empty:
        return "month"

    span_days = (parsed.max() - parsed.min()).days
    if span_days >= 120:
        return "quarter"
    if span_days >= 28:
        return "month"
    return "day"


def _get_period_lookup(prepared: pd.DataFrame) -> pd.DataFrame:
    return (
        prepared[[PERIOD_COLUMN, PERIOD_LABEL_COLUMN]]
        .drop_duplicates()
        .sort_values(PERIOD_COLUMN)
        .reset_index(drop=True)
    )
