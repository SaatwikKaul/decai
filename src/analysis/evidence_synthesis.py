from __future__ import annotations

from typing import Any

from src.workflow.state import WorkspaceTaskBrief


def synthesize_evidence_findings(
    *,
    question: str,
    task_brief: WorkspaceTaskBrief,
    packaged_evidence: dict[str, Any],
    llm_provider: Any,
    callbacks: list[Any] | None = None,
) -> dict[str, Any]:
    system_prompt = (
        "You are a grounded analytics copilot. Summarize only from the provided evidence. "
        "Output JSON only with keys: insight_summaries, candidate_conclusion."
    )
    user_prompt = (
        f"Question: {question}\n"
        f"Task brief: {task_brief.model_dump(mode='json')}\n"
        f"Evidence: {packaged_evidence}"
    )

    try:
        response = llm_provider.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=384,
            callbacks=callbacks,
        )
    except ValueError:
        return _fallback_synthesis(packaged_evidence)

    insight_summaries = response.get("insight_summaries", [])
    candidate_conclusion = str(response.get("candidate_conclusion") or "").strip()

    if not isinstance(insight_summaries, list) or not insight_summaries or not candidate_conclusion:
        return _fallback_synthesis(packaged_evidence)

    return {
        "insight_summaries": [str(item).strip() for item in insight_summaries if str(item).strip()],
        "candidate_conclusion": candidate_conclusion,
    }


def _fallback_synthesis(packaged_evidence: dict[str, Any]) -> dict[str, Any]:
    tables = packaged_evidence.get("tables", [])
    if not tables:
        return {
            "insight_summaries": [
                "No grounded evidence tables were available, so the workspace needs another query before synthesis."
            ],
            "candidate_conclusion": "The current workspace does not yet contain enough packaged evidence to support a grounded answer.",
        }

    insights: list[str] = []
    for table in tables[:3]:
        title = str(table.get("title") or "Evidence table")
        columns = [str(column) for column in table.get("columns", [])]
        rows = table.get("rows", [])
        if rows:
            sample_row = rows[0]
            sample_pairs = ", ".join(
                f"{key}={value}" for key, value in list(sample_row.items())[:4]
            )
            insights.append(
                f"`{title}` returned {len(rows)} preview rows with columns {columns}. "
                f"The first row shows {sample_pairs}."
            )
        else:
            insights.append(
                f"`{title}` returned no preview rows but exposed columns {columns}."
            )

    non_empty_tables = [table for table in tables if table.get("rows")]
    first_non_empty_table = non_empty_tables[-1] if non_empty_tables else tables[-1]
    top_row = first_non_empty_table.get("rows", [{}])[0] if first_non_empty_table.get("rows") else {}
    if top_row:
        leading_facts = ", ".join(
            f"{key}={value}" for key, value in list(top_row.items())[:4]
        )
        conclusion = (
            "The current workspace contains grounded SQL evidence. "
            f"The strongest visible result is from `{first_non_empty_table.get('title', 'the latest evidence table')}`, "
            f"where the first row reports {leading_facts}."
        )
    else:
        conclusion = (
            "The current workspace contains packaged SQL evidence, but the visible previews are empty and need another query before a stronger conclusion."
        )
    return {
        "insight_summaries": insights,
        "candidate_conclusion": conclusion,
    }
