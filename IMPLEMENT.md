# IMPLEMENT.md

## Purpose

This document governs how implementation should be carried out in this repository.

It is an execution playbook, not a product scope document.
Its job is to keep day-to-day coding disciplined, aligned, and scoped correctly while Decision Intelligence Copilot is being built.

Use this file to guide:
- how milestones are implemented,
- how code changes are scoped,
- how the workflow is built,
- how validation is performed,
- and how implementation drift is prevented.

---

## Source-of-Truth Precedence

Use the project docs in this order during implementation:

1. `PRD.md`
Product intent, scope, and MVP boundaries.

2. `ARCHITECTURE.md`
Technical structure, workflow shape, and system boundaries.

3. `PLAN.md`
Milestone sequencing and what should be built next.

4. `IMPLEMENT.md`
Execution discipline for how work should be carried out.

5. `TESTS.md`
Validation expectations and milestone check requirements.

6. `AGENTS.md`
Repository-wide implementation guardrails and working style expectations.

7. `LESSONS.md`
Recurring mistakes and anti-patterns to avoid.

### How To Use These Together

- Use `PRD.md` to decide whether something belongs in the MVP at all.
- Use `ARCHITECTURE.md` to decide where a change belongs and what technical shape it should take.
- Use `PLAN.md` to decide whether the current milestone should include the work now or later.
- Use `IMPLEMENT.md` to decide how to execute the work without overbuilding.
- Use `TESTS.md` to decide what must be validated before calling the work complete.
- Use `AGENTS.md` to stay aligned with repo-wide constraints and working style.
- Use `LESSONS.md` to avoid repeating known mistakes.

### If Code And Docs Drift

If implementation and docs diverge:
- do not ignore the mismatch,
- do not quietly continue coding,
- determine whether the code or the docs are correct,
- then update the appropriate doc or revise the code intentionally.

Do not allow silent drift between:
- product scope,
- architecture,
- milestone sequencing,
- implementation behavior,
- validation expectations.

---

## Implementation Philosophy

### MVP First

Build the smallest useful version that demonstrates the core product promise.

Prioritize:
- one uploaded CSV,
- natural-language business question intake,
- grounded analysis tooling,
- human-steerable branching,
- critic behavior,
- final brief generation,
- local demoability.

Do not prioritize:
- platform breadth,
- enterprise readiness,
- generic extensibility,
- infrastructure completeness,
- frontend polish.

### One Polished Vertical Slice First

The first real goal is one strong end-to-end walkthrough, not broad coverage.

That means:
- build the hero flow early,
- make it grounded,
- make it understandable,
- make it reliable,
- then broaden only after it works.

### Local-First

Assume the product runs:
- locally,
- in-process,
- with Streamlit,
- on one user session,
- on one uploaded CSV at a time.

### Simple, Inspectable Code

The code should be easy to review quickly.

Prefer:
- explicit modules,
- explicit state,
- explicit tool inputs and outputs,
- simple orchestration,
- readable Pandas logic.

Avoid:
- magical indirection,
- framework-heavy abstractions,
- hidden behavior in prompts,
- architecture that is more complex than the workflow.

### Strong Portfolio Value Over Platform Breadth

The project should feel like a compelling, thoughtful product demo.

That means:
- grounded outputs,
- visible reasoning artifacts,
- meaningful branch points,
- useful critic output,
- and a strong final brief.

### Grounded Analysis Over Free-Form LLM Behavior

The LLM should support the workflow.
It should not replace the deterministic analysis layer.

Core evidence should come from:
- Python,
- Pandas,
- explicit tools,
- and structured outputs.

---

## Milestone Execution Rules

### Implement One Milestone At A Time

Only implement the milestone or subtask currently being worked on.

Do not:
- partially implement future milestones,
- add infrastructure because it might be useful later,
- widen scope because a later phase will need it.

### Keep The App Runnable After Every Milestone

At the end of each milestone:
- the app should still start,
- the current workflow should still run,
- and the repo should remain in a usable state.

### Keep Diffs Scoped And Minimal

Make the smallest reasonable change that completes the current task.

Avoid:
- broad refactors,
- unrelated cleanup,
- speculative reorganizations,
- renaming large areas of the codebase without strong reason.

### Do Not Speculate Beyond The Plan

If a current milestone does not require:
- richer persistence,
- additional agent roles,
- deeper abstractions,
- broader analysis coverage,
- or new infrastructure,

do not add them.

### Treat Milestone Acceptance Criteria As Build Boundaries

Use `PLAN.md` milestone acceptance criteria as the implementation stop line.

If the acceptance criteria are met and validated, stop and hand off rather than continuing into adjacent work.

---

## Vertical Slice Strategy

Prioritize the hero flow early and keep using it as the primary design benchmark.

### Build The Smallest End-To-End Path First

The first complete path should show:
- CSV upload,
- schema and profile generation,
- natural-language question intake,
- bounded tool-based analysis,
- one meaningful branch,
- one branch-driven follow-up,
- critic review,
- final executive brief.

### Optimize The Hero Walkthrough Before Broadening

If the hero walkthrough is weak, adding more coverage is the wrong move.

Broaden only after:
- the core walkthrough works,
- the outputs are grounded,
- the branch is meaningful,
- the critic is useful,
- the final brief is coherent.

### Prefer Depth In The Main Flow Over Breadth Elsewhere

A narrower but polished walkthrough is better than a wide set of shallow features.

---

## Workflow Implementation Rules

### Keep Orchestration Simple

Use a staged workflow that is easy to inspect and explain.

LangGraph is appropriate, but only if used simply.
Do not build:
- elaborate graph abstractions,
- reusable subgraph frameworks,
- large agent swarms,
- orchestration systems that exceed the current workflow needs.

### Target MVP Flow Shape Explicitly

Cap the MVP workflow to:
1. one initial analysis pass,
2. one branch-driven follow-up pass,
3. then critic,
4. then final brief.

This cap is intentional.

### Do Not Build Open-Ended Autonomous Loops

Do not implement:
- recursive self-improvement loops,
- autonomous self-debugging loops,
- open-ended replanning cycles,
- multi-turn autonomous exploration loops without clear bounds.

If more workflow breadth is needed later, it must be added intentionally in a future milestone.

### Keep Workflow State Explicit

Each stage should read and write well-defined fields.

Do not hide important workflow control in:
- unstructured prompt text,
- implicit globals,
- fragile UI callbacks,
- or ad hoc side effects.

### Preserve Product-Visible Reasoning Artifacts

The workflow should produce artifacts users can see and understand, such as:
- schema/profile summary,
- analysis plan,
- executed analytical path,
- branch question and options,
- findings,
- critic notes,
- final recommendation.

---

## Tool-Layer Rules

### Keep Tools Deterministic

Data operations should be performed by deterministic Python and Pandas tools.

Prefer explicit functions for:
- loading data,
- profiling schema,
- filtering,
- grouping and aggregation,
- comparison,
- ranking,
- chart data preparation,
- evidence packaging.

### Keep The Tool Layer Small

The tool layer should remain:
- bounded,
- testable,
- inspectable,
- easy to reason about.

Do not create a large tool catalog before it is needed.

### Prefer Clear Functions Over Generic Execution

Prefer explicit functions and narrow utilities over:
- arbitrary code generation,
- notebook-style execution,
- unrestricted Python execution by default,
- generic tool-call systems that hide what the app actually supports.

### Make Tool Outputs Structured

Tool outputs should be shaped for downstream use by:
- planner logic,
- insight synthesis,
- branching,
- critic review,
- and final report generation.

Return structured data, not only prose.

---

## LLM Usage Rules

Use LLMs for:
- question interpretation,
- planning,
- tool selection or suggestion,
- insight synthesis,
- branch explanation,
- critic narrative,
- final brief writing.

Do not use LLMs as the primary engine for:
- loading data,
- schema detection,
- filtering rows,
- aggregations,
- comparisons,
- metric calculations,
- evidence generation.

### Broad Input, Bounded Execution

Natural-language input can be broad.
Execution still must route into bounded supported operations.

If a question exceeds current support:
- say so clearly,
- fail honestly,
- and do not fabricate a fully grounded answer.

### Validate Structure More Than Exact Wording

LLM outputs should be designed to produce structured sections and fields.

Implementation should favor:
- explicit schemas where useful,
- predictable fields,
- product-visible sections,
- evidence-linked narratives.

Do not hardwire the product around brittle exact-text expectations.

---

## UI Implementation Rules

### Streamlit Only For MVP

Use Streamlit for the MVP UI.
Do not introduce a different frontend stack unless explicitly requested.

### Keep The UI Workflow-Oriented

Implement only what is needed for:
- file upload,
- question input,
- schema and profile display,
- workflow progress,
- tables and charts,
- branch selection,
- critic findings,
- final brief display,
- artifact download.

### Avoid UI Scope Creep

Do not add:
- authentication,
- advanced styling systems,
- multi-page navigation unless clearly needed,
- dashboards unrelated to the workflow,
- collaboration features,
- frontend state systems more complex than Streamlit needs.

### Make Important Workflow Stages Visible

The UI should help the user understand:
- where they are in the process,
- what was analyzed,
- what branch is being offered,
- what caveats were found,
- and what final recommendation is being made.

---

## State And Persistence Rules

### Use Typed Workflow State Where Possible

State should be explicit and typed where practical.

Prefer:
- clear state models,
- predictable fields,
- explicit transitions,
- explicit status and error fields.

### Prefer Streamlit Session State First

Use Streamlit session state as the default mechanism for:
- current inputs,
- workflow progress,
- branch selection state,
- current outputs.

### Prefer Local File Export For Artifacts

Use local file export for final brief artifacts.

### Only Add More Persistence If Truly Needed

Only add:
- JSON snapshots,
- SQLite,

if the current milestone genuinely requires them for UX or validation.

Do not introduce heavier persistence.

---

## Error Handling Rules

### Fail Clearly And Visibly

When something breaks:
- identify the failing stage,
- preserve enough context to debug,
- show a useful message,
- stop the workflow honestly.

### Avoid Silent Fallbacks

Do not quietly:
- skip failed stages,
- invent missing results,
- substitute vague prose for missing evidence,
- or continue as if the analysis succeeded.

### Unsupported Questions Or Schemas Should Fail Honestly

If the current dataset or question is outside the supported path:
- say so,
- surface the limitation,
- do not pretend the result is grounded if it is not.

### Preserve Context In Failure

The system should preserve enough information to understand:
- what step failed,
- what input caused it,
- what state existed at the time,
- and whether the user can retry.

---

## Validation And Handoff Rules

### Validate After Every Milestone

After implementing a milestone or meaningful subtask:
- run the validations required by `TESTS.md`,
- perform the relevant manual checks,
- confirm the app remains runnable,
- and verify the hero path has not regressed.

### Do Not Claim Completion Without Verification

A milestone is not complete because the code compiles or looks plausible.

It is complete only when:
- the required automated checks pass,
- the required manual checks are performed,
- and the outputs behave as expected.

### Summarize Handoff Clearly

When handing work back, summarize:
- what changed,
- what was validated,
- what remains incomplete,
- and any known limitations or follow-up items.

### Keep Validation Aligned With The Current Milestone

Do not over-test unrelated future behavior.
Do not skip required checks for the current milestone.

---

## What Not To Build Yet

Do not build these unless the source-of-truth docs explicitly change:
- authentication,
- Docker as a requirement,
- Postgres,
- Redis,
- task queues,
- warehouse or database connectors,
- semantic-layer platform behavior,
- cloud deployment,
- external SaaS integrations,
- free-form Python execution agents by default,
- enterprise BI platform features,
- broad autonomous multi-agent systems.

These are explicitly deferred because they pull the repo away from the MVP.

---

## Working Style Expectations

When doing implementation work:
1. read the relevant docs first,
2. plan before non-trivial work,
3. implement only the requested milestone or subtask,
4. keep the diff scoped,
5. validate immediately,
6. update docs only when needed and intentionally,
7. summarize the result clearly.

When uncertain, prefer:
- smaller scope,
- simpler code,
- explicit structure,
- deterministic behavior,
- grounded outputs,
- stronger demo value.

---

## Practical Rule Of Thumb

If a proposed implementation feels:
- more like platform engineering than product delivery,
- more like autonomous research than bounded analytics,
- more like infrastructure than a local MVP,
- or more like generic AI magic than grounded evidence generation,

it is probably outside the current implementation target and should be reduced in scope.
