from __future__ import annotations

import pandas as pd

from src.tools.evidence import _dataframe_to_records
from src.workflow.state import ChartOutput


def prepare_line_chart_data(
    dataframe: pd.DataFrame,
    *,
    title: str,
    x_field: str,
    y_field: str,
    description: str | None = None,
) -> ChartOutput:
    chart_frame = dataframe[[x_field, y_field]].copy()
    chart_frame[x_field] = chart_frame[x_field].astype(str)
    return ChartOutput(
        chart_type="line",
        title=title,
        x_field=x_field,
        y_field=y_field,
        description=description,
        data=_dataframe_to_records(chart_frame),
    )


def prepare_bar_chart_data(
    dataframe: pd.DataFrame,
    *,
    title: str,
    x_field: str,
    y_field: str,
    description: str | None = None,
) -> ChartOutput:
    chart_frame = dataframe[[x_field, y_field]].copy()
    chart_frame[x_field] = chart_frame[x_field].astype(str)
    return ChartOutput(
        chart_type="bar",
        title=title,
        x_field=x_field,
        y_field=y_field,
        description=description,
        data=_dataframe_to_records(chart_frame),
    )
