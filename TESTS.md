# TESTS.md

## Purpose

This document defines how Decision Intelligence Copilot should be validated in the current architecture phase.

The system is now centered on:
- an explicit analysis workspace
- DuckDB-backed structured analysis
- specialist agents with bounded tool use
- explicit handoffs
- deterministic evidence
- persistent multi-turn conversation
- selective late-stage critique
- on-demand report generation

The test plan should validate that architecture directly.

---

## Testing Philosophy

### 1. Keep Testing Practical
Use a lightweight test stack for a local-first Streamlit application.

Prefer:
- `pytest`
- import checks
- compile checks
- focused smoke tests
- manual hero walkthroughs

Avoid building heavy test infrastructure unless the MVP clearly requires it.

### 2. Test The Workspace, Not Just Functions
This project is no longer mainly about stage progression.

Validation should prove that:
- the workspace is correct
- the conversation persists coherently across turns
- transformations are traceable
- evidence persists
- handoffs are logged
- active ownership persists correctly across turns
- the source dataset stays immutable
- the working dataset evolves correctly

### 3. Test Deterministic Execution Aggressively
The tool layer remains the trust layer.

High-value tests are:
- CSV loading
- schema/profile generation
- DuckDB query execution
- transformation operations
- comparison tools
- chart prep
- evidence packaging

### 4. Validate Bounded Agent Behavior
The agents should behave more autonomously than staged flows, but still remain bounded.

Tests should confirm:
- one active agent at a time
- the active specialist persists across user turns until explicit handoff or task completion
- explicit handoffs only
- stop conditions work
- unsupported requests fail clearly
- no hidden loops emerge

### 5. Prioritize The Hero Walkthrough
If tradeoffs are required, prioritize the canonical demo path over broad coverage.

### 6. Grounding Over Wording
Do not over-test exact wording from LLM outputs.
Prefer validating:
- structure
- presence of required fields
- references to evidence
- correct ownership transitions
- correct artifact generation

---

## Recommended Test Stack

Use by default:
- `pytest`
- `python -m compileall .`
- import smoke checks
- local app startup checks
- manual hero-flow walkthroughs

Keep out of scope by default:
- browser automation suites
- performance/load harnesses
- distributed-system tests
- heavy prompt eval frameworks

---

## Test Categories

## 1. Workspace State Tests

Focus:
- workspace initialization
- source dataset identity
- working dataset identity/version
- schema/profile persistence
- transformation history
- query trace persistence
- evidence persistence
- handoff history
- report artifact references
- pending confirmation state
- conversation history persistence

## 2. Source Dataset Immutability Tests

Focus:
- source CSV remains unchanged
- transformations only affect working dataset versions
- reset or reload behavior restores the correct source state

## 3. Transformation Tool Tests

Focus:
- rename column
- cast type
- fill/drop nulls
- create derived column
- filter rows
- working-table updates
- transformation history logging

## 4. DuckDB Tool Tests

Focus:
- loading data into DuckDB
- SQL execution correctness
- query trace logging
- working-table behavior
- result shaping
- failure handling for invalid SQL or unsupported queries

## 5. Analytical Tool Tests

Focus:
- period comparison
- dimension comparison
- contributor ranking
- metric aggregation
- chart payload preparation
- evidence packaging

## 6. Conversation And Session Continuity Tests

Focus:
- chat history persistence
- one bounded runtime turn per user message
- first-turn router assignment
- later-turn direct specialist routing by default
- active specialist persistence across turns
- per-turn conversational assistant responses
- continuity via checkpointer or persisted runtime state where applicable

## 7. Agent Runtime And Handoff Tests

Focus:
- specialist ownership persistence
- specialist-to-specialist handoff logging
- specialist stop behavior
- bounded sequential execution
- max turn / max tool-call behavior

## 8. Critic Review Tests

Focus:
- critic input structure
- caveat generation
- confidence qualification
- bounded reconsideration behavior
- separation between findings and critique

## 9. On-Demand Report Tests

Focus:
- report structure
- inclusion of evidence and critique
- markdown/HTML output
- local export shape
- report generated only when explicitly requested

## 10. Destructive-Operation Guardrail Tests

Focus:
- destructive-operation detection
- confirmation requirement behavior
- confirmation state logging
- refusal path when confirmation is absent
- approval path when confirmation is granted

## 11. Manual Demo Validation

Focus:
- upload and profile flow
- chat history visibility
- visible active agent
- visible handoffs
- evidence and chart readability
- critique usefulness when invoked
- final report quality

---

## MVP Validation Scope

The MVP should explicitly test the following.

## CSV Loading And Validation

Validate:
- readable CSV loads
- unreadable CSV fails clearly
- empty CSV fails clearly
- malformed CSV fails clearly
- uploaded-file identity is preserved

## Workspace Initialization

Validate:
- source dataset is recorded
- working dataset representation is created correctly
- schema/profile are available in workspace state
- workspace starts cleanly for a new run
- active owner and runtime continuity can persist correctly across turns where applicable

## Conversation And Turn Flow

Validate:
- the first user turn goes through the router
- later user turns go directly to the current active specialist by default
- each user message produces one bounded turn
- the assistant responds conversationally each turn
- chat history persists across reruns within the same session

## Schema And Profile Understanding

Validate:
- row and column counts
- inferred column types
- likely time columns
- likely metric columns
- likely dimensions
- missingness summary
- basic data-quality flags

## Transformation Behavior

Validate:
- transformations affect working data only
- transformation history is recorded
- source dataset remains unchanged
- invalid transformation requests fail clearly

## DuckDB Querying

Validate:
- SQL can run against the working dataset
- query results are structurally correct
- executed SQL is logged in the workspace
- invalid SQL fails clearly

## Specialist Tool Use

Validate:
- agents can use small composable tools
- tool outputs write structured artifacts into the workspace
- giant opaque workflow tools are not required for the main path

## Handoffs

Validate:
- initial router assignment
- active-owner continuity across turns
- specialist-to-specialist handoffs
- recorded handoff metadata:
  - `from_agent`
  - `to_agent`
  - `reason`
  - payload/context
  - evidence references where relevant

## Bounded Runtime Behavior

Validate:
- one active agent at a time
- active specialist persists until explicit handoff or task completion
- max turn logic
- max tool-call logic where applicable
- bounded critic behavior
- unsupported requests fail clearly

## Critic Review

Validate:
- critic can be invoked after a reasonable answer exists
- critique artifacts are structured
- critique can qualify confidence or caveat the answer
- critique may trigger at most one bounded reconsideration request
- after that reconsideration, the system either finalizes or fails clearly

## On-Demand Report Generation

Validate:
- reports are not generated automatically on normal analytical turns
- requested reports use current workspace artifacts
- evidence and critique are represented
- markdown/HTML artifacts are produced when expected

## Guarded Transformations

Validate:
- guarded transformations create pending confirmation state
- approval applies the working-dataset change
- denial preserves the current working dataset
- the conversation remains coherent after confirmation resolution

---

## Summary

The test plan for this phase is centered on trust, inspectability, and boundedness.

If the tests do not prove:
- workspace correctness
- conversation continuity
- source-data immutability
- working-version behavior
- deterministic evidence generation
- explicit handoffs
- bounded agent runtime
- critique quality
- and on-demand report quality

then they are not testing the architecture that now matters.
