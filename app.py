import pandas as pd
import streamlit as st

from src.app.controller import AppController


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
        use_container_width=True,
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

    st.subheader("Analysis Plan")

    if planning.question_interpretation is None:
        st.info("Run the analysis to generate the first bounded plan.")
        return

    interpretation = planning.question_interpretation
    st.write(f"**Objective:** {planning.analysis_objective or interpretation.analysis_objective}")
    st.write(f"**Analysis Type:** `{interpretation.analysis_type}`")
    st.write(f"**Focus Metric:** `{interpretation.focus_metric}`")
    st.write(f"**Time Column:** `{interpretation.time_column or 'None'}`")
    st.write(f"**Segment Columns:** `{', '.join(interpretation.segment_columns) or 'None'}`")

    if planning.analysis_plan:
        st.write("**Plan Steps**")
        for step in planning.analysis_plan:
            st.write(f"- {step}")

    if planning.tool_plan:
        st.write("**Deterministic Tool Plan**")
        for tool_step in planning.tool_plan:
            st.write(f"- `{tool_step.name}`: {tool_step.purpose}")


def render_execution_results(controller: AppController) -> None:
    state = controller.get_state()
    execution = state.execution

    st.subheader("Findings")

    if not execution.evidence_tables and not execution.insight_summaries:
        st.info("Run the hero flow to generate grounded evidence and insight summaries.")
        return

    if execution.insight_summaries:
        for insight in execution.insight_summaries:
            st.write(f"- {insight}")

    if execution.candidate_conclusion:
        st.write("**Candidate Conclusion**")
        st.write(execution.candidate_conclusion)

    if execution.executed_tools:
        st.caption(f"Executed tools: {', '.join(execution.executed_tools)}")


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
        st.dataframe(pd.DataFrame(table.rows), use_container_width=True, hide_index=True)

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


def render_stage_list(controller: AppController) -> None:
    state = controller.get_state()

    st.subheader("Workflow Progress")
    st.caption("Milestone 3 adds a real bounded analysis pass while keeping the workflow linear and inspectable.")

    for stage in state.stages.values():
        st.markdown(f"**{stage.label}**")
        st.write(f"Status: `{stage.status}`")
        if stage.detail:
            st.caption(stage.detail)


def render_state_snapshot(controller: AppController) -> None:
    state = controller.get_state()

    with st.expander("Workflow State Snapshot"):
        st.json(state.model_dump(mode="json"))


def main() -> None:
    st.set_page_config(page_title="Decision Intelligence Copilot", layout="wide")

    controller = AppController(st.session_state)
    state = controller.get_state()

    st.title("Decision Intelligence Copilot")
    st.caption("Milestone 3: bounded analysis tools, local MLX-backed question interpretation, and grounded hero-flow findings.")

    uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
    question_value = st.text_area(
        "Ask a business question",
        value=state.input.user_question,
        height=120,
        placeholder="Example: Why did profit decline last quarter, what are the main drivers, and where should we investigate first?",
    )

    controller.sync_inputs(uploaded_file, question_value)
    controller.ensure_dataset_profile()
    state = controller.get_state()

    left, right = st.columns([3, 2])

    with left:
        run_clicked = st.button("Run Analysis", type="primary")

        if run_clicked:
            with st.spinner(
                "Running deterministic analysis and local model synthesis. The first local model load may take a while."
            ):
                controller.run_workflow_shell()
            state = controller.get_state()

        st.subheader("Session Inputs")
        st.write(f"Uploaded file: `{state.input.uploaded_file_name or 'None'}`")
        st.write(f"Uploaded file size: `{state.input.uploaded_file_size or 0}` bytes")
        st.write(f"Question: `{state.input.user_question or 'None'}`")
        st.write(f"Local model: `{controller.get_local_model_name()}`")

        render_dataset_profile(controller)
        render_stage_list(controller)

        if state.errors:
            st.error("\n".join(state.errors))

    with right:
        st.subheader("Run Summary")
        st.write(f"Session ID: `{state.session_id}`")
        st.write(f"Workflow status: `{state.status}`")
        st.write(f"Current step: `{state.current_step or 'None'}`")

        render_analysis_plan(controller)
        render_execution_results(controller)

        if state.stage_outputs:
            st.subheader("Stage Outputs")
            for stage_key, message in state.stage_outputs.items():
                stage = state.stages[stage_key]
                st.markdown(f"**{stage.label}**")
                st.write(message)

    render_evidence_and_charts(controller)
    render_state_snapshot(controller)


if __name__ == "__main__":
    main()
