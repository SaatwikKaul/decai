# PLAN.md

## Purpose

This plan defines the next implementation phase for Decision Intelligence Copilot after the architecture reset.

The earlier phase is treated as a completed foundation phase.
It proved:
- local-first execution
- Streamlit shell
- CSV upload
- schema/profile generation
- deterministic tabular tools
- evidence and chart generation
- a hero analysis flow

This next phase evolves that foundation into:
- a persistent chat-first workspace runtime,
- specialist-agent ownership,
- DuckDB-backed analysis,
- bounded iterative tool use,
- explicit handoffs,
- selective critique when relevant,
- and on-demand report generation.

---

## Foundation To Preserve

The following are preserved unless a milestone proves they must change:
- CSV ingestion and validation
- schema/profile generation
- deterministic tool modules
- evidence packaging and chart prep helpers
- local Streamlit app shell
- hero dataset and hero question
- thin model adapter boundary

Rule:
- preserve the foundation where useful, but stop preserving stale architectural layers that no longer match the new design.

---

## New Architectural Direction

This phase is centered on:
- Router Agent for initial assignment only
- Data Engineering / Transformation Agent
- Analysis Agent
- Critic Agent
- on-demand report generation inside the Analysis Agent for now
- explicit analysis workspace state
- DuckDB as the primary query substrate
- deterministic tools underneath all agent work
- explicit handoffs
- active specialist persistence across user turns
- persistent chat history
- one bounded runtime turn per user message
- conversational approval for guarded transformations
- bounded sequential execution

This phase is not centered on:
- rigid workflow stages
- giant pre-baked workflow tools
- manual graph topology
- parallelism
- platform breadth

---

## MVP Boundaries

- one uploaded CSV at a time
- one local user session
- local-first execution
- Streamlit UI
- DuckDB-backed local analysis
- Pandas as supporting infrastructure
- bounded specialist-agent runtime
- explicit workspace state
- explicit handoffs
- selective critique when relevant
- on-demand report generation

Still out of scope:
- connector sprawl
- cloud deployment
- warehouse integrations
- sandboxed arbitrary code execution
- RAG
- auth
- Docker requirement
- enterprise infrastructure
- parallel execution
- open-ended autonomy

---

## Planning Principles

- preserve useful foundations from the earlier phase
- center the architecture on the workspace, not stage state
- prefer small composable tools over oversized workflow tools
- let active specialists decide the next tool call
- keep handoffs explicit
- keep execution sequential and bounded
- keep the app runnable after every milestone
- preserve the hero walkthrough as the main benchmark

---

## Hero Demo Target

The canonical walkthrough remains:

> “Why did profit decline last quarter, what are the main drivers, and where should we investigate first?”

The new target behavior is:
1. user uploads a CSV
2. workspace is initialized from the immutable source dataset
3. the first user turn goes to the router
4. the router assigns the first specialist
5. the active specialist remains the owner across turns until explicit handoff or task completion
6. each user message triggers one bounded runtime turn
7. active specialist uses bounded tools over the workspace and responds conversationally
8. evidence artifacts accumulate in the workspace
9. guarded transformations require conversational approval
10. critique appears only when it materially improves the answer
11. report generation happens only when requested

---

## Milestone Rules

- each milestone must leave the app runnable
- each milestone must preserve the deterministic evidence foundation unless the milestone explicitly changes it
- do not implement future infrastructure early
- validation is required at the end of each milestone
- if runtime structure becomes more complex than the analytical behavior it supports, the design is drifting

---

## Milestone 0: Architecture Reset And Foundation Mapping

### Objective
Establish the new source-of-truth architecture and map what the earlier phase still contributes.

### Scope
- doc rewrite
- preserved-foundation mapping
- stale-worldview cleanup plan

### Concrete Implementation Tasks
- rewrite the core markdown files
- mark preserved foundations vs obsolete architecture layers
- confirm the hero dataset and hero question remain the benchmark
- identify which old staged/workflow artifacts should be removed or replaced

### Acceptance Criteria
- the docs read like one coherent new phase
- the preserved foundation is explicit
- stale architectural assumptions are no longer the source of truth

### Validation
- doc consistency review
- branch-level review before coding against the new docs

---

## Milestone 1: Establish The Workspace-Centered Runtime

### Objective
Replace stage-centric runtime assumptions with an explicit analysis workspace.

### Scope
- workspace state models
- source dataset identity
- working dataset identity/version
- transformation history
- query trace area
- evidence/work-product storage
- handoff history
- persisted active-owner continuity across turns

### Concrete Implementation Tasks
- define the workspace model
- separate immutable source dataset from mutable working dataset representation
- preserve schema/profile data in the workspace
- store evidence, chart artifacts, findings, critique, and report artifacts in workspace state
- preserve active-owner continuity across user turns using persisted runtime state or a checkpointer where appropriate
- remove obsolete stage-oriented runtime state where it no longer helps

### Acceptance Criteria
- the runtime centers on workspace state rather than workflow stages
- source and working dataset roles are explicit
- evidence and handoffs are preserved in the workspace
- active ownership persists across turns until explicit handoff or task completion

### Validation
- workspace state tests
- session persistence tests
- active-owner persistence tests
- hero-flow regression smoke test

---

## Milestone 2: Refactor Into A Persistent Chat Workspace

### Objective
Turn the product into a persistent multi-turn conversation over one workspace instead of a one-shot analysis run.

### Scope
- chat history
- per-turn runtime behavior
- conversational specialist responses
- active-owner visibility
- side-panel workspace continuity

### Concrete Implementation Tasks
- replace the one-shot run model with one bounded runtime turn per user message
- preserve conversation history in workspace/session state
- send the first user turn to the router and later turns directly to the current active specialist by default
- make specialists respond conversationally while still updating structured workspace artifacts
- keep side panels for schema, SQL traces, evidence, and handoffs

### Acceptance Criteria
- the UI is chat-first
- later user turns go directly to the current active specialist unless a handoff changes ownership
- a normal turn no longer assumes final synthesis or report generation

### Validation
- chat-history persistence tests
- active-owner continuity tests
- per-turn assistant-response tests
- manual multi-turn walkthrough

---

## Milestone 3: Introduce DuckDB As The Primary Query Substrate

### Objective
Make DuckDB the main local analysis engine.

### Scope
- DuckDB setup
- local table loading from CSV
- working-table operations
- SQL query execution tools

### Concrete Implementation Tasks
- add DuckDB-backed dataset loading into the workspace
- create tools for SQL execution and result capture
- record executed SQL queries in the workspace
- keep Pandas available where it is the better supporting tool

### Acceptance Criteria
- the project is no longer documented or implemented as Pandas-only
- local SQL queries can run over the working dataset
- SQL traces are visible in the workspace

### Validation
- DuckDB tool tests
- working-table tests
- hero-flow SQL-backed smoke test

---

## Milestone 4: Introduce The Data Engineering / Transformation Agent

### Objective
Add a true transformation-focused specialist that owns schema understanding and working-data preparation.

### Scope
- Data Engineering / Transformation Agent
- schema/context tools
- transformation tools
- working dataset updates

### Concrete Implementation Tasks
- give the transformation agent access to schema/profile tools
- add tools for rename, cast, fill/drop nulls, derived columns, and working-table updates
- record transformations in the workspace
- teach the transformation agent to hand off when the task becomes analytical interpretation rather than transformation

### Acceptance Criteria
- the transformation agent owns real transformation work
- the workspace records transformation history
- the original uploaded CSV remains unchanged

### Validation
- transformation-tool unit tests
- immutability tests
- working-version tests

---

## Milestone 5: Add Conversational Guardrails For Destructive Transformations

### Objective
Require explicit conversational approval before material working-dataset changes are applied.

### Scope
- pending confirmation state
- approval / denial turns
- destructive-operation tracking

### Concrete Implementation Tasks
- detect guarded transformations
- store pending confirmation state in the workspace
- let a later user turn approve or deny the action
- apply the transformation only after approval
- record the outcome in transformation history

### Acceptance Criteria
- destructive operations are not silently applied by default
- approval and denial both preserve inspectable state
- the conversation remains coherent after confirmation resolution

### Validation
- destructive-operation tests
- confirmation-flow tests
- working-dataset-version tests

---

## Milestone 6: Introduce The Analysis Agent With Bounded Iterative Tool Use

### Objective
Replace pre-baked analysis flow assumptions with bounded agent-controlled tool iteration.

### Scope
- Analysis Agent
- analytical tool selection
- bounded iterative tool use
- evidence generation from small tools

### Concrete Implementation Tasks
- give the Analysis Agent access to small analytical tools
- let the agent inspect workspace state before choosing tools
- support repeated tool use within explicit limits
- store tool traces, findings, and evidence in the workspace

### Acceptance Criteria
- the Analysis Agent chooses tools iteratively instead of relying on one oversized workflow tool
- evidence accumulates as structured workspace artifacts
- boundedness remains explicit

### Validation
- iterative-tool-use tests
- bounded-runtime tests
- hero-flow walkthrough

---

## Milestone 7: Add Explicit Specialist Handoffs

### Objective
Make ownership changes explicit, inspectable, and grounded in real task boundaries.

### Scope
- specialist-to-specialist handoffs
- handoff records
- handoff display in the UI

### Concrete Implementation Tasks
- define the handoff record shape
- implement direct specialist-to-specialist handoffs
- preserve handoff payloads and evidence references
- align runtime behavior with Swarm-style explicit handoff tools and persisted active-owner continuity
- surface handoff history in the UI

### Acceptance Criteria
- ownership changes are explicit
- handoff records preserve structured metadata
- the router is not needed for every transition
- multi-turn continuity follows persisted active-owner runtime state rather than router re-assignment on every turn

### Validation
- handoff logging tests
- active-owner persistence tests
- handoff visibility checks

---

## Milestone 8: Add Selective Critique

### Objective
Introduce bounded late-stage review that can challenge weak conclusions when it materially changes the answer.

### Scope
- Critic Agent
- critique artifact structure
- bounded reconsideration behavior

### Concrete Implementation Tasks
- define when critique should appear instead of invoking it automatically every turn
- route the current answer and evidence to the critic only when it materially changes the result
- generate caveats, confidence notes, and critique findings
- support at most one bounded reconsideration request with specific concerns rather than endless debate

### Acceptance Criteria
- critique is separate from primary findings
- the critic can qualify or weaken weak conclusions
- critique remains bounded
- after one reconsideration, the system must either finalize or fail clearly

### Validation
- critic artifact tests
- confidence and caveat tests
- hero-flow review checks

---

## Milestone 9: Add On-Demand Reporting And Export

### Objective
Turn grounded workspace artifacts into a decision-ready output when the user explicitly asks for one.

### Scope
- on-demand report synthesis
- markdown/HTML generation
- export hooks

### Concrete Implementation Tasks
- build an on-demand synthesis step or tool that consumes workspace artifacts
- generate final markdown and/or HTML
- display the final brief in the UI
- support local export

### Acceptance Criteria
- the app produces a strong report only when requested
- the brief includes evidence and critique
- export works locally

### Validation
- report-structure tests
- export tests
- final-output manual review

---

## Milestone 10: Demo Hardening And Cleanup

### Objective
Make the new architecture reliable, explainable, and clean enough for repeated walkthroughs.

### Scope
- hero-path hardening
- stale-layer cleanup
- error-state clarity
- doc alignment

### Concrete Implementation Tasks
- remove stale workflow-centric remnants
- tighten failure handling for unsupported requests
- improve workspace and handoff visibility
- align docs and runtime behavior

### Acceptance Criteria
- the canonical walkthrough is reliable
- stale architectural residue is reduced
- the repo feels coherent in the new phase

### Validation
- full test suite
- compile checks
- clean app startup
- complete hero demo walkthrough

---

## MVP Exit Criteria

The next-phase MVP is complete when all of the following are true:

- a user can upload a CSV and initialize a workspace
- a user can continue the same analytical session across turns
- source and working dataset roles are explicit
- DuckDB backs the main analytical query path
- the first user turn goes through the router and later turns go directly to the current specialist by default
- the transformation agent owns real transformation work
- destructive working-dataset changes require conversational approval
- the Analysis Agent uses bounded iterative tools
- handoffs between specialists are explicit
- specialists respond conversationally while updating workspace artifacts
- critique is defined as a selective planned capability rather than an always-on default phase
- report generation is available on demand
- the source dataset remains immutable
- the app remains local-first, sequential, and inspectable

---

## Explicitly Deferred Until After This MVP

- connector ecosystems
- warehouse integrations
- sandboxed arbitrary code execution
- RAG or knowledge-base layers
- auth and multi-user architecture
- cloud deployment and platform infrastructure
- enterprise data features
- parallel execution
- open-ended autonomy
- DB-GPT platform breadth

---

## Summary

This plan treats the reset as the next intentional phase of the same project.

The next implementation phase is about:
- centering the app on an explicit workspace conversation,
- introducing DuckDB-backed structured analysis,
- giving real ownership to transformation and analysis specialists,
- making tools small and composable,
- keeping handoffs explicit,
- adding guarded multi-turn behavior,
- and supporting critique and reporting only when they materially fit the conversation.
