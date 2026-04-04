from __future__ import annotations

from typing import Any

from langchain.agents import create_agent

from src.prompts.agents import (
    ANALYSIS_AGENT_PROMPT,
    CRITIC_AGENT_PROMPT,
    DATA_PREP_AGENT_PROMPT,
    REPORT_STAGE_PROMPT,
    ROUTER_AGENT_PROMPT,
)
from src.swarm.handoffs import create_logged_handoff_tool
from src.swarm.tools import (
    create_analysis_sql_request_tool,
    create_apply_validated_transformation_request_tool,
    create_build_task_brief_tool,
    create_generate_report_tool,
    create_inspect_active_table_schema_tool,
    create_inspect_profile_tool,
    create_inspect_schema_tool,
    create_list_tables_tool,
    create_package_query_result_tool,
    create_preview_active_table_rows_tool,
    create_run_validated_analysis_sql_tool,
    create_synthesize_findings_tool,
    create_transformation_sql_request_tool,
    create_validate_analysis_sql_request_tool,
    create_validate_transformation_sql_request_tool,
)
from src.swarm.state import RuntimeSwarmState


def build_router_agent(*, chat_model: Any) -> Any:
    return create_agent(
        model=chat_model,
        tools=[
            create_logged_handoff_tool(
                agent_name="data_prep",
                description="Transfer to the data prep specialist after the user question and dataset profile are ready.",
            )
        ],
        system_prompt=(
            f"{ROUTER_AGENT_PROMPT}\n"
            "For this MVP milestone, when the dataset is present and the user has asked a question, "
            "you should hand off to `data_prep`. If the inputs are missing, explain the failure clearly."
        ),
        state_schema=RuntimeSwarmState,
        name="router",
    )


def build_data_prep_agent(
    *,
    chat_model: Any,
    llm_adapter: Any,
    duckdb_workspace: Any | None,
    callbacks: list[Any] | None = None,
) -> Any:
    return create_agent(
        model=chat_model,
        tools=[
            create_inspect_schema_tool(),
            create_inspect_profile_tool(),
            create_preview_active_table_rows_tool(duckdb_workspace=duckdb_workspace),
            create_build_task_brief_tool(llm_adapter=llm_adapter, callbacks=callbacks),
            create_transformation_sql_request_tool(),
            create_validate_transformation_sql_request_tool(duckdb_workspace=duckdb_workspace),
            create_apply_validated_transformation_request_tool(duckdb_workspace=duckdb_workspace),
            create_logged_handoff_tool(
                agent_name="analysis",
                description="Transfer to the analysis specialist once the workspace task brief is ready.",
            ),
            create_logged_handoff_tool(
                agent_name="router",
                description="Hand control back to the router if the next owner is unclear or re-coordination is needed.",
            ),
        ],
        system_prompt=(
            f"{DATA_PREP_AGENT_PROMPT}\n"
            "Use the smallest prep tools needed for the current turn. "
            "Inspect schema and dataset profile when useful, then build a workspace task brief from the current dataset question. "
            "If the user only wants to view rows or preview the current table, use `preview_active_table_rows` and keep the working dataset unchanged. "
            "Do not route display-only requests into transformation SQL. "
            "If the user is asking for a total, sum, count, average, comparison, ranking, or time-based summary, treat that as read-only analysis and hand off to `analysis` instead of creating a transformation request. "
            "For working-dataset changes, create a structured transformation SQL request, validate it, then apply it. "
            "Safe transformations may apply immediately. Guarded transformations must wait for user confirmation. "
            "If preparation succeeds and the next owner is clearly analytical, hand off to `analysis`. "
            "If preparation fails or the question is unsupported, explain the issue clearly."
        ),
        state_schema=RuntimeSwarmState,
        name="data_prep",
    )


def build_analysis_agent(
    *,
    chat_model: Any,
    llm_adapter: Any,
    duckdb_workspace: Any | None,
    callbacks: list[Any] | None = None,
) -> Any:
    return create_agent(
        model=chat_model,
        tools=[
            create_list_tables_tool(duckdb_workspace=duckdb_workspace),
            create_inspect_active_table_schema_tool(duckdb_workspace=duckdb_workspace),
            create_preview_active_table_rows_tool(duckdb_workspace=duckdb_workspace),
            create_analysis_sql_request_tool(),
            create_validate_analysis_sql_request_tool(duckdb_workspace=duckdb_workspace),
            create_run_validated_analysis_sql_tool(duckdb_workspace=duckdb_workspace),
            create_package_query_result_tool(),
            create_synthesize_findings_tool(llm_adapter=llm_adapter, callbacks=callbacks),
            create_generate_report_tool(llm_adapter=llm_adapter, callbacks=callbacks),
            create_logged_handoff_tool(
                agent_name="data_prep",
                description="Transfer to the data prep specialist when the user is asking to modify the working dataset.",
            ),
            create_logged_handoff_tool(
                agent_name="router",
                description="Hand control back to the router if the next owner is unclear or re-coordination is needed.",
            ),
        ],
        system_prompt=(
            f"{ANALYSIS_AGENT_PROMPT}\n"
            "Inspect the active table and schema before running SQL when the table layout is unclear. "
            "For analysis, create a structured read-only SQL request, validate it, then execute it. "
            "Aggregate questions like totals, sums, averages, counts, and comparisons belong on this analysis path. "
            "Package query results into evidence before synthesis when evidence should persist in the workspace. "
            "Generate a report only when the user explicitly asks for one. "
            "If the user is asking to materially change the working dataset, hand off to `data_prep` instead of applying the change yourself."
        ),
        state_schema=RuntimeSwarmState,
        name="analysis",
    )


def build_critic_agent(*, chat_model: Any) -> Any:
    return create_agent(
        model=chat_model,
        tools=[],
        system_prompt=CRITIC_AGENT_PROMPT,
        state_schema=RuntimeSwarmState,
        name="critic",
    )


def build_report_agent(*, chat_model: Any) -> Any:
    return create_agent(
        model=chat_model,
        tools=[],
        system_prompt=REPORT_STAGE_PROMPT,
        state_schema=RuntimeSwarmState,
        name="report",
    )
