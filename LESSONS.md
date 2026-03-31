# LESSONS.md

## Purpose

This document records recurring mistakes, mis-scoping patterns, and implementation lessons for Decision Intelligence Copilot.

It exists to keep the project:
- lightweight,
- grounded,
- demoable,
- and aligned with the current MVP direction.

`LESSONS.md` is a guardrail document, not a brainstorming document.
If a mistake, scoping failure, or implementation issue happens more than once, record it here so future work does not repeat it.

---

## How to Use This File

Add a new lesson when:
- the same mistake happens more than once,
- a scope drift pattern appears repeatedly,
- an implementation choice repeatedly makes the app harder to reason about,
- a validation gap repeatedly allows weak changes through,
- or a product framing mistake repeatedly pulls the project away from the MVP.

Each lesson should be:
- short,
- concrete,
- implementation-oriented,
- and phrased as a rule that future changes can follow.

Good lesson shape:
- what went wrong,
- why it matters,
- what rule should be followed next time.

Do not use this file for:
- speculative future ideas,
- feature requests,
- vague retrospectives,
- or low-signal notes that do not change behavior.

---

## Current Standing Lessons

## 1. Keep The Product Framed As A Lightweight Agentic BI Copilot

The product should feel like a local-first BI and analytics copilot for one uploaded CSV, not a narrowly scripted decision-review toy and not a full enterprise BI platform.

Rule:
- keep the MVP centered on natural-language question intake, grounded tool-based analysis, human-steerable branching, critic review, and a final executive brief.

## 2. Broad Question Intake Does Not Mean Unbounded Execution

Natural-language business questions can be broad at the UI layer, but execution must still be routed into bounded deterministic tools.

Rule:
- do not let freer input scope become an excuse for arbitrary agent behavior or fake autonomous analytics.

## 3. Ground Core Data Work In Deterministic Python And Pandas

The LLM should not be the primary engine for loading data, filtering rows, performing aggregations, comparing periods, or generating evidence tables.

Rule:
- keep core data operations in deterministic code and let the LLM interpret, orchestrate, explain, critique, and report on structured outputs.

## 4. Optimize Early For One Excellent Hero Demo Path

The MVP becomes stronger when the first milestones optimize for one polished walkthrough instead of broad capability coverage.

Rule:
- prioritize one canonical dataset, one canonical question, one meaningful branch, one convincing critic pass, and one strong final brief before broadening support.

## 5. Human-Steerable Branches Must Feel Meaningful

Branches are a differentiator only when they change the analytical story in a visible way.

Rule:
- prefer strategic next cuts such as region vs category vs segment, comparison emphasis, or metric emphasis.
- avoid decorative branches that do not materially affect the downstream analysis.

## 6. The Critic Layer Must Add Real Value

If the critic is only a softer restatement of the findings, it does not justify its place in the product.

Rule:
- make critic output challenge confidence, call out weak evidence, and surface caveats that could change how the result is interpreted.

## 7. The Final Artifact Must Read Like A Decision Brief

A generic summary weakens the portfolio value of the app.

Rule:
- the final output should clearly show the question, analysis path, evidence, branch decisions, caveats, confidence, recommendation, and next actions.

## 8. Do Not Overdesign The Workflow Early

Premature orchestration complexity is a recurring failure mode in agentic projects.

Rule:
- use the lightest staged workflow that supports the current milestone.
- do not build elaborate LangGraph abstractions, subgraphs, agent swarms, or reusable orchestration frameworks before the happy path works.

## 9. Avoid Infrastructure Creep

This repository is intentionally local-first and MVP-first.

Rule:
- do not introduce Postgres, Redis, queues, microservices, Docker requirements, cloud deployment layers, warehouse connectors, semantic-layer infrastructure, or multi-user architecture unless the source-of-truth docs explicitly require them.

## 10. Keep The UI Thin And Product-Focused

Frontend complexity can absorb time without improving the core demo.

Rule:
- Streamlit should stay simple and should focus on upload, question intake, profile visibility, workflow progress, tables and charts, branch selection, critic findings, final brief display, and artifact download.

## 11. Fail Clearly Instead Of Faking Coverage

A misleading answer is worse than a bounded failure in this project.

Rule:
- if the dataset is unusable, the schema does not support the requested analysis, or the question exceeds current tool support, fail clearly and stop rather than fabricating confidence.

## 12. Test Structure, State, And Evidence More Than Prose

LLM wording will vary. The product quality comes from grounded structure, not exact phrasing.

Rule:
- test deterministic tools thoroughly, test workflow state transitions and pause or resume behavior, and validate that outputs include required evidence-backed sections rather than snapshotting exact wording.

## 13. Keep Docs In Sync With Scope Pivots

When the product framing changes, stale docs quickly create confusion and implementation drift.

Rule:
- if a change affects product scope, architecture, milestone sequencing, test expectations, or recurring guardrails, update `PRD.md`, `ARCHITECTURE.md`, `PLAN.md`, `TESTS.md`, and `LESSONS.md` intentionally in the same pass where feasible.

---

## Anti-Patterns To Watch For

These are strong warning signs that the project is drifting:

- the app starts sounding like a generic `chat with your CSV` demo
- the LLM is doing core calculations that should be deterministic
- branch options are cosmetic and do not change the analysis path
- critic output is present but does not challenge the conclusion
- the final brief reads like a dump of intermediate notes instead of a decision-ready artifact
- orchestration abstractions become more complex than the supported workflow
- infrastructure is added before the hero demo is stable
- docs describe one product while the code is implementing another

---

## Update Rule

When adding a new lesson:
- keep the entry short,
- write it as a future rule,
- remove or rewrite stale lessons if the product direction changes,
- and prefer a small number of high-signal lessons over a long archive of minor notes.
