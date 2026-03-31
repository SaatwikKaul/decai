from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.tools.chart_prep import prepare_bar_chart_data, prepare_line_chart_data
from src.tools.dataframe_ops import compare_periods, compare_segments, filter_dataframe, group_and_aggregate, rank_contributors
from src.tools.evidence import dataframe_to_evidence_table, package_evidence


HERO_DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "hero_retail.csv"


def load_hero_dataframe() -> pd.DataFrame:
    return pd.read_csv(HERO_DATASET_PATH)


def test_filter_dataframe_returns_expected_subset() -> None:
    dataframe = load_hero_dataframe()

    filtered = filter_dataframe(dataframe, {"region": "West", "category": "Furniture"})

    assert len(filtered) == 4
    assert set(filtered["region"]) == {"West"}


def test_group_and_aggregate_sums_metrics_by_group() -> None:
    dataframe = load_hero_dataframe()

    grouped = group_and_aggregate(dataframe, group_by=["region"], metrics=["profit"])

    west_profit = grouped.loc[grouped["region"] == "West", "profit"].iloc[0]
    assert west_profit == 3130


def test_compare_periods_computes_latest_vs_previous_quarter() -> None:
    dataframe = load_hero_dataframe()

    outputs = compare_periods(
        dataframe,
        time_column="order_date",
        metric_columns=["profit", "revenue", "cost"],
        time_grain="quarter",
    )

    comparison = outputs["period_comparison"]
    profit_row = comparison.loc[comparison["metric"] == "profit"].iloc[0]

    assert outputs["previous_period"] == "2024Q3"
    assert outputs["current_period"] == "2024Q4"
    assert profit_row["current_value"] == 3550.0
    assert profit_row["previous_value"] == 4380.0
    assert profit_row["delta_abs"] == -830.0


def test_compare_segments_and_rank_contributors_identify_west_as_largest_driver() -> None:
    dataframe = load_hero_dataframe()

    comparison = compare_segments(
        dataframe,
        time_column="order_date",
        metric_column="profit",
        segment_column="region",
        time_grain="quarter",
        current_period="2024Q4",
        previous_period="2024Q3",
    )
    ranked = rank_contributors(comparison, top_n=3)

    assert ranked.iloc[0]["region"] == "West"
    assert ranked.iloc[0]["delta_abs"] == -1230.0


def test_chart_prep_and_evidence_packaging_return_structured_payloads() -> None:
    dataframe = load_hero_dataframe()
    period_outputs = compare_periods(
        dataframe,
        time_column="order_date",
        metric_columns=["profit"],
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

    line_chart = prepare_line_chart_data(
        period_outputs["time_series"],
        title="Profit trend",
        x_field="__analysis_period_label",
        y_field="profit",
    )
    bar_chart = prepare_bar_chart_data(
        ranked,
        title="Largest negative contributors",
        x_field="region",
        y_field="delta_abs",
    )
    evidence_table = dataframe_to_evidence_table(
        ranked,
        title="Ranked contributors",
    )
    packaged = package_evidence([evidence_table], [line_chart, bar_chart])

    assert line_chart.chart_type == "line"
    assert bar_chart.chart_type == "bar"
    assert evidence_table.rows
    assert packaged["tables"][0]["title"] == "Ranked contributors"
    assert len(packaged["charts"]) == 2
