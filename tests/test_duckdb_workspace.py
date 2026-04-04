from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage

from src.app.controller import AppController
from src.swarm.tools import _store_query_result
from src.tools.duckdb_workspace import DuckDBSQLValidationError
from src.tools.evidence import package_evidence
from src.tools.evidence import records_to_evidence_table
from tests.fakes import FakeJSONAdapter, FakeToolCallingChatModel


HERO_DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "hero_retail.csv"


@dataclass
class FakeUploadedFile:
    name: str
    content: bytes

    def getvalue(self) -> bytes:
        return self.content


class InvalidThenCorrectedChatModel(FakeToolCallingChatModel):
    def _build_response(self, messages: list[BaseMessage]) -> AIMessage:
        tool_messages = [message for message in messages if isinstance(message, ToolMessage)]
        latest_human_index = max(
            (index for index, message in enumerate(messages) if getattr(message, "type", None) == "human"),
            default=-1,
        )
        current_turn_tool_messages = [
            message for message in messages[latest_human_index + 1 :] if isinstance(message, ToolMessage)
        ]
        system_text = " ".join(
            message.content
            for message in messages
            if getattr(message, "type", None) == "system" and isinstance(message.content, str)
        )

        if "tabular-data analysis specialist" in system_text:
            if not any(message.name == "list_workspace_tables" for message in current_turn_tool_messages):
                return self._tool_call("list_workspace_tables", {})
            if not any(message.name == "inspect_active_table_schema" for message in current_turn_tool_messages):
                return self._tool_call("inspect_active_table_schema", {})
            request_messages = [
                message for message in current_turn_tool_messages if message.name == "create_analysis_sql_request"
            ]
            if not request_messages:
                return self._tool_call(
                    "create_analysis_sql_request",
                    {"goal": "Try an invalid query first.", "sql": "DROP TABLE hero_retail_working_v1"},
                )
            validation_messages = [
                message for message in current_turn_tool_messages if message.name == "validate_analysis_sql_request"
            ]
            if not validation_messages:
                return self._tool_call("validate_analysis_sql_request", {})
            if len(request_messages) == 1 and validation_messages[-1].content.startswith("Analysis SQL validation failed:"):
                return self._tool_call(
                    "create_analysis_sql_request",
                    {
                        "goal": "Summarize total profit by region for the current working dataset.",
                        "sql": 'SELECT region, SUM(profit) AS total_profit FROM "hero_retail_working_v1" GROUP BY region ORDER BY total_profit DESC',
                    },
                )
            if len(request_messages) > 1 and len(validation_messages) == 1:
                return self._tool_call("validate_analysis_sql_request", {})
            if not any(message.name == "run_validated_analysis_sql" for message in current_turn_tool_messages):
                return self._tool_call(
                    "run_validated_analysis_sql",
                    {},
                )
            if not any(message.name == "package_last_query_result" for message in current_turn_tool_messages):
                return self._tool_call(
                    "package_last_query_result",
                    {"title": "Profit by region"},
                )
            if not any(message.name == "synthesize_grounded_findings" for message in current_turn_tool_messages):
                return self._tool_call("synthesize_grounded_findings", {})
            return AIMessage(content="I corrected the invalid SQL, reran the analysis, and updated the workspace evidence.")

        return super()._build_response(messages)


class MultiQueryChatModel(FakeToolCallingChatModel):
    def _build_response(self, messages: list[BaseMessage]) -> AIMessage:
        latest_human_index = max(
            (index for index, message in enumerate(messages) if getattr(message, "type", None) == "human"),
            default=-1,
        )
        current_turn_tool_messages = [
            message for message in messages[latest_human_index + 1 :] if isinstance(message, ToolMessage)
        ]
        system_text = " ".join(
            message.content
            for message in messages
            if getattr(message, "type", None) == "system" and isinstance(message.content, str)
        )

        if "tabular-data analysis specialist" in system_text:
            if not any(message.name == "list_workspace_tables" for message in current_turn_tool_messages):
                return self._tool_call("list_workspace_tables", {})
            if not any(message.name == "inspect_active_table_schema" for message in current_turn_tool_messages):
                return self._tool_call("inspect_active_table_schema", {})

            request_messages = [
                message for message in current_turn_tool_messages if message.name == "create_analysis_sql_request"
            ]
            package_messages = [
                message for message in current_turn_tool_messages if message.name == "package_last_query_result"
            ]

            if len(request_messages) == 0:
                return self._tool_call(
                    "create_analysis_sql_request",
                    {
                        "goal": "Summarize total profit by region for the current working dataset.",
                        "sql": 'SELECT region, SUM(profit) AS total_profit FROM "hero_retail_working_v1" GROUP BY region ORDER BY total_profit DESC',
                    },
                )
            if len(request_messages) == 1 and not any(message.name == "validate_analysis_sql_request" for message in current_turn_tool_messages):
                return self._tool_call("validate_analysis_sql_request", {})
            if len(request_messages) == 1 and not any(message.name == "run_validated_analysis_sql" for message in current_turn_tool_messages):
                return self._tool_call("run_validated_analysis_sql", {})
            if len(package_messages) == 0:
                return self._tool_call(
                    "package_last_query_result",
                    {"title": "Profit by region"},
                )

            if len(request_messages) == 1:
                return self._tool_call(
                    "create_analysis_sql_request",
                    {
                        "goal": "Summarize total profit by category for the current working dataset.",
                        "sql": 'SELECT category, SUM(profit) AS total_profit FROM "hero_retail_working_v1" GROUP BY category ORDER BY total_profit DESC',
                    },
                )
            validation_count = len(
                [message for message in current_turn_tool_messages if message.name == "validate_analysis_sql_request"]
            )
            if validation_count == 1:
                return self._tool_call("validate_analysis_sql_request", {})
            run_count = len(
                [message for message in current_turn_tool_messages if message.name == "run_validated_analysis_sql"]
            )
            if run_count == 1:
                return self._tool_call("run_validated_analysis_sql", {})
            if len(package_messages) == 1:
                return self._tool_call(
                    "package_last_query_result",
                    {"title": "Profit by category"},
                )
            if not any(message.name == "synthesize_grounded_findings" for message in current_turn_tool_messages):
                return self._tool_call("synthesize_grounded_findings", {})
            return AIMessage(content="I compared the dataset across multiple grouped SQL results and updated the grounded evidence.")

        return super()._build_response(messages)


class SynthesisFailureAdapter(FakeJSONAdapter):
    def __init__(self) -> None:
        self.last_synthesis_prompt = ""

    def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
        callbacks: list[Any] | None = None,
    ) -> dict[str, object]:
        if "grounded analytics copilot" in system_prompt:
            self.last_synthesis_prompt = user_prompt
            raise ValueError("Force fallback synthesis for testing.")
        return super().generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=max_tokens,
            callbacks=callbacks,
        )


def test_duckdb_workspace_initializes_source_and_working_tables() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes))
    state = controller.ensure_dataset_profile()
    workspace = controller.get_duckdb_workspace()

    assert state.data_context.duckdb_ready is True
    assert workspace is not None
    assert state.data_context.source_table_name == "hero_retail_source"
    assert state.data_context.working_table_name == "hero_retail_working_v1"
    assert workspace.list_tables() == ["hero_retail_source", "hero_retail_working_v1"]


def test_duckdb_workspace_preserves_source_and_working_table_rows() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes))
    state = controller.ensure_dataset_profile()
    workspace = controller.get_duckdb_workspace()
    assert workspace is not None

    source_count = workspace.execute_read_only_sql(
        f'SELECT COUNT(*) AS row_count FROM "{state.data_context.source_table_name}"'
    )["row_count"].iloc[0]
    working_count = workspace.execute_read_only_sql(
        f'SELECT COUNT(*) AS row_count FROM "{state.data_context.working_table_name}"'
    )["row_count"].iloc[0]

    assert source_count == working_count
    assert source_count == state.data_context.schema_summary.row_count


def test_duckdb_workspace_blocks_destructive_sql() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes))
    controller.ensure_dataset_profile()
    workspace = controller.get_duckdb_workspace()
    assert workspace is not None

    try:
        workspace.validate_read_only_sql(
            "DROP TABLE hero_retail_working_v1",
            allowed_table_names=workspace.list_tables(),
        )
    except DuckDBSQLValidationError as exc:
        assert "read-only" in str(exc).lower() or "blocked" in str(exc).lower()
    else:  # pragma: no cover - defensive
        raise AssertionError("Destructive SQL should have been blocked.")


def test_runtime_can_recover_from_invalid_sql_validation_and_finish() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=InvalidThenCorrectedChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes))
    controller.ensure_dataset_profile()
    updated_state = controller.submit_user_message(
        "Summarize the important numeric columns, compare the main groupings, and show what looks most notable in this dataset."
    )

    assert updated_state.status == "running"
    assert any(record.status == "failed" for record in updated_state.execution.sql_query_history)
    assert any(record.status == "succeeded" for record in updated_state.execution.sql_query_history)
    assert updated_state.execution.evidence_tables


def test_successful_sql_execution_stores_non_empty_preview_rows() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes))
    controller.ensure_dataset_profile()

    updated_state = controller.submit_user_message("Summarize the dataset by region.")

    assert updated_state.execution.query_results
    region_result = next(
        result
        for result in updated_state.execution.query_results
        if result.goal == "Summarize total profit by region for the current working dataset."
    )
    assert region_result.columns == ["region", "total_profit"]
    assert region_result.preview_rows
    assert region_result.preview_row_count > 0
    assert region_result.total_row_count >= region_result.preview_row_count


def test_packaged_evidence_contains_real_columns_and_rows() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes))
    controller.ensure_dataset_profile()

    updated_state = controller.submit_user_message("Summarize the dataset by region.")

    assert updated_state.execution.evidence_tables
    evidence_table = next(
        table
        for table in updated_state.execution.evidence_tables
        if table.title == "Profit by region"
    )
    assert evidence_table.columns == ["region", "total_profit"]
    assert evidence_table.rows
    assert evidence_table.rows[0]["region"] == "West"
    assert evidence_table.rows[0]["total_profit"] == 3130


def test_multiple_sql_results_are_preserved_separately_in_workspace() -> None:
    controller = AppController(
        {},
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    state = controller.get_state()

    region_result = _store_query_result(
        state.execution,
        goal="Summarize total profit by region.",
        sql='SELECT region, SUM(profit) AS total_profit FROM "hero_retail_working_v1" GROUP BY region',
        target_table="hero_retail_working_v1",
        query_frame=pd.DataFrame(
            [
                {"region": "West", "total_profit": 3130},
                {"region": "East", "total_profit": 2650},
            ]
        ),
        total_rows=4,
    )
    category_result = _store_query_result(
        state.execution,
        goal="Summarize total profit by category.",
        sql='SELECT category, SUM(profit) AS total_profit FROM "hero_retail_working_v1" GROUP BY category',
        target_table="hero_retail_working_v1",
        query_frame=pd.DataFrame(
            [
                {"category": "Furniture", "total_profit": 2580},
                {"category": "Technology", "total_profit": 2350},
            ]
        ),
        total_rows=3,
    )

    state.execution.evidence_tables.append(
        records_to_evidence_table(
            title="Profit by region",
            description="Preview of region totals.",
            columns=region_result.columns,
            rows=region_result.preview_rows,
            source_result_id=region_result.result_id,
            source_sql_goal=region_result.goal,
        )
    )
    state.execution.evidence_tables.append(
        records_to_evidence_table(
            title="Profit by category",
            description="Preview of category totals.",
            columns=category_result.columns,
            rows=category_result.preview_rows,
            source_result_id=category_result.result_id,
            source_sql_goal=category_result.goal,
        )
    )

    assert len(state.execution.query_results) == 2
    assert state.execution.last_query_result_id == category_result.result_id
    assert state.execution.query_results[0].goal != state.execution.query_results[1].goal
    assert state.execution.evidence_tables[0].source_result_id == region_result.result_id
    assert state.execution.evidence_tables[1].source_result_id == category_result.result_id
    assert all(table.rows for table in state.execution.evidence_tables)


def test_synthesis_fallback_uses_real_evidence_rows() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    adapter = SynthesisFailureAdapter()
    controller = AppController(
        {},
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=adapter,
    )
    controller.sync_uploaded_file(FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes))
    controller.ensure_dataset_profile()

    updated_state = controller.submit_user_message("Summarize the dataset by region.")
    packaged_evidence = package_evidence(
        updated_state.execution.evidence_tables,
        updated_state.execution.chart_outputs,
    )

    assert "West" in adapter.last_synthesis_prompt
    assert "3130" in adapter.last_synthesis_prompt
    assert packaged_evidence["tables"][0]["rows"]
    assert "West" in " ".join(updated_state.execution.insight_summaries)
    assert updated_state.execution.candidate_conclusion is not None
    assert updated_state.execution.deterministic_findings
    assert any(
        row.get("total_profit") == 3130.0
        for table in updated_state.execution.evidence_tables
        for row in table.rows
    )


def test_confirmed_transformation_preserves_immutable_source_table() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes))
    state = controller.ensure_dataset_profile()
    workspace = controller.get_duckdb_workspace()
    assert workspace is not None

    source_table_name = state.data_context.source_table_name
    source_row_count = workspace.count_rows(source_table_name)
    source_columns_before = workspace.get_table_columns(source_table_name)

    controller.submit_user_message("Summarize the dataset by region.")
    controller.submit_user_message("Drop rows with null profit from the working dataset.")
    updated_state = controller.submit_user_message("yes")

    source_columns_after = workspace.get_table_columns(source_table_name)
    assert workspace.count_rows(source_table_name) == source_row_count
    assert source_columns_after == source_columns_before
    assert updated_state.data_context.working_table_name != source_table_name
    assert updated_state.data_context.working_table_version == 2
