# TESTS.md

## Purpose

This document defines how Decision Intelligence Copilot should be validated during MVP development.

It follows `PRD.md`, `ARCHITECTURE.md`, `AGENTS.md`, and `PLAN.md`.

The goal is not to build a heavy testing platform. The goal is to make sure the MVP is:
- grounded,
- reliable,
- demoable,
- easy to iterate on,
- and honest about what does and does not work.

---

## Testing Philosophy

### 1. Keep Testing Lightweight
Use the smallest practical test stack for a local-first Streamlit app.

Prefer:
- `pytest` for automated tests,
- import and compile checks,
- local smoke tests,
- focused manual walkthroughs.

Do not introduce heavy testing infrastructure unless the MVP clearly needs it.

### 2. Test Deterministic Logic Aggressively
The most reliable part of the system is the deterministic tool layer.

That means the highest-value automated tests are for:
- CSV loading,
- schema and profile generation,
- filtering and aggregation logic,
- comparison logic,
- chart data preparation,
- evidence packaging.

### 3. Validate Workflow Behavior Visibly
This project is not just about functions returning values.
It is about a visible, staged workflow.

Validation should confirm that the system:
- progresses through the expected stages,
- pauses when a branch is required,
- resumes correctly after user selection,
- separates findings from critic output,
- and ends with a coherent final brief.

### 4. Prioritize the Hero Demo Path
The hero walkthrough is the product.

If tradeoffs are required, prioritize validation of:
- one canonical demo dataset,
- one canonical business question,
- one meaningful branch point,
- one convincing critic pass,
- one strong final brief.

### 5. Test Structure and Grounding More Than Wording
LLM-assisted steps should not be validated by brittle exact-text snapshots.

Prefer validating:
- required fields are present,
- outputs are structurally correct,
- outputs reference grounded evidence,
- branch and critic sections exist when expected,
- failure states are explicit.

Avoid tests that depend on exact phrasing unless the wording itself is the feature being validated.

### 6. Fail Clearly
A passing system is not one that never errors.
A passing system is one that handles expected failures clearly and predictably.

Tests should confirm that invalid inputs and failed workflow steps:
- stop in the correct place,
- record useful error information,
- do not silently produce misleading output.

---

## Recommended Test Stack

Use the following by default:
- `pytest` for unit and lightweight integration tests
- `python -m compileall .` for syntax smoke checks
- import smoke checks for key modules
- manual `streamlit run app.py` walkthroughs for the visible workflow

Keep this out of scope by default:
- browser automation suites
- performance test harnesses
- distributed or infra test rigs
- prompt eval platforms

---

## Test Categories

## 1. Unit Tests for Deterministic Tools

Focus:
- data loading,
- schema profiling,
- dataframe operations,
- comparison logic,
- chart prep,
- evidence packaging.

These tests should verify deterministic outputs from known fixtures.

## 2. State and Workflow Tests

Focus:
- workflow state initialization,
- required fields in state,
- stage sequencing,
- pause and resume behavior,
- error propagation.

These tests should validate workflow structure, not just individual functions.

## 3. Branch Selection Tests

Focus:
- branch suggestion structure,
- branch eligibility behavior,
- branch selection persistence,
- downstream analysis changes after selection.

These tests should prove that branches are meaningful and not decorative.

## 4. Critic and Output Tests

Focus:
- critic findings structure,
- risk flag generation,
- confidence note generation,
- separation of findings from critique.

These tests should confirm that the critic layer is visibly useful.

## 5. Report Generation Tests

Focus:
- final brief section assembly,
- markdown and HTML generation,
- inclusion of evidence, branch decisions, caveats, and recommendation.

These tests should verify structure and completeness more than prose style.

## 6. End-to-End Smoke Tests

Focus:
- one complete workflow run on the hero path,
- key output sections present,
- no broken stage transitions,
- no missing artifact output.

These tests can remain lightweight and local.

## 7. Manual Demo Validation Checks

Focus:
- visible UI flow,
- workflow clarity,
- branch usability,
- chart and table readability,
- final brief usefulness in a live walkthrough.

These checks matter because this project is portfolio-oriented.

---

## MVP Test Scope

The MVP should explicitly test the following areas.

## CSV Loading and Validation

Validate:
- readable CSV loads successfully,
- unreadable input fails clearly,
- empty CSV fails clearly,
- malformed CSV fails clearly,
- uploaded filename and path handling are preserved correctly in session state.

## Schema and Profile Generation

Validate:
- row count,
- column discovery,
- type inference shape,
- missingness summary,
- likely time and measure detection where applicable,
- obvious data-quality issue detection.

## Question Interpretation Structure

Validate:
- interpreted question or objective exists,
- analysis plan structure exists,
- tool plan structure exists,
- required planning fields are present,
- unsupported questions fail clearly when current tool support is insufficient.

Do not validate exact wording unless needed.

## Tool Planning Structure

Validate:
- selected tools are represented in a structured format,
- tool order is plausible,
- tool plan maps to currently supported deterministic tools,
- unsupported or impossible tool plans fail clearly.

## Deterministic Tool Outputs

Validate:
- filters return expected row subsets,
- aggregations return expected grouped metrics,
- period comparisons compute expected outputs,
- segment comparisons compute expected outputs,
- ranking and contribution logic returns expected ordering,
- chart prep returns the expected structural payload.

## Evidence Packaging

Validate:
- evidence tables are present when expected,
- evidence payloads preserve labels and metric context,
- downstream reporting inputs contain the necessary references,
- evidence packaging does not silently drop required support.

## Branch Suggestion Behavior

Validate:
- branch structure contains question, options, rationale, and recommendation,
- branch suggestions appear only when multiple meaningful next cuts exist,
- branch suggestions are relevant to the current findings,
- selected branches are recorded in state.

## Pause and Resume Flow

Validate:
- workflow pauses at the branch wait state,
- UI can collect a user selection,
- workflow resumes correctly,
- resumed analysis uses the selected branch,
- invalid or missing resume state fails clearly.

## Critic Findings Structure

Validate:
- critic findings are separate from main findings,
- risk flags are structured,
- confidence or caveat notes are present,
- critic output can qualify or weaken the candidate conclusion.

## Final Brief Generation

Validate:
- markdown brief generation,
- HTML brief generation,
- inclusion of user question,
- inclusion of dataset context,
- inclusion of analysis path,
- inclusion of key findings,
- inclusion of branch decisions,
- inclusion of critic findings,
- inclusion of confidence and caveats,
- inclusion of recommendation,
- inclusion of next actions.

## Failure States and Unsupported Inputs

Validate:
- unreadable CSV,
- empty CSV,
- malformed CSV,
- unsupported question,
- unsupported schema,
- failed analysis step,
- failed branch resume state.

Each should fail clearly, stop cleanly, and avoid fake success output.

---

## What Not to Over-Test Yet

Do not add these by default in the MVP:
- heavy browser automation
- complex load or performance testing
- distributed system or infrastructure testing
- database connector testing
- cloud deployment testing
- queue or worker testing
- exhaustive prompt eval frameworks
- brittle exact-text golden tests for LLM prose

If a manual Streamlit walkthrough and focused `pytest` coverage can validate the milestone, prefer that.

---

## Test Data Strategy

Use a small local fixture set.

Minimum recommended fixtures:
- one canonical retail or business demo CSV
- one clean small CSV for deterministic tool tests
- one empty CSV
- one malformed CSV
- one unsupported-schema CSV
- one CSV with missingness or subgroup edge cases useful for critic tests

Keep fixtures small enough to inspect manually.

---

## Validation Expectations by Milestone

## Milestone 1: Scaffold the App and Workflow Shell

### Automated Checks

- import smoke checks for the new modules
- `python -m compileall .`
- state model construction tests
- basic workflow stage-order test for the placeholder shell

### Manual Checks

- start `streamlit run app.py`
- verify file input and question input render
- verify placeholder workflow stages display in order
- verify Streamlit reruns preserve in-session placeholder state

### Milestone Exit Expectation

The app starts, the workflow shell is visible, and the basic staged flow does not crash.

## Milestone 2: Implement CSV Upload, Schema Profiling, and NL Question Intake

### Automated Checks

- CSV loading tests
- unreadable, empty, and malformed CSV tests
- schema/profile structure tests
- session-state tests for uploaded file and question preservation

### Manual Checks

- upload a valid CSV through the UI
- verify schema and profile sections render correctly
- verify invalid inputs show understandable errors

### Milestone Exit Expectation

The app can ingest one CSV, profile it, accept a natural-language question, and fail clearly on bad input.

## Milestone 3: Add Bounded Analysis Tools and the First Hero Flow

### Automated Checks

- unit tests for filtering and aggregation tools
- unit tests for comparison tools
- chart prep structure tests
- evidence packaging tests
- structure tests for question interpretation, analysis plan, and tool plan

### Manual Checks

- run the hero demo question from a fresh session
- inspect evidence tables for correctness
- inspect chart outputs for plausibility
- confirm the output feels grounded rather than purely generative

### Milestone Exit Expectation

The hero demo question produces real evidence-backed findings through deterministic tools.

## Milestone 4: Implement Analytical Branching and Guided Next Cuts

### Automated Checks

- branch suggestion structure tests
- branch relevance tests for the hero path
- workflow pause-state tests
- workflow resume-state tests
- downstream analysis change tests after branch selection

### Manual Checks

- verify branch options are understandable in the UI
- select a branch and confirm the workflow resumes
- confirm different selections change the follow-up analysis

### Milestone Exit Expectation

The workflow pauses for a meaningful branch and resumes cleanly with a materially different downstream path.

## Milestone 5: Add Insight Synthesis and the Critic Layer

### Automated Checks

- evidence-to-insight structure tests
- critic findings structure tests
- risk flag tests
- confidence note tests
- tests that confirm critic output is separate from main findings

### Manual Checks

- run the hero path and inspect whether critic findings are useful
- verify the critic can qualify or weaken the candidate conclusion
- confirm the UI clearly separates findings from critique

### Milestone Exit Expectation

The app produces grounded findings and a visibly valuable critic section.

## Milestone 6: Build the Executive Brief Artifact

### Automated Checks

- report assembly tests
- markdown brief generation tests
- HTML brief generation tests
- required-section presence tests

### Manual Checks

- inspect the final brief in the UI
- verify artifact download works
- verify the brief reads like a decision-ready summary rather than a raw dump

### Milestone Exit Expectation

The workflow ends in a coherent final brief with evidence, caveats, and recommendation.

## Milestone 7: Harden the Demo Path and Finalize MVP Readiness

### Automated Checks

- full hero-path smoke test
- regression checks for key failure states
- regression checks for branch resume behavior
- compile and import smoke checks

### Manual Checks

- run the entire hero demo from a fresh local session
- verify error states for unsupported input cases
- verify the app remains easy to explain and demo

### Milestone Exit Expectation

The MVP is stable enough to demo repeatedly without manual intervention or hidden setup fixes.

---

## Hero Demo Validation

The canonical hero path should be validated explicitly and repeatedly.

## Canonical Demo Dataset

Use one retail or business performance CSV that includes enough structure to support the hero story, such as:
- time period fields,
- region,
- product category,
- customer segment,
- revenue,
- cost,
- profit or a profit-derivable metric.

## Canonical Demo Question

> “Why did profit decline last quarter, what are the main drivers, and where should we investigate first?”

## What Must Work in the End-to-End Walkthrough

- the CSV loads successfully
- the schema and profile summary render clearly
- the planner produces an analysis objective and tool-backed plan
- the tool layer generates grounded tables and charts
- the system proposes at least one meaningful branch or next cut
- the user can choose a branch and resume the workflow
- the follow-up analysis reflects the selected branch
- the critic produces useful caveats or confidence-limiting findings
- the final brief includes evidence, branch decisions, critic review, recommendation, and next actions

## What Counts as Success

The demo passes if a user can run the full walkthrough locally and the result feels like:
- a grounded analytics copilot,
- a human-steerable investigation,
- and a decision-ready output,

not a generic CSV chatbot.

---

## Failure-State Validation

Every milestone that touches input handling, workflow control, or artifact generation should verify these failure states.

## Unreadable CSV

Expected behavior:
- load fails clearly
- error is surfaced to the user
- no misleading downstream analysis is shown

## Empty CSV

Expected behavior:
- profile step fails clearly
- error explains that the dataset is empty or unusable
- workflow does not proceed to fake planning or analysis

## Malformed CSV

Expected behavior:
- parsing fails clearly
- user sees a diagnosable error
- no partial success is presented as complete

## Unsupported Question

Expected behavior:
- planner or analysis-planning step indicates the question is outside current support
- workflow stops or degrades cleanly
- no fabricated evidence-backed answer is produced

## Unsupported Schema

Expected behavior:
- system indicates the uploaded data does not support the requested analysis
- missing required fields or unusable schema is called out clearly
- workflow does not continue as though the dataset is adequate

## Failed Analysis Step

Expected behavior:
- failing stage is identified
- error is recorded in workflow state
- user sees a useful failure message
- the app does not silently skip to a final answer

## Failed Branch Resume State

Expected behavior:
- invalid or missing branch selection is detected
- workflow does not continue with an implied default unless explicitly designed
- user is informed that the branch state is incomplete or invalid

---

## Definition of Done for Validation

A milestone should not be considered complete until:
- the relevant automated tests pass,
- the relevant manual checks are performed,
- the app remains runnable,
- the hero path is not regressed,
- and the validation results are summarized clearly in the implementation update.

---

## Practical Guidance for Codex

When implementing a milestone:
- add tests for deterministic code first
- add workflow tests for any new state transition or pause/resume behavior
- validate structure for LLM-assisted outputs instead of exact prose
- run the manual Streamlit walkthrough for visible product changes
- keep the test suite small, fast, and inspectable

If a proposed test approach feels heavier than the product itself, it is probably too much for the MVP.
