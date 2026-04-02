from __future__ import annotations

from dataclasses import dataclass

import pytest

from src.app.controller import AppController
from src.tools.data_loader import DataLoadingError, EmptyDatasetError, MalformedCSVError, load_csv_bytes
from src.tools.profiling import profile_dataframe
from tests.fakes import FakeJSONAdapter, FakeToolCallingChatModel


@dataclass
class FakeUploadedFile:
    name: str
    content: bytes

    def getvalue(self) -> bytes:
        return self.content


def test_load_csv_bytes_reads_valid_csv() -> None:
    dataframe = load_csv_bytes(
        b"date,region,revenue,profit\n2025-01-01,APAC,100,20\n2025-01-02,EMEA,90,18\n",
        file_name="retail.csv",
    )

    assert list(dataframe.columns) == ["date", "region", "revenue", "profit"]
    assert len(dataframe) == 2


def test_load_csv_bytes_rejects_empty_csv() -> None:
    with pytest.raises(EmptyDatasetError):
        load_csv_bytes(b"", file_name="empty.csv")


def test_load_csv_bytes_rejects_malformed_csv() -> None:
    with pytest.raises(MalformedCSVError):
        load_csv_bytes(b"region,revenue\nAPAC,\"100\nEMEA,90\n", file_name="broken.csv")


def test_load_csv_bytes_rejects_unreadable_csv() -> None:
    with pytest.raises(DataLoadingError):
        load_csv_bytes(b"\xff\xfe\x00\x00", file_name="bad.csv")


def test_profile_dataframe_returns_expected_schema_and_profile() -> None:
    dataframe = load_csv_bytes(
        (
            b"date,region,profit,notes\n"
            b"2025-01-01,APAC,20,stable\n"
            b"2025-01-02,EMEA,18,\n"
            b"2025-01-03,APAC,17,watch\n"
        ),
        file_name="profile.csv",
    )

    schema_summary, dataset_profile = profile_dataframe(dataframe)

    assert schema_summary.row_count == 3
    assert schema_summary.column_count == 4
    assert dataset_profile.likely_time_columns == ["date"]
    assert dataset_profile.numeric_columns == ["profit"]
    assert "region" in dataset_profile.categorical_columns
    assert dataset_profile.columns_with_missing_values == ["notes"]


def test_controller_preserves_uploaded_file_and_question_across_reload() -> None:
    session_state: dict[str, object] = {}
    controller = AppController(
        session_state,
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )

    controller.sync_inputs(
        FakeUploadedFile(
            name="demo.csv",
            content=b"region,revenue\nAPAC,100\nEMEA,95\n",
        ),
        "Summarize the dataset.",
    )
    controller.ensure_dataset_profile()

    reloaded_controller = AppController(
        session_state,
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    reloaded_state = reloaded_controller.get_state()

    assert reloaded_state.input.uploaded_file_name == "demo.csv"
    assert reloaded_state.input.user_question == "Summarize the dataset."
    assert reloaded_state.data_context.dataset_loaded is True
    assert reloaded_state.data_context.load_error is None
    assert reloaded_state.data_context.duckdb_ready is True
    assert reloaded_state.data_context.source_table_name is not None
    assert reloaded_state.data_context.working_table_name is not None
