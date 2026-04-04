import pandas as pd
import streamlit as st

from src.app.controller import AppController
from src.llm.chat_model import ChatModelError
from src.workflow.state import ConversationMessage


def render_dataset_profile(controller: AppController) -> None:
    state = controller.get_state()
    data_context = state.data_context

    st.subheader("Dataset Profile")

    if data_context.load_error:
        st.error(data_context.load_error)
        return

    if (
        not data_context.dataset_loaded
        or data_context.schema_summary is None
        or data_context.dataset_profile is None
    ):
        st.info("Upload a valid CSV to generate a local schema and profile summary.")
        return

    schema = data_context.schema_summary
    profile = data_context.dataset_profile

    metric_columns = st.columns(4)
    metric_columns[0].metric("Rows", schema.row_count)
    metric_columns[1].metric("Columns", schema.column_count)
    metric_columns[2].metric("Numeric", len(profile.numeric_columns))
    metric_columns[3].metric("Likely Time", len(profile.likely_time_columns))

    summary_columns = st.columns(3)
    summary_columns[0].write("**Likely Time Columns**")
    summary_columns[0].write(", ".join(profile.likely_time_columns) or "None detected")
    summary_columns[1].write("**Numeric Columns**")
    summary_columns[1].write(", ".join(profile.numeric_columns) or "None detected")
    summary_columns[2].write("**Categorical Columns**")
    summary_columns[2].write(", ".join(profile.categorical_columns) or "None detected")

    st.write("**Workspace Tables**")
    st.write(
        f"Source table: `{data_context.source_table_name or 'None'}` | "
        f"Working table: `{data_context.working_table_name or 'None'}` "
        f"(version `{data_context.working_table_version}`)"
    )

    st.write("**Column Schema**")
    st.dataframe(
        [
            {
                "column": column.name,
                "dtype": column.inferred_dtype,
                "semantic_type": column.semantic_type,
                "non_null_count": column.non_null_count,
                "missing_count": column.missing_count,
                "missing_pct": column.missing_pct,
            }
            for column in schema.columns
        ],
        width="stretch",
        hide_index=True,
    )

    st.write("**Data Quality Notes**")
    if profile.data_quality_issues:
        for issue in profile.data_quality_issues:
            st.write(f"- {issue}")
    else:
        st.caption("No obvious data-quality issues were detected.")


def render_analysis_plan(controller: AppController) -> None:
    state = controller.get_state()
    planning = state.planning

    st.subheader("Task Brief")

    if planning.task_brief is None:
        st.info("The current specialist can build a task brief when it needs one.")
        return

    task_brief = planning.task_brief
    st.write(f"**Objective:** {task_brief.analysis_objective}")
    st.write(f"**Candidate Value Columns:** `{', '.join(task_brief.candidate_value_columns) or 'None'}`")
    st.write(f"**Candidate Time Fields:** `{', '.join(task_brief.candidate_time_fields) or 'None'}`")
    st.write(f"**Candidate Grouping Columns:** `{', '.join(task_brief.candidate_grouping_columns) or 'None'}`")
    st.write(f"**Needs Transformation:** `{task_brief.needs_transformation}`")
    if task_brief.transformation_goals:
        st.write("**Transformation Goals**")
        for goal in task_brief.transformation_goals:
            st.write(f"- {goal}")
    if task_brief.analysis_goals:
        st.write("**Analysis Goals**")
        for goal in task_brief.analysis_goals:
            st.write(f"- {goal}")
    if task_brief.notes:
        st.write("**Notes**")
        for note in task_brief.notes:
            st.write(f"- {note}")


def render_execution_results(controller: AppController) -> None:
    state = controller.get_state()
    execution = state.execution

    st.subheader("Findings")

    if (
        not execution.evidence_tables
        and not execution.deterministic_findings
        and not execution.insight_summaries
    ):
        st.info("Grounded findings will accumulate here as the conversation updates the workspace.")
        return

    if execution.deterministic_findings:
        st.write("**Deterministic Findings**")
        for finding in execution.deterministic_findings:
            st.write(f"- `{finding.kind}` {finding.summary}")

    if execution.insight_summaries:
        st.write("**Synthesis Summaries**")
        for insight in execution.insight_summaries:
            st.write(f"- {insight}")

    if execution.candidate_conclusion:
        st.write("**Candidate Conclusion**")
        st.write(execution.candidate_conclusion)

    if execution.critique_notes:
        st.write("**Critique Notes**")
        for note in execution.critique_notes:
            st.write(f"- `{note.severity}` {note.summary}")

    if execution.executed_tools:
        st.caption(f"Executed tools: {', '.join(execution.executed_tools)}")

    if execution.transformation_history:
        st.write("**Transformation History**")
        for record in execution.transformation_history[-5:]:
            st.write(
                f"- v{record.version} `{record.action}` by `{record.agent}`: "
                f"{record.source_table_name} -> {record.target_table_name}"
            )

    if execution.sql_query_history:
        st.write("**SQL Trace**")
        for query in execution.sql_query_history[-5:]:
            st.write(
                f"- `{query.status}` on `{query.target_table or 'unknown'}` "
                f"rows=`{query.row_count}` columns=`{query.columns}`"
            )
            st.code(query.sql, language="sql")
            if query.error:
                st.caption(query.error)


def render_evidence_and_charts(controller: AppController) -> None:
    state = controller.get_state()
    execution = state.execution

    st.subheader("Evidence")

    if not execution.evidence_tables:
        st.info("Evidence tables will appear after the first real analysis pass.")
        return

    for table in execution.evidence_tables:
        st.write(f"**{table.title}**")
        if table.description:
            st.caption(table.description)
        st.dataframe(pd.DataFrame(table.rows), width="stretch", hide_index=True)

    if execution.chart_outputs:
        st.subheader("Charts")
        for chart in execution.chart_outputs:
            st.write(f"**{chart.title}**")
            if chart.description:
                st.caption(chart.description)
            chart_frame = pd.DataFrame(chart.data)
            if chart.chart_type == "line":
                st.line_chart(chart_frame.set_index(chart.x_field)[chart.y_field])
            else:
                st.bar_chart(chart_frame.set_index(chart.x_field)[chart.y_field])


def render_runtime_status(controller: AppController) -> None:
    state = controller.get_state()
    runtime = state.runtime

    st.subheader("Agent Runtime")
    st.caption("The current specialist stays active across turns until it explicitly hands off or the conversation requests a new owner.")
    st.write(f"Active agent: `{runtime.active_agent or 'None'}`")
    st.write(f"Turn count: `{runtime.turn_count}` / `{runtime.max_turns}`")
    if runtime.completion_note:
        st.caption(runtime.completion_note)
    if state.pending_confirmation is not None:
        st.warning(state.pending_confirmation.prompt)

    if runtime.activity_log:
        st.write("**Activity Log**")
        for activity in runtime.activity_log:
            st.write(f"- `{activity.agent}` [{activity.action}] {activity.detail}")
    else:
        st.info("Run the analysis to create the first agent activity log.")

    if runtime.handoff_history:
        st.write("**Handoffs**")
        for handoff in runtime.handoff_history:
            st.write(f"- `{handoff.from_agent}` -> `{handoff.to_agent}`: {handoff.reason}")


def render_chat_history(controller: AppController) -> None:
    state = controller.get_state()

    if not state.conversation.messages:
        st.info("Upload a CSV to initialize the workspace, then start chatting with the active specialist.")
        return

    for message in state.conversation.messages:
        with st.chat_message(message.role):
            if message.agent:
                st.caption(f"Agent: `{message.agent}`")
            st.markdown(message.content)


def render_report(controller: AppController) -> None:
    report_markdown = controller.get_state().execution.report_markdown
    st.subheader("Report")
    if not report_markdown:
        st.info("Ask the current specialist to generate a report when you want a markdown brief.")
        return

    st.markdown(report_markdown)
    st.download_button(
        "Download Report",
        data=report_markdown,
        file_name="decision-intelligence-report.md",
        mime="text/markdown",
    )


def render_state_snapshot(controller: AppController) -> None:
    state = controller.get_state()

    with st.expander("Workflow State Snapshot"):
        st.json(state.model_dump(mode="json"))


def main() -> None:
    st.set_page_config(page_title="Decision Intelligence Copilot", layout="wide")

    try:
        controller = AppController(st.session_state)
    except ChatModelError as exc:
        st.title("Decision Intelligence Copilot")
        st.error(str(exc))
        st.info("Set `OPENAI_API_KEY` and rerun the app. You can also override the model with `DECISION_COPILOT_API_MODEL`.")
        st.stop()

    state = controller.get_state()

    st.title("Decision Intelligence Copilot")
    st.caption("Chat-first analytical workspace with persistent specialist ownership, DuckDB-backed querying, explicit handoffs, and grounded artifacts.")

    uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
    controller.sync_uploaded_file(uploaded_file)
    controller.ensure_dataset_profile()
    state = controller.get_state()

    left, right = st.columns([3, 2])

    with left:
        st.subheader("Conversation")
        st.write(f"Uploaded file: `{state.input.uploaded_file_name or 'None'}`")
        st.write(f"Current owner: `{state.runtime.active_agent or 'router' if state.data_context.dataset_loaded else 'None'}`")
        st.write(f"API model: `{controller.get_model_name()}`")

        render_chat_history(controller)

        if state.pending_confirmation is not None:
            st.info("Reply `yes` or `no` in the chat box below to resolve the pending transformation.")

        user_message = st.chat_input(
            "Ask a question, request a transformation, refine the analysis, or ask for a report.",
            disabled=not state.data_context.dataset_loaded,
        )
        if user_message:
            with st.spinner("Running the next bounded specialist turn."):
                controller.submit_user_message(user_message)
            st.rerun()

        if state.errors:
            st.error("\n".join(state.errors))

    with right:
        st.subheader("Workspace")
        st.write(f"Session ID: `{state.session_id}`")
        st.write(f"Workflow status: `{state.status}`")
        st.write(
            f"Current owner: `{state.runtime.active_agent or state.runtime.last_completed_agent or 'None'}`"
        )

        render_runtime_status(controller)
        render_analysis_plan(controller)
        render_dataset_profile(controller)
        render_execution_results(controller)
        render_report(controller)

    render_evidence_and_charts(controller)
    render_state_snapshot(controller)


if __name__ == "__main__":
    main()
