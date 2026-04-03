from __future__ import annotations

from typing import Any

from src.tools.evidence import package_evidence
from src.workflow.state import WorkflowState, get_workspace_summary


def generate_workspace_report(
    *,
    state: WorkflowState,
    llm_provider: Any,
    callbacks: list[Any] | None = None,
) -> str:
    packaged_evidence = package_evidence(
        state.execution.evidence_tables,
        state.execution.chart_outputs,
    )
    system_prompt = (
        "You are writing a concise analytical report for a tabular-data copilot. "
        "Use only the provided workspace summary, findings, and evidence. "
        "Return markdown only."
    )
    user_prompt = (
        f"Latest user request: {state.input.user_question}\n"
        f"Workspace summary: {get_workspace_summary(state)}\n"
        f"Deterministic findings: {[finding.model_dump(mode='json') for finding in state.execution.deterministic_findings]}\n"
        f"Critique notes: {[note.model_dump(mode='json') for note in state.execution.critique_notes]}\n"
        f"Insight summaries: {state.execution.insight_summaries}\n"
        f"Candidate conclusion: {state.execution.candidate_conclusion}\n"
        f"Evidence: {packaged_evidence}\n"
        "Write a short markdown brief with sections: Overview, Key Evidence, Caveats, Recommended Next Step."
    )

    try:
        report = llm_provider.generate_text(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=700,
            callbacks=callbacks,
        ).strip()
    except Exception:
        report = ""

    if report:
        return report

    return (
        "# Analytical Brief\n\n"
        "## Overview\n"
        f"{state.execution.candidate_conclusion or 'The workspace contains grounded analytical artifacts.'}\n\n"
        "## Key Evidence\n"
        + "\n".join(
            f"- {summary}"
            for summary in (
                [finding.summary for finding in state.execution.deterministic_findings]
                + state.execution.insight_summaries
            )[:5]
        )
        + "\n\n## Caveats\n"
        + (
            "\n".join(
                f"- {note.summary}"
                for note in state.execution.critique_notes[:3]
            )
            if state.execution.critique_notes
            else "- Stay aligned with the displayed evidence artifacts and SQL trace.\n"
        )
        + "\n## Recommended Next Step\n"
        + "- Continue the conversation to refine the current query, request a transformation, or inspect another subset."
    )
