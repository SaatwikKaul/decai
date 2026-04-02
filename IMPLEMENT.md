# IMPLEMENT.md

## Purpose

This document defines how implementation should be carried out during the architecture reset phase.

It is an execution playbook, not a product-scope document.
Its job is to keep coding aligned with the new architecture:
- specialist agent ownership,
- explicit analysis workspace state,
- DuckDB-backed querying,
- bounded iterative tool use,
- explicit handoffs,
- deterministic evidence generation,
- selective critique when relevant,
- and on-demand report generation from grounded artifacts.

---

## Source-Of-Truth Precedence

Use the project docs in this order:

1. `PRD.md`
2. `ARCHITECTURE.md`
3. `PLAN.md`
4. `IMPLEMENT.md`
5. `TESTS.md`
6. `AGENTS.md`
7. `LESSONS.md`

If code and docs drift:
- stop,
- determine which is wrong,
- then intentionally align them.

Do not continue coding on top of ambiguity.

---

## Implementation Philosophy

### 1. Evolve, Do Not Restart
This is the same project continuing into a new phase.

Preserve useful foundations where they still fit:
- ingestion
- schema/profile logic
- deterministic tools
- evidence packaging
- chart preparation
- Streamlit shell
- hero dataset and walkthrough

Refactor architecture, not product value, unless the milestone explicitly changes product behavior.

### 2. Workspace First
The central state object is now the analysis workspace.

Optimize for:
- source dataset tracking
- working dataset tracking
- conversation history
- transformation history
- query traces
- evidence artifacts
- findings
- critique
- handoffs
- report artifacts

Do not optimize for stage-machine completeness.
Agents should generally consume a bounded summarized workspace view for the current turn rather than the full raw workspace.

### 3. Broad Agents, Small Tools
The architectural center is:
- a few broad specialists
- small composable tools
- explicit handoffs

Avoid:
- giant workflow tools
- many narrow agents
- orchestration machinery as the main product

### 4. Local-First And Bounded
Assume:
- one local app
- one uploaded CSV
- one active agent at a time
- one bounded runtime turn per user message
- bounded turns
- bounded tool calls
- bounded critic review when introduced

### 5. Deterministic Execution Remains Core
LLMs decide what to do and synthesize what happened.
DuckDB, Pandas, and deterministic tools remain the source of truth for actual analytical work.

---

## Milestone Execution Rules

### Implement One Milestone At A Time
Only build the current milestone or explicitly requested subtask.

Do not:
- partially build later milestones
- smuggle platform ambitions into the MVP
- widen scope because the architecture could theoretically support it later

### Keep The App Runnable After Every Milestone
At the end of each milestone:
- the app should still start
- the runtime should still execute as far as that milestone requires
- the repo should remain in a coherent state

### Keep Diffs Scoped
Make the smallest reasonable change that cleanly achieves the milestone.

Avoid:
- broad unrelated cleanup
- speculative abstractions
- major renames without architectural payoff

### Refactor Before Replacing
Before deleting or replacing code, ask:
- does it still help the workspace-centered architecture?
- does it strengthen deterministic evidence generation?
- does it reduce confusion or increase it?

If the module still fits, adapt it.
If it only preserves a stale worldview, remove it.

---

## Workspace Implementation Rules

### Keep Source Data Immutable
The uploaded CSV is the immutable source dataset.

Do not:
- overwrite it
- silently mutate it
- treat it as the working dataset

### Use Working Dataset Versions
Transformations should apply to the working dataset representation.

The working dataset should be tracked explicitly.

### Record Transformations
Whenever the working dataset changes, record:
- what changed
- why
- which agent made the change
- and what the new working version is

### Preserve Query And Tool Traces
The workspace should capture:
- executed SQL
- tool calls
- evidence artifacts
- findings
- handoffs

These are not optional extras.
They are the product’s inspectability layer.

### Preserve Conversation State
The workspace should preserve:
- chat history
- current active owner
- pending confirmation state when relevant
- report artifact availability

The product is not a sequence of isolated one-shot runs.

---

## DuckDB And Pandas Rules

### DuckDB Is The Primary Query Engine
Use DuckDB as the main substrate for local analytical querying and working-table operations.

That means:
- analytical SQL belongs in DuckDB
- working-table creation belongs in DuckDB
- structured local query execution belongs in DuckDB

### Pandas Has A Supporting Role
Use Pandas for:
- schema/profile helpers
- shaping query results when convenient
- chart preparation
- evidence packaging
- auxiliary transformation helpers where SQL is not the clearest path

Do not keep describing the project as Pandas-only.

### Keep Their Responsibilities Clear
If a task is fundamentally SQL-shaped or table-shaped, prefer DuckDB.
If a task is fundamentally dataframe-shaping or artifact-prep, Pandas is acceptable.

---

## Agent And Tool Rules

### Router Is First Assignment Only
The router decides the first owner.
After that, specialists own the task unless a handoff occurs.

Do not make the router the permanent central controller.

### Transformation Agent Is A Real Owner
The Data Engineering / Transformation Agent is not a fake pre-processing wrapper.

It should own:
- schema understanding
- transformation operations
- data readiness
- working-data creation
- handoff to analysis when appropriate

### Analysis Agent Is A Real Owner
The Analysis Agent should:
- inspect the current workspace
- decide which analytical tool to call next
- produce evidence
- respond conversationally each turn
- generate a report only when the user explicitly asks for one
- continue, hand off, or stop

### Critic Is Planned Selective Review
The critic is planned as a bounded late-stage capability rather than a constant live step in every turn.
Do not make the critic a constant adversary on every step.

### Prefer Small Composable Tools
Tools should be discrete and inspectable.

Avoid:
- one-click “analyze everything”
- one-click “transform everything”
- oversized tools that hide analytical decisions

### Tools Should Write Structured Workspace Artifacts
Tool outputs should update the workspace with structured artifacts rather than burying results in free-form text.

### Do Not Auto-Finalize Every Turn
A normal analytical turn should not assume it must finalize the whole task, invoke critique, or generate a report.
Preserve continuity unless the user explicitly asks to wrap up or the runtime must fail clearly.

---

## Orchestration Rules

### Do Not Overengineer Runtime Structure
Do not make runtime topology the main design object.

If agent/tool/handoff behavior can solve the problem directly, prefer that over adding runtime machinery.

### Keep The Runtime Thin
The runtime should mainly:
- hold the workspace
- keep track of the active owner
- preserve conversation continuity
- allow bounded sequential tool use
- record handoffs
- stop cleanly

The currently active specialist should persist across user turns until explicit handoff or task completion.
Use persisted runtime state or a checkpointer where appropriate to preserve that continuity.

### Route Later Turns Directly To The Current Specialist
The first user turn should go to the router.
Later user turns should go directly to the currently active specialist by default unless an explicit handoff changes ownership.

### Keep Handoffs Explicit
Every handoff should preserve:
- `from_agent`
- `to_agent`
- `reason`
- payload/context
- evidence references where relevant
- turn index or timestamp if useful

### Keep Execution Sequential
Do not introduce:
- parallel execution
- concurrent agent branches
- fan-out/fan-in

### Align Runtime Behavior With Swarm-Style Handoffs
Prefer a Swarm-style handoff model in which the active specialist remains active across turns and ownership changes only through explicit handoff tools.
Do not recreate a router-micromanaged loop when persisted active-owner runtime state is sufficient.

### Bound The Runtime Explicitly
The implementation should support explicit limits such as:
- max turns
- max tool calls
- bounded critique reconsideration

Fail clearly when a request exceeds supported behavior.

---

## Destructive-Transformation Rules

### Guard Destructive Operations
Potentially destructive operations such as:
- dropping rows
- dropping columns
- irreversible casts
- overwriting values
- heavy filtering

should be treated as guarded operations.

### Destructive-Operation Policy

| Policy | Examples | Default Behavior |
| --- | --- | --- |
| Safe by default | rename column, add derived column, non-lossy normalization or standardization, reversible metadata-like cleanup where appropriate | may apply directly and record the change |
| Require confirmation | drop rows, drop columns, overwrite values, irreversible type coercions, heavy filtering that materially changes the working dataset | require explicit confirmation before applying |

### Prefer Confirmation Before Material Change
If an operation materially changes the working dataset, the architecture should assume the system may ask the user for confirmation before applying it.

### Keep The Guardrail Inspectable
Guarded-operation requests and outcomes should be recorded in workspace state.

### Pending Confirmation Is Runtime State
Guarded transformations should create explicit pending confirmation state and wait for a later user turn to approve or deny the action before applying the change.

### On-Demand Reports Only
Report generation should be implemented as an explicit user-triggered path rather than the automatic end of a normal analytical turn.

---

## Validation Rules

### Validate After Every Milestone
At minimum, run the validations required by `TESTS.md` that correspond to the milestone.

### Validate The Workspace, Not Just Output Text
Validation should confirm:
- workspace correctness
- immutability of the source dataset
- working-version behavior
- SQL trace logging
- transformation history
- handoff logging
- active-owner persistence across turns
- bounded runtime behavior
- report artifact shape

### Prefer Structural Validation Over Prompt Snapshotting
Do not overfit tests to exact model wording.
Prefer validating artifact structure and grounded references.

### Summarize Every Milestone Clearly
When finishing a milestone, summarize:
- what changed
- what was preserved
- what was validated
- what remains deferred

---

## What Not To Build Yet

Do not add by default:
- auth
- Docker as a requirement
- Postgres or Redis
- queues or workers
- connector ecosystems
- warehouse integrations
- RAG
- vector databases
- sandboxed arbitrary code execution
- platform-scale skill systems
- enterprise BI infrastructure
- parallel execution
- open-ended autonomy

---

## Working Style Expectations

When asked to perform work:
1. read the docs first
2. identify what from the foundation phase should be preserved
3. plan the smallest viable milestone change
4. implement only that milestone
5. validate immediately
6. update docs only when needed and intentionally
7. summarize clearly

When uncertain, prefer:
- smaller scope
- simpler runtime behavior
- explicit workspace structure
- small composable tools
- deterministic evidence
- maintainability

---

## Summary

Implementation in this repository should treat the architecture reset as a focused evolution of a working foundation.

The build standard is:
- preserve useful earlier work,
- center the app on an explicit analytical workspace,
- use DuckDB for structured analysis,
- keep agents broad,
- keep tools small,
- keep the source dataset immutable,
- keep handoffs explicit,
- keep critique bounded,
- and keep the app understandable in a live walkthrough.
