# AGENTS.md

## Purpose

This file gives repository-level instructions to Codex for working on Decision Intelligence Copilot in its new architecture phase.

The project should now be treated as:
- a local-first chat-first tabular-data copilot,
- built around broad specialist agents,
- explicit handoffs,
- bounded iterative tool use,
- an explicit analysis workspace,
- DuckDB-backed analysis,
- deterministic evidence generation,
- and on-demand reporting.

It should not be treated as:
- a rigid staged workflow,
- a custom graph-engineering exercise,
- a platform clone,
- or an unconstrained autonomous system.

---

## Source Of Truth

Use the following documents as the source of truth:

1. `PRD.md`
2. `ARCHITECTURE.md`
3. `PLAN.md`
4. `IMPLEMENT.md`
5. `TESTS.md`
6. `LESSONS.md`

If there is a conflict:
- `PRD.md` defines product direction and scope
- `ARCHITECTURE.md` defines system shape
- `PLAN.md` defines milestone sequencing
- `IMPLEMENT.md` defines execution rules
- `TESTS.md` defines validation requirements
- `LESSONS.md` defines recurring guardrails

Do not carry forward stale assumptions from earlier phases once these files have been reset.

---

## Product Context

Decision Intelligence Copilot is a lightweight agentic data application for local tabular data.

Its job is to:
- ingest a local CSV,
- establish an explicit analytical workspace,
- support a persistent multi-turn conversation over that workspace,
- route the first user turn to the right specialist,
- let the active specialist continue across later turns by default,
- let the active specialist use bounded deterministic tools and respond conversationally,
- preserve traceable transformations and evidence,
- support explicit handoffs,
- support selective late-stage critique when it materially changes the answer,
- and generate a report on demand rather than automatically.

The intended differentiators are:
- specialist ownership,
- explicit handoffs,
- DuckDB-backed querying,
- deterministic evidence artifacts,
- conversational analytical continuity,
- selective critique,
- and a strong analytical workspace rather than a thin chat transcript.

---

## Top-Level Build Philosophy

### 1. MVP First
Keep the project narrow and local-first.

Prioritize:
- a working workspace-centered runtime
- small composable tools
- specialist ownership
- explicit handoffs
- DuckDB-backed analysis
- deterministic evidence
- selective critique when relevant
- on-demand report generation
- demo quality

Do not prioritize:
- platform breadth
- connector ecosystems
- enterprise infrastructure
- arbitrary autonomous behavior
- graph topology complexity

### 2. Preserve The Foundation Phase
The earlier phase already proved:
- CSV upload and local execution
- schema/profile generation
- deterministic tools
- evidence and chart generation
- a hero flow

Preserve useful modules where they still fit.
Refactor around them rather than restarting casually.

### 3. Broad Specialist Agents Are Intentional
For v1, the agent set should remain:
- Router Agent
- Data Engineering / Transformation Agent
- Analysis Agent
- Critic Agent
- report generation as an on-demand capability rather than a default endpoint

Do not create micro-agents unless a clear product problem requires them.

### 4. Workspace Matters More Than Stage State
The product is not preserving workflow stages for their own sake.
It is preserving analytical context and artifacts.

Optimize for:
- source dataset tracking
- working dataset tracking
- transformations
- SQL traces
- evidence
- findings
- critique
- handoffs
- report artifacts

### 5. Deterministic Evidence Remains Core
Do not replace real calculations with prompt output.

DuckDB, Pandas, and deterministic tools should remain the source of truth for:
- transformations
- queries
- comparisons
- evidence
- chart data

### 6. Keep The Runtime Bounded
The runtime should remain:
- sequential
- bounded
- inspectable
- local-first

There is no parallel execution, no fan-out/fan-in, and no open-ended autonomous swarm behavior.

---

## Agent Ownership Rules

### Router Scope
The router is responsible for the first assignment only.

The router:
- receives the first user request in dataset context
- chooses the first specialist
- may be revisited only if another agent explicitly hands work back

The router should not micromanage every step.
The currently active specialist remains the owner across user turns until it explicitly hands off or the task ends.
Later user turns should go directly to the current active specialist by default.

### Transformation Agent Scope
The Data Engineering / Transformation Agent is a real owner, not a pre-processing wrapper.

It should own:
- schema understanding
- data readiness
- transformation operations
- working-data creation
- handoff to analysis when the task becomes analytical interpretation rather than transformation

### Analysis Agent Scope
The Analysis Agent is a real owner.

It should:
- inspect the current workspace
- decide which analytical tool to call next
- use DuckDB and deterministic tools
- produce evidence
- reply conversationally each turn
- generate a report only when the user explicitly asks for one
- continue, hand off, or stop

### Critic Scope
The critic is a planned selective late-stage reviewer, not yet a central live part of the main turn loop.

Do not design the critic as an always-on challenger or a perpetual second voice.
The critic may either qualify the answer directly or issue one bounded reconsideration request with specific concerns.
After that reconsideration, the system must either finalize or fail clearly.

## Conversation Rules

### The Product Is Chat-First
Each user message should produce a conversational specialist response and may also update structured workspace artifacts.

### Do Not Auto-Finalize Every Turn
A normal analytical turn should not assume it must produce a final brief or complete the entire task.

### Reports Are On Demand
Generate report artifacts only when the user explicitly asks for a report, summary brief, or equivalent output.

---

## Tool Design Rules

### Prefer Small Composable Tools
Tools should be narrow and legible.

Good examples:
- inspect schema
- inspect dataset profile
- identify likely time column
- identify likely metrics
- identify likely dimensions
- run DuckDB SQL
- filter rows
- rename column
- cast type
- fill or drop nulls
- create derived column
- summarize column types
- summarize missingness
- group and aggregate
- summarize distributions
- compare subsets
- prepare chart payload
- package evidence
- summarize workspace findings
- build final report artifact

### Avoid Giant Workflow Tools
Do not build tools like:
- “run the whole analysis”
- “diagnose everything”
- “apply complete transformation pipeline”

Those hide ownership and reduce agent usefulness.

### Agents Choose Tools
The active agent should decide which tool to call next based on workspace state and the current task.
Do not hardcode full analytical paths unless a milestone explicitly requires it.

### Tool Use Should Preserve Conversation Continuity
Tools may update the workspace without ending the task.
Do not assume tool use should collapse into a one-shot run.

### Agents Should Consume Summarized Workspace Context
The structured workspace should remain complete in system state, but prompts should use a bounded summarized view of the relevant workspace context for the current turn.
Do not dump the entire raw workspace into every prompt.

---

## Data Rules

### Source Dataset Must Remain Immutable
The uploaded CSV is the source dataset.
Do not overwrite it by default.

### Use Working Dataset Versions
Transformations should apply to a working dataset representation in the workspace.

### Record Transformation History
If the working dataset changes, record:
- what changed
- why
- by which agent
- and in what order

### Destructive Operations Need Guardrails
Potentially destructive changes such as dropping rows or columns, overwriting values, or irreversible casts should be treated as guarded operations.
Do not silently make destructive changes the default behavior.

### Pending Confirmation Is First-Class State
Guarded transformations should preserve explicit pending confirmation state until the user approves or denies the change in a later turn.

---

## DuckDB And Pandas Rules

### DuckDB Is The Primary Query Substrate
Treat DuckDB as the main engine for local structured analysis.

Use it for:
- SQL querying
- working-table creation
- filtered and aggregated analysis
- transformation operations where SQL is the clearer representation

### Pandas Is Supporting Infrastructure
Use Pandas for:
- schema/profile helpers
- dataframe shaping where convenient
- chart preparation
- evidence packaging
- auxiliary dataset work

Do not frame the architecture as Pandas-only anymore.

---

## Orchestration Rules

### Do Not Overbuild Runtime Structure
Do not make runtime topology the main design object.

If agent/tool/handoff behavior can solve the problem directly, prefer that over adding orchestration layers.

### Workspace Is Mandatory
This product needs explicit structured workspace state.

Conversation memory alone is not enough because:
- agents must collaborate over real data artifacts,
- evidence must be reusable,
- transformations must be traceable,
- and the UI must render structured outputs.

### Handoffs Must Be Explicit
Every handoff should preserve:
- `from_agent`
- `to_agent`
- `reason`
- payload/context
- evidence references where relevant
- turn index or timestamp if useful

### Keep Ownership Meaningful
Only hand off when the next owner is genuinely clearer.
Do not add handoffs for theater.
Prefer a direct specialist-to-specialist handoff over routing back through the router unless re-coordination is genuinely needed.

---

## Validation Rules

### Validate After Every Milestone
After implementing a milestone:
- run the relevant tests or checks,
- fix failures before moving on,
- confirm the app still behaves coherently.

### Prefer Real Validation
Where possible, validate with:
- tests
- compile checks
- import checks
- app startup checks
- hero walkthroughs

### Validate The Workspace, Not Just Chat Output
Tests should prove that:
- workspace state is correct
- transformations are traceable
- queries are logged
- evidence persists
- handoffs are logged
- source data stays immutable

Do not over-index on exact LLM wording.

---

## What Not To Do

Unless explicitly requested, do not:
- build platform infrastructure
- add auth
- add cloud deployment
- add Docker for completeness
- add connector sprawl
- add RAG
- add vector databases
- add sandboxed arbitrary code execution
- build a full DB-GPT clone
- replace deterministic analytics with free-form LLM behavior
- optimize for scale over clarity
- implement future milestones early

---

## Preferred Working Style

When asked to perform work:
1. read the relevant docs first
2. identify what from the foundation phase should be preserved
3. implement only the requested task
4. validate immediately
5. update docs if needed
6. summarize clearly

When uncertain, prefer:
- smaller scope
- simpler runtime behavior
- explicit workspace structure
- small composable tools
- deterministic evidence
- maintainability

---

## Success Standard

A good result in this repository is not “most features added.”
A good result is:

- the app works,
- the workspace is understandable,
- specialist ownership is real,
- transformations and evidence are grounded,
- handoffs are explicit,
- critique is useful and bounded,
- the repo remains easy to iterate on,
- and the project feels like a strong local-first agentic BI copilot rather than a generic CSV chatbot or a platform clone.

Codex should optimize for that standard.
