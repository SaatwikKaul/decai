from __future__ import annotations

from typing import Any, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import PrivateAttr


class FakeJSONAdapter:
    model_name = "fake-api-json-adapter"

    def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
        callbacks: list[Any] | None = None,
    ) -> str:
        return (
            "# Analytical Brief\n\n"
            "## Overview\n"
            "The current workspace supports a grounded analytical summary.\n\n"
            "## Key Evidence\n"
            "- The evidence tables capture the latest grouped query results.\n"
            "- The SQL trace shows how the current result was produced.\n\n"
            "## Caveats\n"
            "- Continue the chat to inspect another subset or request a transformation.\n\n"
            "## Recommended Next Step\n"
            "- Ask a follow-up question or refine the working dataset."
        )

    def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
        callbacks: list[Any] | None = None,
    ) -> dict[str, object]:
        if "candidate_value_columns" in system_prompt and "analysis_goals" in system_prompt:
            if "prices" in user_prompt.lower():
                return {
                    "analysis_objective": "Clarify what the user is asking for.",
                    "candidate_value_columns": [],
                    "candidate_grouping_columns": [],
                    "candidate_time_fields": [],
                    "requested_deliverable": "answer",
                    "needs_transformation": False,
                    "transformation_goals": [],
                    "analysis_goals": [],
                    "supported": False,
                    "unsupported_reason": "The uploaded CSV does not contain a matching `price` field for this request.",
                    "notes": [],
                }
            return {
                "analysis_objective": "Summarize the key numeric columns and compare the most relevant groupings in the uploaded dataset.",
                "candidate_value_columns": ["profit", "revenue", "cost"],
                "candidate_grouping_columns": ["region", "category"],
                "candidate_time_fields": ["order_date"],
                "requested_deliverable": "grounded summary",
                "needs_transformation": False,
                "transformation_goals": [],
                "analysis_goals": [
                    "Summarize the key numeric columns available in the dataset.",
                    "Compare grouped totals across the most relevant categorical columns.",
                ],
                "supported": True,
                "unsupported_reason": None,
                "notes": ["Use grouping and time fields when they help clarify the answer."],
            }
        return {
            "insight_summaries": [
                "The evidence highlights the most important numeric columns and their grouped totals.",
                "The grouped evidence tables identify which categories deserve the next follow-up question.",
            ],
            "candidate_conclusion": "The current evidence supports a grounded first-pass summary of the dataset and the most informative groupings.",
        }


class FakeToolCallingChatModel(BaseChatModel):
    model_name: str = "fake-api-chat-model"

    _bound_tool_names: list[str] = PrivateAttr(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "fake-tool-calling-chat-model"

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Any],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> "FakeToolCallingChatModel":
        clone = self.model_copy(deep=True)
        clone._bound_tool_names = [self._tool_name(tool) for tool in tools]
        return clone

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        response = self._build_response(messages)
        return ChatResult(generations=[ChatGeneration(message=response)])

    def _build_response(self, messages: list[BaseMessage]) -> AIMessage:
        tool_messages = [message for message in messages if isinstance(message, ToolMessage)]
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
        latest_human_text = self._extract_latest_user_message(latest_human_text)
        latest_human_lower = latest_human_text.lower()
        system_text = " ".join(
            message.content
            for message in messages
            if getattr(message, "type", None) == "system" and isinstance(message.content, str)
        )

        if "router for a local-first analytics copilot" in system_text:
            return self._tool_call(
                "transfer_to_data_prep",
                {"reason": "The dataset and question are ready for analysis preparation."},
            )

        if "data prep and transformation specialist" in system_text:
            if "rename" in latest_human_lower:
                if not any(message.name == "create_transformation_sql_request" for message in current_turn_tool_messages):
                    return self._tool_call(
                        "create_transformation_sql_request",
                        {
                            "goal": "Rename the `profit` column to `gross_profit` in the working dataset.",
                            "sql": 'SELECT "order_date", "region", "category", "customer_segment", "revenue", "cost", "profit" AS "gross_profit" FROM "hero_retail_working_v1"',
                            "materiality": "safe",
                        },
                    )
                if not any(message.name == "validate_transformation_sql_request" for message in current_turn_tool_messages):
                    return self._tool_call("validate_transformation_sql_request", {})
                if not any(message.name == "apply_validated_transformation_request" for message in current_turn_tool_messages):
                    return self._tool_call("apply_validated_transformation_request", {})
                return AIMessage(content="I renamed the requested column in the working dataset and kept ownership for follow-up prep questions.")

            if "derived" in latest_human_lower or "margin_ratio" in latest_human_lower:
                if not any(message.name == "create_transformation_sql_request" for message in current_turn_tool_messages):
                    return self._tool_call(
                        "create_transformation_sql_request",
                        {
                            "goal": "Add a derived `margin_ratio` column to the working dataset.",
                            "sql": 'SELECT *, CASE WHEN revenue = 0 THEN NULL ELSE profit / revenue END AS "margin_ratio" FROM "hero_retail_working_v1"',
                            "materiality": "safe",
                        },
                    )
                if not any(message.name == "validate_transformation_sql_request" for message in current_turn_tool_messages):
                    return self._tool_call("validate_transformation_sql_request", {})
                if not any(message.name == "apply_validated_transformation_request" for message in current_turn_tool_messages):
                    return self._tool_call("apply_validated_transformation_request", {})
                return AIMessage(content="I added the derived column to the working dataset and updated the workspace.")

            if "drop" in latest_human_lower and "null" in latest_human_lower:
                if not any(message.name == "create_transformation_sql_request" for message in current_turn_tool_messages):
                    return self._tool_call(
                        "create_transformation_sql_request",
                        {
                            "goal": "Drop rows with null profit from the working dataset.",
                            "sql": 'SELECT * FROM "hero_retail_working_v1" WHERE profit IS NOT NULL',
                            "materiality": "guarded",
                        },
                    )
                if not any(message.name == "validate_transformation_sql_request" for message in current_turn_tool_messages):
                    return self._tool_call("validate_transformation_sql_request", {})
                if not any(message.name == "apply_validated_transformation_request" for message in current_turn_tool_messages):
                    return self._tool_call("apply_validated_transformation_request", {})
                return AIMessage(content="I prepared a guarded row-filter transformation request and I am waiting for your approval.")

            if "cast" in latest_human_lower and "profit" in latest_human_lower:
                if not any(message.name == "create_transformation_sql_request" for message in current_turn_tool_messages):
                    return self._tool_call(
                        "create_transformation_sql_request",
                        {
                            "goal": "Cast the `profit` column to VARCHAR in the working dataset.",
                            "sql": 'SELECT "order_date", "region", "category", "customer_segment", "revenue", "cost", CAST("profit" AS VARCHAR) AS "profit" FROM "hero_retail_working_v1"',
                            "materiality": "guarded",
                        },
                    )
                if not any(message.name == "validate_transformation_sql_request" for message in current_turn_tool_messages):
                    return self._tool_call("validate_transformation_sql_request", {})
                if not any(message.name == "apply_validated_transformation_request" for message in current_turn_tool_messages):
                    return self._tool_call("apply_validated_transformation_request", {})
                return AIMessage(content="I prepared a guarded type-cast request and I am waiting for your approval.")

            if not any(message.name == "inspect_schema_summary" for message in current_turn_tool_messages):
                return self._tool_call("inspect_schema_summary", {})
            if not any(message.name == "inspect_dataset_profile" for message in current_turn_tool_messages):
                return self._tool_call("inspect_dataset_profile", {})
            if not any(message.name == "build_workspace_task_brief" for message in current_turn_tool_messages):
                return self._tool_call("build_workspace_task_brief", {})
            latest_interpretation = next(
                message for message in reversed(current_turn_tool_messages or tool_messages) if message.name == "build_workspace_task_brief"
            )
            if not latest_interpretation.content.startswith("Prepared a workspace task brief."):
                return AIMessage(content=f"Preparation failed: {latest_interpretation.content}")
            return self._tool_call(
                "transfer_to_analysis",
                {"reason": "The workspace task brief is ready for dataset analysis."},
            )

        if "tabular-data analysis specialist" in system_text:
            if any(keyword in latest_human_lower for keyword in ["rename", "filter", "drop rows", "drop row", "cast", "fill null", "derived column"]):
                return self._tool_call(
                    "transfer_to_data_prep",
                    {"reason": "The user is asking to modify the working dataset, so data prep should own the next turn."},
                )
            if "report" in latest_human_lower:
                if not any(message.name == "generate_report_brief" for message in current_turn_tool_messages):
                    return self._tool_call("generate_report_brief", {})
                return AIMessage(content="I generated a markdown report from the current workspace artifacts.")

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
                return self._tool_call(
                    "package_last_query_result",
                    {"title": "Profit by region"},
                )
            if not any(message.name == "synthesize_grounded_findings" for message in current_turn_tool_messages):
                return self._tool_call("synthesize_grounded_findings", {})
            return AIMessage(content="I updated the workspace with a grounded analytical summary and kept the evidence available for follow-up questions.")

        return AIMessage(content="No further action required.")

    @staticmethod
    def _tool_name(tool: dict[str, Any] | type | Any) -> str:
        if hasattr(tool, "name"):
            return str(tool.name)
        if isinstance(tool, dict):
            return str(tool.get("name") or tool.get("title") or "tool")
        return getattr(tool, "__name__", "tool")

    @staticmethod
    def _tool_call(name: str, args: dict[str, Any]) -> AIMessage:
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "id": f"call_{name}",
                    "name": name,
                    "args": args,
                    "type": "tool_call",
                }
            ],
        )

    @staticmethod
    def _extract_latest_user_message(raw_text: str) -> str:
        marker = "Latest user message:\n"
        conversation_marker = "\n\nRecent conversation:"
        if marker in raw_text and conversation_marker in raw_text:
            start_index = raw_text.index(marker) + len(marker)
            end_index = raw_text.index(conversation_marker, start_index)
            return raw_text[start_index:end_index].strip()
        return raw_text.strip()
