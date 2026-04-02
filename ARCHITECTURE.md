# ARCHITECTURE.md

## 1. Purpose

This document defines the target architecture for the next phase of Decision Intelligence Copilot.

This is not a new repository.
It is the same project continuing on a new branch and a new architectural phase.

The earlier foundation phase proved that the project could:
- run locally,
- ingest CSVs,
- generate schema and profile data,
- use deterministic tabular tools,
- render evidence and charts,
- and complete a first analysis walkthrough.

This next phase resets the architectural center.
The product is no longer organized around staged workflows or graph topology.
It is organized around:
- an explicit analysis workspace,
- specialist-agent ownership,
- bounded iterative tool use,
- DuckDB as the primary local query substrate,
- deterministic tools underneath analytical work,
- explicit handoffs,
- selective critique when it materially changes the answer,
- and on-demand report generation from grounded artifacts.

---

## 2. Architectural Principles

### 2.1 Local-First
The product must run locally with minimal setup and no platform infrastructure.

### 2.2 Preserve The Foundation Phase
Useful work from the earlier phase should be preserved where it still helps:
- Streamlit shell
- CSV ingestion and validation
- schema/profile logic
- evidence and chart packaging
- deterministic Pandas helpers
- hero dataset and hero question

### 2.3 Workspace-Centered, Not Stage-Centered
The main state object is an analytical workspace, not a workflow-stage machine.

The workspace exists to preserve:
- source data identity,
- working data state,
- transformations,
- queries,
- evidence,
- findings,
- critique,
- handoffs,
- and report artifacts.

### 2.4 Broad Specialist Agents
The MVP agent set should stay small:
- Router Agent
- Data Engineering / Transformation Agent
- Analysis Agent
- Critic Agent
- on-demand report generation capability

### 2.5 Initial Routing, Then Specialist Ownership
The router makes the first assignment only.
After that, the active specialist owns the task until it continues, hands off, or stops.
The currently active specialist remains the owner across user turns until it explicitly hands off or the task ends.

### 2.6 Handoff-Based Movement
Ownership changes happen through explicit handoffs.
Handoffs are product-visible artifacts, not hidden runtime details.

### 2.7 Bounded Sequential Execution
Only one agent is active at a time.
There is:
- no parallel execution,
- no concurrent branches,
- no fan-out / fan-in,
- no uncontrolled loops.

### 2.8 Deterministic Execution Backbone
LLMs decide what to do and synthesize what happened.
DuckDB, Pandas, and deterministic tools remain the source of truth for actual analytical work.

### 2.9 DuckDB First For Structured Analysis
DuckDB should be the primary local query substrate.
Pandas remains a supporting layer for shaping, chart preparation, and evidence packaging.

---

## 3. High-Level System Shape

The MVP consists of one local application with these major layers:

1. Streamlit UI
2. App controller
3. Agent runtime
4. Specialist agents
5. Analysis workspace
6. Deterministic tool layer
7. selective critique and on-demand reporting

High-level runtime shape:

User -> Streamlit UI -> App Controller -> Workspace Initialization -> First Turn To Router -> Current Specialist Owns Later Turns -> Deterministic Tools Over Workspace -> Continue / Handoff / Ask For Confirmation / Reply -> Optional Critique -> On-Demand Report -> UI / Export

This remains one local application, not a distributed system.

---

## 4. Technology Direction

### Core Stack
- Python 3.11+
- Streamlit
- DuckDB
- Pandas
- Pydantic
- LangChain-style agent patterns
- lightweight handoff/runtime support where useful
- thin model adapter boundary

### Persistence
- Streamlit session state first
- local files for exports
- lightweight local snapshots only if clearly needed later

No Postgres, Redis, queues, connector platforms, or enterprise deployment layers are required.

---

## 5. System Layers

## 5.1 UI Layer

### Responsibility
The UI should expose the current analytical task clearly without becoming a workflow-debug console.

It should support:
- CSV upload
- persistent chat history
- per-turn chat input
- conversational specialist responses
- schema/profile display
- current active owner
- handoff display
- evidence tables
- charts
- critique output when relevant
- on-demand report output
- local export

### Design Principle
The UI should show enough workspace and ownership information for a user to trust what happened.

Likely modules:
- `app.py`
- `src/app/`

---

## 5.2 App Controller Layer

### Responsibility
The controller coordinates:
- input capture,
- persistent chat history,
- session state lifecycle,
- workspace persistence across reruns,
- per-turn runtime invocation,
- export actions,
- and user confirmations when required.

### Design Principle
The controller stays thin.
It should not contain analytical logic or specialist decision logic.

Likely module:
- `src/app/controller.py`

---

## 5.3 Agent Runtime Layer

### Responsibility
The runtime provides:
- one active agent at a time,
- one bounded runtime turn per user message,
- bounded tool-call execution,
- explicit handoff handling,
- active-owner persistence across turns,
- runtime logs,
- and clean stop conditions.

### Design Principle
The runtime should be lightweight.
The design center is agent/tool/handoff behavior over the workspace, not graph topology.

The runtime should align with a LangGraph Swarm-style handoff model:
- the current active specialist remains active across user turns,
- ownership changes happen through explicit handoff tools,
- and persisted runtime state or a checkpointer preserves multi-turn continuity.

The runtime should not treat each user message as a fresh one-shot analytical run.
It should treat each message as the next bounded turn in the same workspace conversation.

The runtime may use LangChain or lightweight LangGraph-style support where useful, but the MVP should not become a graph-engineering project.

Likely modules:
- `src/swarm/`
- `src/prompts/`

---

## 5.4 Agent Layer

The agent set should remain broad and small.

## 5.4.1 Router Agent

### Responsibility
- inspect the initial user request in dataset context,
- choose the first owning specialist,
- and hand off ownership.

### Notes
The router is not the continuous controller.
It is the initial assignment point and an optional re-coordination point if another agent explicitly hands work back.

## 5.4.2 Data Engineering / Transformation Agent

### Responsibility
- understand schema and profile,
- validate data readiness,
- decide whether transformations are needed,
- apply bounded transformations to the working dataset,
- and pass relevant context forward.

### Typical Work
- inspect schema
- inspect dataset profile
- identify likely time fields
- identify likely metrics and dimensions
- rename columns
- cast types
- fill or drop nulls
- create derived columns
- filter rows when justified
- create or update working tables

### Ownership Rule
If the task is now analytical interpretation rather than transformation, this agent should hand off directly to the Analysis Agent.

If the user requests a destructive or material working-dataset change, this agent should ask for conversational confirmation before applying it.

## 5.4.3 Analysis Agent

### Responsibility
- operate over the current working dataset,
- choose analytical tools,
- run DuckDB queries,
- generate evidence artifacts,
- synthesize grounded findings,
- generate a report when explicitly requested,
- decide whether to continue, hand off, or stop.

### Typical Work
- inspect workspace schema/profile context
- run DuckDB SQL
- preview rows
- group and aggregate
- summarize numeric distributions
- summarize grouping breakdowns
- prepare chart payloads
- package evidence
- summarize findings from structured outputs

## 5.4.4 Critic Agent

### Responsibility
- perform bounded late-stage review when it materially changes the answer,
- challenge weak conclusions,
- call out evidence gaps,
- qualify confidence,
- and request reconsideration when necessary.

### Constraint
The critic is planned, but not yet a central live step in the current runtime.
When introduced, it should enter selectively, stay bounded, and never create endless internal debate.

## 5.4.5 Final Synthesis Step

### Responsibility
Final synthesis turns structured workspace artifacts into a decision-ready brief when the user explicitly asks for one.

It should:
- consume findings, evidence, handoffs, and critique,
- use the LLM for synthesis and writing where appropriate,
- produce markdown and/or HTML for display and export.

### Note
In the current implementation direction, report generation is an on-demand tool inside the Analysis Agent rather than a separate always-running report agent.

---

## 5.5 Analysis Workspace

The workspace is the central state object of the product.
It preserves analytical context across turns and across ownership changes.

### Workspace Sections

#### Dataset Identity
- source dataset path or identity
- source dataset metadata
- uploaded file name

#### Conversation
- chat history
- latest user turn
- latest assistant turn

#### Source Dataset
- immutable raw uploaded dataset

#### Working Dataset
- current working table or dataset version
- working dataset metadata
- current active table name or version identifier

#### Schema And Profile
- schema summary
- dataset profile
- discovered dimensions
- discovered metrics
- discovered time fields
- data quality issues

#### Transformations
- transformation history
- transformation rationale
- transformation agent ownership records
- destructive-operation confirmation state when relevant

#### Query And Tool Trace
- executed SQL queries
- tool traces
- tool results metadata

#### Analytical Artifacts
- evidence tables
- chart artifacts
- findings
- open questions when relevant

#### Coordination Artifacts
- active agent
- handoff history
- handoff payloads
- runtime log
- turn count
- pending confirmation state when relevant

#### Review And Reporting
- critique notes
- confidence notes
- report draft
- final brief artifact references

### Why Explicit Workspace State Is Required
Light conversational memory alone is not enough for this product.

The workspace is required because:
- agents must collaborate over real data artifacts,
- transformations must be traceable,
- evidence must persist across turns,
- handoffs must carry inspectable context,
- and the UI must display structured outputs, not just chat text.

### Summarized Workspace View
The full workspace should exist in structured state, but agents should generally consume a bounded summarized view of the relevant workspace state for the current turn.

That summarized view should emphasize:
- current owner
- source and working dataset identity
- schema/profile highlights
- recent transformations
- recent SQL or tool traces
- current findings
- outstanding questions
- recent handoffs

Do not dump the full raw workspace into every prompt.

---

## 5.6 Deterministic Tool Layer

### Responsibility
The tool layer is the execution backbone of the product.

It should own:
- CSV loading
- schema/profile generation
- dataset inspection
- transformation operations
- DuckDB query execution
- comparison logic
- ranking logic
- chart preparation
- evidence packaging
- report artifact assembly helpers

### Tool Granularity
Prefer small composable tools, for example:
- inspect schema
- inspect dataset profile
- identify likely time column
- identify likely metrics
- identify likely dimensions
- run DuckDB SQL query
- filter rows
- rename column
- cast column type
- fill or drop nulls
- create derived column
- preview rows
- group and aggregate
- summarize numeric distributions
- summarize grouping breakdowns
- prepare chart payload
- package evidence artifact
- summarize workspace findings
- build final report artifact

Avoid oversized tools such as:
- run entire analysis workflow
- diagnose everything in one tool
- one-click opaque transformation pipeline

---

## 5.7 DuckDB And Pandas Responsibilities

### DuckDB
DuckDB is the primary local query substrate.

Use DuckDB for:
- SQL-style querying
- working-table creation
- filtered and aggregated analysis
- structured local transformations where SQL is the clearest representation

### Pandas
Pandas remains useful as support infrastructure.

Use Pandas for:
- schema/profile helpers where convenient
- dataframe shaping
- chart preparation
- evidence packaging
- auxiliary transformations when SQL is not the clearest path

The architecture should no longer be documented as Pandas-only.

---

## 6. Source Dataset And Transformation Model

### 6.1 Immutable Source Dataset
The uploaded CSV is the source dataset.
It should remain immutable by default.

Agents should not overwrite the original CSV during normal operation.

### 6.2 Working Dataset Versions
Transformations should apply to a working dataset representation in the workspace.

The system should maintain:
- the current active working dataset or table,
- a version or identity for that working state,
- and a transformation history.

### 6.3 Transformation Log
Whenever the working dataset changes, the system should record:
- what changed,
- why,
- which agent made the change,
- and what dataset version resulted.

### 6.4 Destructive Transformations
Potentially destructive operations such as:
- dropping rows,
- dropping columns,
- overwriting values,
- irreversible type coercions,
- or heavy filtering

should be treated as guarded operations.

The architecture should assume that the system may ask the user for confirmation before applying them.
This is a design requirement even if not fully implemented in the first milestone.

### 6.5 Destructive-Operation Policy

| Policy | Examples | Default Behavior |
| --- | --- | --- |
| Safe by default | rename column, add derived column, non-lossy normalization or standardization, reversible metadata-like cleanup where appropriate | may apply directly and record the change in transformation history |
| Require confirmation | drop rows, drop columns, overwrite values, irreversible type coercions, heavy filtering that materially changes the working dataset | require explicit confirmation before applying |

---

## 7. Handoff Behavior

### 7.1 Ownership Model
The currently active specialist owns the task.

The active specialist may:
- continue its own bounded work,
- hand off directly to another specialist if the next owner is clear,
- or stop when the task is sufficiently complete.

That ownership persists across user turns until an explicit handoff or task completion occurs.

### 7.2 Handoff Record
Every handoff should preserve structured information such as:
- `from_agent`
- `to_agent`
- `reason`
- payload or passed context
- evidence references where relevant
- timestamp or turn index if useful

### 7.3 Handoff Principle
Handoffs must be meaningful.
They should reflect a real ownership change, not theatrical orchestration.

The runtime should not simulate ownership changes through router micromanagement when a direct specialist-to-specialist handoff is the clearer model.

---

## 8. Multi-Turn Runtime Model

Each user message should trigger one bounded runtime turn.

The intended turn model is:
1. user uploads a dataset once
2. workspace initializes once
3. first user turn goes to the Router Agent
4. the router assigns the first specialist
5. later user turns go directly to the current active specialist by default
6. the active specialist may use tools, update the workspace, reply conversationally, hand off, or stop
7. the UI continues to display both the chat transcript and structured workspace artifacts

The runtime should not attempt to force every turn into task completion, critique, or report generation.

## 9. Guarded Transformation Flow

Material working-dataset changes should use a conversational approval flow.

The intended behavior is:
1. the responsible specialist identifies a destructive or material transformation
2. the system stores a pending confirmation object in the workspace
3. the user approves or denies the action in a later conversational turn
4. only then is the working dataset updated

This keeps the source dataset immutable and makes material working-table changes inspectable.

---

## 10. Runtime Flow

The intended runtime flow is:

1. user uploads a CSV
2. the app initializes the workspace from the immutable source dataset
3. schema and profile context are established
4. the first user message goes to the Router Agent
5. the Router Agent chooses the first specialist
6. the current specialist remains the owner across later user turns until explicit handoff or task completion
7. each user message triggers one bounded runtime turn
8. tool outputs update the workspace
9. the active specialist replies conversationally and decides whether to continue, hand off, or stop
10. critique may appear selectively when it materially changes the answer
11. report generation occurs only when the user explicitly requests it

This is sequential and bounded.
It is not a parallel workflow engine.

---

## 11. Boundedness

The runtime should enforce explicit limits such as:
- max reasoning turns
- max tool calls
- stop when enough evidence exists for a supported answer
- fail clearly on unsupported requests
- bounded critic behavior

The architecture should not support open-ended loops.

For critique specifically:
- the critic is planned as a selective late-stage capability,
- it may qualify the answer directly, or
- issue one bounded reconsideration request with specific concerns,
- after which the system must either finalize or fail clearly.

---

## 12. Non-Goals

The architecture does not need to support:
- warehouse or database connector sprawl
- sandboxed arbitrary code execution
- RAG or knowledge-base layers
- enterprise deployment infrastructure
- platform-scale skill systems
- Docker requirements
- cloud services
- parallel execution
- open-ended autonomous swarm behavior
- DB-GPT platform breadth

If a proposed architectural change assumes those things, it is outside MVP scope.

---

## 13. Summary

Decision Intelligence Copilot is now a local-first, bounded, chat-first analytical workspace for tabular data.

The architectural center is:
- explicit workspace state,
- persistent conversation over that workspace,
- specialist ownership,
- DuckDB-backed querying,
- deterministic tools,
- explicit handoffs,
- selective critique when it matters,
- and on-demand report generation from grounded artifacts.

That is the source of truth for this phase.
