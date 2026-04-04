from __future__ import annotations

from typing import Any

import pandas as pd

from src.workflow.state import ChartOutput, EvidenceTable


def dataframe_to_evidence_table(
    dataframe: pd.DataFrame,
    *,
    title: str,
    description: str | None = None,
    source_result_id: str | None = None,
    source_sql_goal: str | None = None,
    max_rows: int = 10,
) -> EvidenceTable:
    preview = dataframe.head(max_rows).copy()
    return EvidenceTable(
        title=title,
        description=description,
        source_result_id=source_result_id,
        source_sql_goal=source_sql_goal,
        columns=[str(column) for column in preview.columns],
        rows=dataframe_to_records(preview),
    )


def records_to_evidence_table(
    *,
    title: str,
    description: str | None = None,
    columns: list[str],
    rows: list[dict[str, Any]],
    source_result_id: str | None = None,
    source_sql_goal: str | None = None,
    max_rows: int = 10,
) -> EvidenceTable:
    normalized_rows = [
        {str(key): _to_python_value(value) for key, value in row.items()}
        for row in rows[:max_rows]
    ]
    return EvidenceTable(
        title=title,
        description=description,
        source_result_id=source_result_id,
        source_sql_goal=source_sql_goal,
        columns=[str(column) for column in columns],
        rows=normalized_rows,
    )


def package_evidence(
    evidence_tables: list[EvidenceTable],
    chart_outputs: list[ChartOutput],
) -> dict[str, Any]:
    return {
        "tables": [
            {
                "title": table.title,
                "description": table.description,
                "source_result_id": table.source_result_id,
                "source_sql_goal": table.source_sql_goal,
                "columns": table.columns,
                "rows": table.rows[:5],
            }
            for table in evidence_tables
        ],
        "charts": [
            {
                "title": chart.title,
                "chart_type": chart.chart_type,
                "description": chart.description,
                "x_field": chart.x_field,
                "y_field": chart.y_field,
                "series_field": chart.series_field,
                "data_preview": chart.data[:8],
            }
            for chart in chart_outputs
        ],
    }


def dataframe_to_records(dataframe: pd.DataFrame) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for record in dataframe.to_dict(orient="records"):
        records.append({str(key): _to_python_value(value) for key, value in record.items()})
    return records


def _to_python_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:  # pragma: no cover - defensive
            return str(value)
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:  # pragma: no cover - defensive
            return str(value)
    return value
