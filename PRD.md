# PRD.md

## Project Title
Decision Intelligence Copilot

## One-Line Summary
A local-first, chat-first analytical workspace for tabular datasets that uses specialist-agent ownership, DuckDB-backed querying, deterministic tools, explicit handoffs, and grounded evidence artifacts to help users investigate data iteratively and generate reports on demand.

---

## 1. Product Overview

Decision Intelligence Copilot is a local-first analytical workspace for tabular data.

The project is entering a new phase.
The earlier foundation phase proved that the repo could:
- run locally,
- upload and validate CSVs,
- generate schema and profile information,
- use deterministic Pandas-based tools,
- produce evidence tables and charts,
- and complete a first hero walkthrough.

That foundation remains valuable.
The architecture now evolves away from staged workflow thinking and toward a bounded specialist-agent workspace model.

The product should now be framed as:
- a local-first tabular-data copilot,
- a small set of broad specialist agents,
- explicit handoff-based ownership,
- bounded iterative tool use,
- an explicit analysis workspace,
- DuckDB as the primary local query substrate,
- deterministic tools as the execution backbone,
- and on-demand reporting from grounded artifacts.

It should not be framed as:
- a rigid staged workflow,
- a manual graph-engineering exercise,
- a parallel agent system,
- a swarm for its own sake,
- a DB-GPT platform clone,
- or an unconstrained autonomous analyst.

At the user level, the experience should be:
1. upload a CSV once,
2. initialize the workspace once,
3. start a persistent conversation about the dataset,
4. let the Router Agent choose the initial specialist,
5. let the active specialist remain the owner across turns until handoff or task end,
6. let the active specialist use bounded tools over the current workspace and reply conversationally,
7. inspect evolving findings, SQL traces, transformations, and evidence artifacts,
8. approve guarded transformations when needed,
9. request a report only when desired.

---

## 2. Problem Statement

Most AI analytics products fail in one of two ways.

### 2.1 Thin Data Chat
They:
- accept a question,
- generate plausible prose,
- but do weak evidence work,
- hide transformations and queries,
- and do not preserve analytical context clearly across turns.

### 2.2 Heavy Data Platforms
They:
- assume warehouses, connectors, sandboxes, and platform infrastructure,
- optimize for organizational deployment rather than a focused local experience,
- and are too broad for an MVP portfolio project.

There is room for a third category:
- local-first,
- inspectable,
- grounded in deterministic tools,
- centered on explicit analytical artifacts,
- and agentic without becoming a platform.

Decision Intelligence Copilot is intended to fill that gap.

---

## 3. Product Goal

Build an MVP data copilot that:
1. accepts one uploaded CSV and a persistent multi-turn conversation about that dataset,
2. initializes an explicit analysis workspace over that dataset,
3. routes the first user turn to the right specialist,
4. sends later user turns directly to the current active specialist by default,
5. lets the active specialist choose bounded tools iteratively and respond conversationally,
6. uses DuckDB as the main structured query substrate,
7. preserves deterministic evidence generation,
8. supports explicit specialist-to-specialist handoffs,
9. supports conversational approval for guarded transformations,
10. surfaces critique selectively when it materially changes the answer,
11. generates a grounded report only on request.

---

## 4. Target Users

### Primary Users
- hiring managers and interviewers evaluating AI, analytics, and product engineering work
- analysts, operators, researchers, and product managers exploring local tabular datasets
- builders and students learning how to design a grounded agentic data product

### Secondary Users
- founders, students, and small teams investigating local tabular data
- technically curious users who want guided analysis without a full data platform

---

## 5. Product Vision

The product should feel like:
- a local analytical teammate,
- a bounded specialist-agent system,
- an inspectable data workspace,
- a grounded investigation tool,
- not a generic CSV chatbot,
- not a notebook replacement,
- not an enterprise data platform.

The differentiators should be:
1. specialist ownership over work,
2. explicit handoffs,
3. DuckDB-backed structured analysis,
4. deterministic evidence artifacts,
5. persistent chat-based analytical continuity,
6. selective critique when it materially changes the answer,
7. on-demand report generation from grounded workspace artifacts.

---

## 6. Core Product Behaviors

### 6.1 Router For Initial Assignment Only
The Router Agent is responsible for the first ownership decision on the first user interaction.

It should:
- interpret the request in dataset context,
- determine the first owning specialist,
- and assign that specialist explicitly.

It should not:
- micromanage every subsequent step,
- sit in the middle of every transition,
- or function as the permanent control plane for the task.

### 6.2 Broad Specialist Agents
The MVP agent set should be:
- Router Agent
- Data Engineering / Transformation Agent
- Analysis Agent
- Critic Agent
- final report generation as a synthesis step or tool

These agents should stay broad.
Do not split them into many small agents early.

### 6.3 Handoff-Based Ownership
After the first router assignment, the active specialist owns the task.

The active specialist may:
- continue its own bounded work,
- hand off directly to another specialist,
- or stop when the task is sufficiently complete.

The currently active specialist remains the owner across user turns until it explicitly hands off or the task ends.

Handoffs must be explicit and inspectable.
In implementation terms, ownership continuity should follow a Swarm-style handoff runtime with persisted runtime state rather than a router that re-decides ownership on every turn.

### 6.4 Explicit Analysis Workspace
The product must preserve more than chat history.
It must preserve analytical context and artifacts.

The workspace should capture:
- source dataset identity,
- working dataset identity or version,
- conversation history,
- current active owner,
- schema summary,
- dataset profile,
- discovered dimensions, metrics, and time fields,
- transformation history,
- pending confirmation state when relevant,
- executed SQL,
- tool traces,
- evidence tables,
- chart artifacts,
- findings,
- open questions when relevant,
- critique notes,
- handoff history,
- and final report artifacts.

### 6.5 DuckDB-Backed Structured Analysis
DuckDB should be the primary local query substrate.

DuckDB is used for:
- SQL-style analysis over local data,
- working-table transformations,
- structured analytical querying,
- and reproducible local query execution.

Pandas remains useful, but as a supporting layer.

### 6.6 Deterministic Execution Backbone
Core data work should remain deterministic.

The LLM should not be the source of truth for:
- calculations,
- row-level transformations,
- aggregations,
- comparisons,
- or evidence generation.

### 6.7 Persistent Multi-Turn Conversation
Each user message should trigger one bounded runtime turn.

The first user turn goes to the Router Agent.
Later user turns go directly to the current active specialist unless an explicit handoff changes ownership.

The active specialist should:
- use tools when needed,
- update workspace artifacts,
- respond conversationally,
- and preserve continuity across turns.

### 6.8 Selective Critique
Critique remains part of the product direction, but it should appear only when it materially changes or qualifies the answer.

For the MVP:
- critique is planned as a bounded late-stage review,
- it should not act as a constant second voice,
- and it should never create repeated internal debate.

### 6.9 On-Demand Report Generation
Report generation should be user-triggered rather than automatic.

It should:
- consume current workspace artifacts,
- use an LLM for synthesis and writing where appropriate,
- and produce a markdown and/or HTML report artifact only when the user asks for one.

---

## 7. MVP Scope

### 7.1 In Scope

#### Inputs
- upload one CSV at a time
- ask a natural-language question about the dataset
- continue the task across turns

#### Agent Runtime
- initial router assignment
- specialist ownership
- active-owner persistence across user turns
- bounded iterative tool use
- explicit specialist handoffs
- sequential execution only

#### Data And Analysis
- immutable source dataset
- working dataset versions
- DuckDB-backed querying
- deterministic transformations
- evidence tables
- chart payloads
- grounded findings

#### Workspace
- conversation history
- current active owner
- schema and profile summary
- transformation history
- pending confirmation state when relevant
- query traces
- tool traces
- handoff records
- critique notes when relevant
- final report artifacts

Agents should consume a bounded summarized view of relevant workspace state rather than a full raw workspace dump on every turn.

#### Outputs
- grounded conversational response in the UI
- evidence artifacts
- selective critique output when relevant
- final markdown and/or HTML brief
- local export

### 7.2 Out Of Scope

The MVP explicitly does not include:
- warehouse or connector sprawl
- sandboxed arbitrary code execution
- RAG or knowledge-base layers
- cloud deployment
- auth
- Docker as a requirement
- Postgres, Redis, or queues
- enterprise data platform infrastructure
- parallel execution
- uncontrolled autonomous loops
- DB-GPT platform breadth

---

## 8. Hero Use Case

A user uploads a retail dataset and asks one strong demo question:

> “Why did profit decline last quarter, what are the main drivers, and where should we investigate first?”

The system should:
1. initialize the workspace from the uploaded CSV,
2. understand the schema and profile,
3. route the first turn to the right specialist,
4. let the active specialist continue across follow-up turns,
5. let the active specialist inspect the workspace and choose tools,
6. transform the working dataset when needed and ask for approval on material changes,
7. run grounded analytical queries,
8. accumulate evidence artifacts across the conversation,
9. hand off if ownership changes,
10. optionally surface critique if it materially improves the answer,
11. generate a report only when the user requests one.

This remains the canonical MVP walkthrough.

---

## 9. Functional Requirements

### FR1. Dataset Ingestion
- The system must accept one uploaded CSV.
- The system must validate that the file is readable and tabular.

### FR2. Workspace Initialization
- The system must initialize an analysis workspace for the uploaded dataset.
- The system must preserve immutable source dataset identity separately from the working dataset representation.

### FR3. Schema And Profile Understanding
- The system must generate schema and profile information.
- The system must identify likely time fields, metrics, and dimensions.

### FR4. Initial Routing
- The system must include a Router Agent that chooses the first specialist owner.

### FR5. Specialist Ownership
- The active specialist must be able to continue its own bounded work, hand off explicitly, or stop.
- The currently active specialist must remain the owner across user turns until explicit handoff or task completion.

### FR6. Conversational Runtime
- Each user message must trigger one bounded runtime turn.
- Specialists must respond conversationally while also updating structured workspace artifacts.

### FR7. DuckDB Querying
- The system must support DuckDB-backed querying over the working dataset.

### FR8. Deterministic Transformations And Analysis
- Core transformations and analyses must run through deterministic tools and code.

### FR9. Explicit Handoffs
- All ownership changes must be explicit and logged with structured metadata.

### FR10. Guarded Transformations
- The system must support conversational approval before applying destructive or material transformations to the working dataset.

### FR11. Selective Critique
- The system should support a bounded critic review path when it materially changes or qualifies the answer.

### FR12. On-Demand Report
- The system must produce a structured report artifact from workspace artifacts only when the user requests one.

---

## 10. Non-Functional Requirements

### NFR1. Local-First
The MVP must run locally with minimal setup.

### NFR2. Inspectability
Queries, transformations, evidence, and handoffs must be understandable to a human reviewer.

### NFR3. Boundedness
The system must remain sequential and bounded, with explicit stop conditions.

### NFR4. Trust
Core evidence must remain deterministic and traceable.

### NFR5. Evolvability
The architecture must evolve from the earlier foundation phase rather than discard useful work casually.

---

## 11. Success Criteria

The MVP is successful if it can demonstrate:
1. CSV upload and workspace initialization,
2. schema and profile understanding,
3. initial router assignment,
4. persistent multi-turn specialist ownership,
5. specialist-owned iterative tool use,
6. DuckDB-backed grounded analysis,
7. explicit handoffs,
8. conversational approval for guarded transformations,
9. on-demand report generation.

Additional success indicators:
- the app feels more agentic than a staged pipeline,
- the workspace makes analytical context reusable across turns,
- evidence remains grounded,
- and the architecture remains understandable in a live walkthrough.

---

## 12. Technical Direction

### Core Direction
- Python
- Streamlit
- DuckDB
- Pandas
- LangChain-style agent patterns
- lightweight handoff/runtime support where useful
- thin model adapter boundary
- local file exports and lightweight session state

### Directional Principle
This phase should evolve the current working foundation into:
- a workspace-centered runtime,
- specialist-agent ownership,
- DuckDB-backed querying,
- and bounded tool-driven reasoning.

It should not turn the project into:
- a bespoke workflow engine,
- or a platform clone.

---

## 13. Risks And Open Questions

### Risks
- keeping giant workflow tools instead of true small composable tools
- adding DuckDB without making tool traces and working-table behavior inspectable
- allowing handoffs that are decorative rather than useful
- over-automating destructive transformations without guardrails
- widening scope toward platform features

### Open Questions
- which transformations should require user confirmation first?
- how much query generation should be LLM-driven versus template-assisted?
- when should the system stop and surface uncertainty instead of taking more tool steps?

Current direction:
- keep the agent set small,
- keep tools composable,
- keep the workspace explicit,
- keep the runtime bounded,
- keep evidence deterministic.

---

## 14. MVP Summary

Decision Intelligence Copilot is now a local-first, chat-first analytical workspace for tabular data.

Its promise is:

> Help a user upload a CSV, establish a reusable analytical workspace, route the first turn to the right specialist, continue the conversation with the current specialist across turns, use bounded deterministic tools over DuckDB-backed working data, preserve evidence and handoffs explicitly, ask for approval before material data changes, and generate a grounded report only when requested.

That is the new source of truth for this phase.
