from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage

from src.app.controller import AppController
from src.workflow.state import WorkflowState
from tests.fakes import FakeJSONAdapter, FakeToolCallingChatModel


HERO_DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "hero_retail.csv"


@dataclass
class FakeUploadedFile:
    name: str
    content: bytes

    def getvalue(self) -> bytes:
        return self.content


class NoSynthesisChatModel(FakeToolCallingChatModel):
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
            if not any(message.name == "create_analysis_sql_request" for message in current_turn_tool_messages):
                return self._tool_call(
                    "create_analysis_sql_request",
                    {
                        "goal": "Summarize total profit by region for the current working dataset.",
                        "sql": 'SELECT region, SUM(profit) AS total_profit FROM "hero_retail_working_v1" GROUP BY region ORDER BY total_profit DESC',
                    },
                )
            if not any(message.name == "validate_analysis_sql_request" for message in current_turn_tool_messages):
                return self._tool_call("validate_analysis_sql_request", {})
            if not any(message.name == "run_validated_analysis_sql" for message in current_turn_tool_messages):
                return self._tool_call("run_validated_analysis_sql", {})
            if not any(message.name == "package_last_query_result" for message in current_turn_tool_messages):
                return self._tool_call("package_last_query_result", {"title": "Profit by region"})
            return AIMessage(content="I packaged the evidence and can continue if you want more analysis.")

        return super()._build_response(messages)


class TimeAliasChatModel(FakeToolCallingChatModel):
    def _build_response(self, messages: list[BaseMessage]) -> AIMessage:
        latest_human_index = max(
            (index for index, message in enumerate(messages) if getattr(message, "type", None) == "human"),
            default=-1,
        )
        current_turn_tool_messages = [
            message for message in messages[latest_human_index + 1 :] if isinstance(message, ToolMessage)
        ]
        latest_human_text = ""
        if latest_human_index != -1:
            latest_content = messages[latest_human_index].content
            latest_human_text = latest_content if isinstance(latest_content, str) else str(latest_content)
        latest_human_lower = self._extract_latest_user_message(latest_human_text).lower()
        system_text = " ".join(
            message.content
            for message in messages
            if getattr(message, "type", None) == "system" and isinstance(message.content, str)
        )

        if "tabular-data analysis specialist" in system_text and "over time" in latest_human_lower:
            if not any(message.name == "list_workspace_tables" for message in current_turn_tool_messages):
                return self._tool_call("list_workspace_tables", {})
            if not any(message.name == "inspect_active_table_schema" for message in current_turn_tool_messages):
                return self._tool_call("inspect_active_table_schema", {})
            if not any(message.name == "create_analysis_sql_request" for message in current_turn_tool_messages):
                return self._tool_call(
                    "create_analysis_sql_request",
                    {
                        "goal": "Summarize total profit over time by region for the current working dataset.",
                        "sql": 'SELECT region, time, AVG(profit) AS avg_profit FROM "hero_retail_working_v1" GROUP BY region, time ORDER BY time, region',
                    },
                )
            if not any(message.name == "validate_analysis_sql_request" for message in current_turn_tool_messages):
                return self._tool_call("validate_analysis_sql_request", {})
            if not any(message.name == "run_validated_analysis_sql" for message in current_turn_tool_messages):
                return self._tool_call("run_validated_analysis_sql", {})
            if not any(message.name == "package_last_query_result" for message in current_turn_tool_messages):
                return self._tool_call("package_last_query_result", {"title": "Profit over time by region"})
            return AIMessage(content="I analyzed profit over time by region.")

        return super()._build_response(messages)


class DisplayPreviewChatModel(FakeToolCallingChatModel):
    def _build_response(self, messages: list[BaseMessage]) -> AIMessage:
        latest_human_index = max(
            (index for index, message in enumerate(messages) if getattr(message, "type", None) == "human"),
            default=-1,
        )
        current_turn_tool_messages = [
            message for message in messages[latest_human_index + 1 :] if isinstance(message, ToolMessage)
        ]
        latest_human_text = ""
        if latest_human_index != -1:
            latest_content = messages[latest_human_index].content
            latest_human_text = latest_content if isinstance(latest_content, str) else str(latest_content)
        latest_human_lower = self._extract_latest_user_message(latest_human_text).lower()
        system_text = " ".join(
            message.content
            for message in messages
            if getattr(message, "type", None) == "system" and isinstance(message.content, str)
        )

        if "tabular-data analysis specialist" in system_text and "show me the new table" in latest_human_lower:
            if not any(message.name == "preview_active_table_rows" for message in current_turn_tool_messages):
                return self._tool_call("preview_active_table_rows", {"rows": 8})
            return AIMessage(content="I previewed the updated working table.")

        return super()._build_response(messages)


class DataPrepPreviewChatModel(FakeToolCallingChatModel):
    def _build_response(self, messages: list[BaseMessage]) -> AIMessage:
        latest_human_index = max(
            (index for index, message in enumerate(messages) if getattr(message, "type", None) == "human"),
            default=-1,
        )
        current_turn_tool_messages = [
            message for message in messages[latest_human_index + 1 :] if isinstance(message, ToolMessage)
        ]
        latest_human_text = ""
        if latest_human_index != -1:
            latest_content = messages[latest_human_index].content
            latest_human_text = latest_content if isinstance(latest_content, str) else str(latest_content)
        latest_human_lower = self._extract_latest_user_message(latest_human_text).lower()
        system_text = " ".join(
            message.content
            for message in messages
            if getattr(message, "type", None) == "system" and isinstance(message.content, str)
        )

        if "data prep and transformation specialist" in system_text and "few lines" in latest_human_lower:
            if not any(message.name == "preview_active_table_rows" for message in current_turn_tool_messages):
                return self._tool_call("preview_active_table_rows", {"rows": 5})
            return AIMessage(content="I previewed a few rows from the current working table.")

        return super()._build_response(messages)


def _build_controller(session_state: dict[str, object] | None = None) -> AppController:
    return AppController(
        {} if session_state is None else session_state,
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )


def test_workflow_state_defaults_are_minimal() -> None:
    state = WorkflowState()

    assert state.status == "idle"
    assert state.runtime.active_agent is None
    assert state.runtime.handoff_history == []
    assert state.planning.task_brief is None
    assert state.execution.evidence_tables == []
    assert state.execution.deterministic_findings == []
    assert state.execution.critique_notes == []
    assert state.conversation.messages == []
    assert state.pending_confirmation is None


def test_first_chat_turn_routes_and_preserves_analysis_owner() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = _build_controller()
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()

    updated_state = controller.submit_user_message(
        "Summarize the important numeric columns, compare the main groupings, and show what looks most notable in this dataset."
    )

    assert updated_state.status == "running"
    assert updated_state.runtime.active_agent == "analysis"
    assert updated_state.runtime.last_completed_agent == "analysis"
    assert [record.from_agent for record in updated_state.runtime.handoff_history] == ["router", "data_prep"]
    assert [record.to_agent for record in updated_state.runtime.handoff_history] == ["data_prep", "analysis"]
    assert updated_state.execution.evidence_tables
    assert updated_state.execution.candidate_conclusion
    assert updated_state.execution.sql_query_history[-1].status == "succeeded"
    assert len(updated_state.conversation.messages) == 2
    assert updated_state.conversation.messages[0].role == "user"
    assert updated_state.conversation.messages[1].role == "assistant"
    assert updated_state.conversation.messages[1].agent == "analysis"


def test_controller_persists_workspace_and_chat_across_reload() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    session_state: dict[str, object] = {}
    controller = _build_controller(session_state)

    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()
    controller.submit_user_message("Summarize the dataset.")

    reloaded_controller = _build_controller(session_state)
    reloaded_state = reloaded_controller.get_state()

    assert reloaded_state.input.uploaded_file_name == "hero_retail.csv"
    assert reloaded_state.data_context.dataset_loaded is True
    assert reloaded_state.execution.evidence_tables
    assert reloaded_state.status == "running"
    assert reloaded_state.runtime.active_agent == "analysis"
    assert reloaded_state.conversation.messages


def test_runtime_fails_clearly_for_unsupported_question() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = _build_controller()
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()

    updated_state = controller.submit_user_message("What are the prices?")

    assert updated_state.status == "error"
    assert updated_state.runtime.last_completed_agent == "data_prep"
    assert updated_state.errors
    assert "price" in updated_state.errors[0].lower() or "support" in updated_state.errors[0].lower()


def test_active_owner_persists_across_follow_up_turns() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = _build_controller()
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()

    first_turn_state = controller.submit_user_message("Summarize the dataset by region.")
    second_turn_state = controller.submit_user_message("Now group that by category.")

    assert first_turn_state.runtime.active_agent == "analysis"
    assert second_turn_state.runtime.active_agent == "analysis"
    assert len(second_turn_state.conversation.messages) == 4
    assert second_turn_state.execution.sql_query_history


def test_analysis_can_hand_off_to_data_prep_for_safe_transformation() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = _build_controller()
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()
    controller.submit_user_message("Summarize the dataset by region.")

    renamed_state = controller.submit_user_message("Rename profit to gross_profit.")

    assert renamed_state.pending_confirmation is None
    assert renamed_state.runtime.active_agent == "data_prep"
    assert renamed_state.data_context.working_table_version == 2
    assert any(column.name == "gross_profit" for column in renamed_state.data_context.schema_summary.columns)
    assert all(column.name != "profit" for column in renamed_state.data_context.schema_summary.columns)
    assert renamed_state.execution.transformation_history
    assert renamed_state.execution.transformation_history[-1].action == "sql_transformation"
    assert renamed_state.runtime.handoff_history[-1].from_agent == "analysis"
    assert renamed_state.runtime.handoff_history[-1].to_agent == "data_prep"


def test_pending_confirmation_applies_transformation_on_yes() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = _build_controller()
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()
    controller.submit_user_message("Summarize the dataset by region.")

    pending_state = controller.submit_user_message("Drop rows with null profit from the working dataset.")

    assert pending_state.pending_confirmation is not None
    assert pending_state.pending_confirmation.requested_by == "data_prep"
    assert pending_state.pending_confirmation.payload["transformation_action"] == "sql_transformation"
    assert pending_state.runtime.active_agent == "data_prep"
    assert pending_state.runtime.handoff_history[-1].from_agent == "analysis"
    assert pending_state.runtime.handoff_history[-1].to_agent == "data_prep"
    assert pending_state.data_context.working_table_version == 1

    approved_state = controller.submit_user_message("yes")

    assert approved_state.pending_confirmation is None
    assert approved_state.data_context.working_table_version == 2
    assert approved_state.runtime.active_agent == "data_prep"
    assert approved_state.execution.transformation_history
    assert approved_state.execution.transformation_history[-1].version == 2
    assert approved_state.execution.transformation_history[-1].action == "sql_transformation"


def test_report_generation_is_on_demand() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = _build_controller()
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()
    controller.submit_user_message("Summarize the dataset.")

    report_state = controller.submit_user_message("Generate a report.")

    assert report_state.execution.report_markdown is not None
    assert "# Analytical Brief" in report_state.execution.report_markdown
    assert report_state.runtime.active_agent == "analysis"


def test_post_package_synthesis_is_forced_for_analysis_turns() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=NoSynthesisChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()

    updated_state = controller.submit_user_message("Summarize the dataset by region.")

    assert updated_state.execution.candidate_conclusion is not None
    assert updated_state.execution.insight_summaries
    assert updated_state.execution.deterministic_findings
    assert updated_state.conversation.messages[-1].content != "I packaged the evidence and can continue if you want more analysis."


def test_display_turn_renders_preview_rows_inline() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=DisplayPreviewChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()
    controller.submit_user_message("Create a new col for cost_ratio using cost divided by revenue and order by region.")

    display_state = controller.submit_user_message("Show me the new table")

    response = display_state.conversation.messages[-1].content
    assert "| order_date | region |" in response
    assert "West" in response or "Central" in response


def test_data_prep_preview_request_does_not_trigger_transformation_flow() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=DataPrepPreviewChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()

    updated_state = controller.submit_user_message("Can you show me a few lines from the table?")

    response = updated_state.conversation.messages[-1].content
    assert updated_state.runtime.active_agent == "data_prep"
    assert updated_state.pending_confirmation is None
    assert updated_state.data_context.working_table_version == 1
    assert "create_transformation_sql_request" not in updated_state.execution.executed_tools
    assert "| order_date | region |" in response


def test_analysis_validation_rewrites_time_to_likely_time_column() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=TimeAliasChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()

    updated_state = controller.submit_user_message("Summarize profit over time by region.")

    assert updated_state.execution.last_validated_sql_request is not None
    assert '"order_date"' in updated_state.execution.last_validated_sql_request.sql
    assert all(record.status != "failed" for record in updated_state.execution.sql_query_history)


def test_composite_analysis_adds_bounded_decomposition_findings() -> None:
    dataset_bytes = HERO_DATASET_PATH.read_bytes()
    controller = AppController(
        {},
        chat_model=TimeAliasChatModel(),
        llm_adapter=FakeJSONAdapter(),
    )
    controller.sync_uploaded_file(
        FakeUploadedFile(name="hero_retail.csv", content=dataset_bytes),
    )
    controller.ensure_dataset_profile()

    updated_state = controller.submit_user_message("Summarize profit over time by region.")

    response = updated_state.conversation.messages[-1].content
    goals = {result.goal for result in updated_state.execution.query_results}

    assert "Overall, profit averages" in response
    assert "Over time, avg profit moves" in response
    assert "By group," in response
    assert updated_state.execution.deterministic_findings
    assert all(finding.source_result_ids for finding in updated_state.execution.deterministic_findings)
    assert updated_state.execution.critique_notes == []
    assert "Overall summary of profit" in goals
    assert "profit over order_date" in goals
    assert "profit by region" in goals
