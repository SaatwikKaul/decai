from __future__ import annotations

from collections.abc import Sequence

import pandas as pd
from pandas.api import types as ptypes

from src.workflow.state import ColumnProfile, DatasetProfile, SchemaSummary


def profile_dataframe(dataframe: pd.DataFrame) -> tuple[SchemaSummary, DatasetProfile]:
    """Build a lightweight schema and dataset profile for one dataframe."""

    column_profiles = [_build_column_profile(dataframe[column], len(dataframe)) for column in dataframe.columns]

    likely_time_columns = [
        column.name
        for column in column_profiles
        if column.semantic_type == "datetime"
    ]
    numeric_columns = [
        column.name
        for column in column_profiles
        if column.semantic_type == "numeric"
    ]
    categorical_columns = [
        column.name
        for column in column_profiles
        if column.semantic_type in {"categorical", "boolean"}
    ]

    schema_summary = SchemaSummary(
        row_count=len(dataframe),
        column_count=len(dataframe.columns),
        column_names=[str(column) for column in dataframe.columns],
        columns=column_profiles,
    )

    dataset_profile = DatasetProfile(
        missing_values_total=int(dataframe.isna().sum().sum()),
        columns_with_missing_values=[
            column.name for column in column_profiles if column.missing_count > 0
        ],
        likely_time_columns=likely_time_columns,
        numeric_columns=numeric_columns,
        categorical_columns=categorical_columns,
        data_quality_issues=_build_data_quality_issues(dataframe, column_profiles, numeric_columns),
    )

    return schema_summary, dataset_profile


def _build_column_profile(series: pd.Series, row_count: int) -> ColumnProfile:
    non_null_count = int(series.notna().sum())
    missing_count = int(series.isna().sum())
    semantic_type = _detect_semantic_type(series)

    return ColumnProfile(
        name=str(series.name),
        inferred_dtype=str(series.dtype),
        semantic_type=semantic_type,
        non_null_count=non_null_count,
        missing_count=missing_count,
        missing_pct=round((missing_count / row_count) * 100, 2) if row_count else 0.0,
    )


def _detect_semantic_type(series: pd.Series) -> str:
    if ptypes.is_bool_dtype(series):
        return "boolean"

    if ptypes.is_numeric_dtype(series):
        return "numeric"

    if ptypes.is_datetime64_any_dtype(series):
        return "datetime"

    if _looks_like_datetime(series):
        return "datetime"

    if _looks_categorical(series):
        return "categorical"

    if ptypes.is_object_dtype(series) or ptypes.is_string_dtype(series):
        return "text"

    return "unknown"


def _looks_like_datetime(series: pd.Series) -> bool:
    if not (ptypes.is_object_dtype(series) or ptypes.is_string_dtype(series)):
        return False

    non_null_values = series.dropna()
    if non_null_values.empty:
        return False

    sample_values = non_null_values.astype(str).head(20)
    looks_date_like = sample_values.str.contains(r"\d", regex=True).mean() >= 0.8 and (
        sample_values.str.contains(r"[-/:]", regex=True).mean() >= 0.5
    )
    if not looks_date_like:
        return False

    parsed = pd.to_datetime(non_null_values.astype(str), errors="coerce")
    return bool((parsed.notna().mean()) >= 0.8)


def _looks_categorical(series: pd.Series) -> bool:
    if not (ptypes.is_object_dtype(series) or ptypes.is_string_dtype(series)):
        return False

    non_null_values = series.dropna()
    if non_null_values.empty:
        return False

    unique_count = int(non_null_values.nunique(dropna=True))
    unique_ratio = unique_count / len(non_null_values)
    return unique_count <= 50 and unique_ratio <= 0.9


def _build_data_quality_issues(
    dataframe: pd.DataFrame,
    column_profiles: Sequence[ColumnProfile],
    numeric_columns: Sequence[str],
) -> list[str]:
    issues: list[str] = []

    unnamed_columns = [
        column.name
        for column in column_profiles
        if column.name.startswith("Unnamed:")
    ]
    if unnamed_columns:
        issues.append(f"Unnamed columns detected: {', '.join(unnamed_columns)}.")

    high_missing_columns = [
        column.name
        for column in column_profiles
        if column.missing_pct >= 25.0
    ]
    if high_missing_columns:
        issues.append(
            "Columns with high missingness (>=25%): "
            + ", ".join(high_missing_columns)
            + "."
        )

    constant_columns = [
        str(column_name)
        for column_name in dataframe.columns
        if dataframe[column_name].dropna().nunique() <= 1
    ]
    if constant_columns:
        issues.append(
            "Columns with a single repeated value: "
            + ", ".join(constant_columns)
            + "."
        )

    if not numeric_columns:
        issues.append("No numeric columns were detected for later metric analysis.")

    return issues
