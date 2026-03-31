# PLAN.md

## Purpose

This plan sequences the MVP implementation of Decision Intelligence Copilot into small, testable milestones. It follows `PRD.md`, `ARCHITECTURE.md`, and `AGENTS.md` and keeps the project local-first, lightweight, grounded, and demo-oriented.

## MVP Boundaries

- Build for one strong end-to-end demo, then broaden carefully.
- Support one uploaded CSV at a time.
- Keep the UI in Streamlit and keep it simple.
- Keep execution local and in-process with Python, Pandas, and lightweight workflow orchestration.
- Accept natural-language business questions at the input layer.
- Route execution into bounded deterministic tools for loading, profiling, filtering, aggregation, comparison, chart preparation, and evidence packaging.
- Use the LLM for interpretation, planning, branch suggestion, insight synthesis, critique, and final brief writing.
- Default to in-memory session state and local file exports.
- Defer SQLite unless Streamlit session behavior makes minimal local persistence necessary.
- Do not add auth, Docker requirements, cloud deployment, Postgres, Redis, queues, vector databases, multi-user architecture, warehouse connectors, or semantic-layer platform behavior.

## Planning Principles

- Broader natural-language intake is allowed, but execution must stay bounded and inspectable.
- One polished hero demo path should drive the early design.
- The app should remain runnable after every milestone.
- Do not promise arbitrary autonomous data science.
- If a question exceeds current tool support, fail clearly instead of faking confidence.
- Avoid overdesigning the workflow before the first real flow works.

## Hero Demo Target

The MVP should optimize for one excellent walkthrough built around a retail or business performance dataset.

Canonical hero question:

> “Why did profit decline last quarter, what are the main drivers, and where should we investigate first?”

The intended walkthrough should show:

1. CSV upload
2. schema and dataset profiling
3. natural-language question interpretation
4. bounded tool-based exploration
5. grounded tables and charts
6. a meaningful analytical branch or next-cut suggestion
7. user branch selection
8. follow-up analysis on the selected path
9. critic and audit findings
10. final executive-style brief

This hero path should guide the early milestones. Broader flexibility is secondary until the walkthrough is strong.

## Milestone Rules

- Each milestone should leave the app runnable.
- Validation happens at the end of every milestone before moving forward.
- Do not pull future-milestone work forward unless it is required to keep the current milestone functional.
- Keep the workflow simple enough to inspect in a demo.
- If implementation diverges from this file, update the file intentionally rather than letting it drift.

## Milestone 1: Scaffold the App and Workflow Shell

### Objective

Create the smallest runnable foundation for a local Streamlit app with typed state and a simple staged workflow that can later map cleanly to LangGraph.

### Scope

- project structure for UI, controller, workflow, tools, agents, and artifacts
- shared typed workflow state
- Streamlit shell for file input, question input, workflow status, and output placeholders
- thin controller between UI and workflow
- lightweight staged workflow with placeholder behavior

### Concrete Implementation Tasks

- Create the initial project layout aligned to `ARCHITECTURE.md`.
- Add a Streamlit entrypoint and a thin controller module.
- Define typed state models for session input, data context, planning, execution, branching, critic, and artifact output.
- Implement the lightest staged workflow runner that preserves the intended step boundaries:
  - input intake
  - dataset profiling
  - question interpretation
  - analysis planning
  - analysis execution
  - branch generation
  - human decision wait state
  - follow-up execution
  - critic pass
  - brief generation
  - final packaging
- Use LangGraph only in a thin, low-abstraction way if it helps immediately.
- Add workflow status and error rendering in the UI.
- Use Streamlit session state to preserve uploaded file, question, and current outputs during reruns.

### Acceptance Criteria

- The app starts locally and renders the basic workflow UI.
- A user can upload a file and enter a question without the app crashing.
- Submitting inputs runs through the placeholder workflow and displays step status in order.
- The codebase has a clear module structure and does not overinvest in orchestration abstraction at this stage.

### Validation / Check Steps

- Run import smoke checks for the new modules.
- Run a compile check such as `python -m compileall .`.
- Start the UI with `streamlit run app.py` and verify the shell flow manually.
- Confirm that Streamlit reruns do not wipe the current in-session inputs and placeholder outputs.

## Milestone 2: Implement CSV Upload, Schema Profiling, and NL Question Intake

### Objective

Make the app genuinely useful at the input layer by supporting one CSV, a structured dataset profile, and natural-language business questions.

### Scope

- real CSV loading and validation
- schema detection and profile generation
- natural-language question intake
- question and dataset context preserved in workflow state
- simple UI display for profile outputs

### Concrete Implementation Tasks

- Implement CSV loading and tabular validation with clear failure messages.
- Generate a dataset and schema profile including:
  - row count
  - column names
  - inferred types
  - missingness summary
  - likely time, numeric, and categorical columns
  - obvious data-quality issues
- Render the profile and schema summary in the UI.
- Preserve the user’s natural-language question in workflow state and UI.
- Add clear failure behavior for:
  - unreadable files
  - empty files
  - malformed CSVs
  - clearly unsupported inputs

### Acceptance Criteria

- A user can upload a CSV and ask a natural-language business question.
- The app displays a useful schema and profile summary before analysis begins.
- Invalid or malformed inputs fail clearly.
- Uploaded data context and question survive Streamlit reruns within the same session.

### Validation / Check Steps

- Add tests for CSV loading and schema profiling.
- Test with a clean dataset and at least one malformed or empty fixture.
- Re-run `streamlit run app.py` and manually verify the profile display.

## Milestone 3: Add Bounded Analysis Tools and the First Hero Flow

### Objective

Implement the first real agentic BI flow: interpret a business question, execute bounded tool-based analysis, and return grounded findings for the hero demo path.

### Scope

- deterministic analysis tools
- question interpretation and analysis planning
- bounded tool planning and execution
- grounded tables, charts, and insight summaries
- one complete hero flow from question to provisional findings

### Concrete Implementation Tasks

- Implement a small deterministic tool set for:
  - filtering and slicing
  - grouping and aggregation
  - segment comparison
  - time-period comparison
  - ranking top contributors or changes
  - chart data preparation
  - evidence packaging
- Implement an interpreter or planner stage that turns the user question and dataset profile into:
  - analysis objective
  - analysis plan
  - tool plan
- Implement an analysis orchestration stage that selects and runs the bounded tools.
- Generate grounded outputs including:
  - evidence tables
  - lightweight charts
  - structured insight summaries
  - candidate conclusion
- Optimize this milestone around the hero demo question and dataset first.

### Acceptance Criteria

- The hero demo question can run end-to-end through deterministic tools.
- The app produces grounded findings backed by tables or chart outputs.
- The LLM is used for interpretation and synthesis, not as a substitute for data operations.
- The result feels like an analytics copilot, not a generic chatbot answer.

### Validation / Check Steps

- Add unit tests for the initial tool layer.
- Run the hero demo path manually from a fresh session.
- Inspect generated tables and chart outputs for correctness.

## Milestone 4: Implement Analytical Branching and Guided Next Cuts

### Objective

Make the workflow human-steerable by proposing meaningful next analytical directions and letting the user choose how the investigation continues.

### Scope

- branch suggestion logic
- branch display in the UI
- human pause and resume flow
- branch-driven follow-up analysis
- decision logging

### Concrete Implementation Tasks

- Define structured branch outputs:
  - branch question
  - why the branch matters
  - available options
  - trade-offs
  - recommended default
- Implement branch suggestion logic based on:
  - dataset profile
  - current findings
  - current analysis path
- Prioritize branch patterns that fit the hero demo well, such as:
  - region first vs category first vs customer segment first
  - quarter-over-quarter vs year-over-year emphasis
  - absolute decline vs margin-rate deterioration emphasis
- Wire the workflow to pause when a branch is required and resume once the user selects an option.
- Record the selected branch and surface it in the UI.

### Acceptance Criteria

- The system proposes at least one meaningful analytical branch when multiple plausible next cuts exist.
- The user can select a branch in the UI and resume the workflow cleanly.
- The selected branch changes the downstream analysis path and outputs.
- Branching feels like real human steering rather than a decorative prompt.

### Validation / Check Steps

- Add targeted tests for branch suggestion and selection behavior.
- Manually verify pause and resume behavior in the Streamlit flow.
- Confirm that branch selection is preserved in workflow state during reruns.

## Milestone 5: Add Insight Synthesis and the Critic Layer

### Objective

Separate grounded findings from reflective critique so the app can surface useful insights without presenting unchecked conclusions as final.

### Scope

- stronger insight synthesis from tool outputs
- explicit evidence packaging
- critic and audit checks
- confidence and caveat reporting

### Concrete Implementation Tasks

- Refine insight synthesis so findings are explicitly grounded in tool outputs and evidence tables.
- Implement evidence packaging for downstream reporting.
- Implement a critic step that evaluates:
  - weak evidence
  - subgroup size concerns
  - missing-data impact
  - seasonality or period-comparison issues
  - outlier-driven stories
  - mix-shift effects
  - mismatch between question and chosen metric
- Separate critic findings from main findings in both workflow state and UI.
- Generate confidence notes based on the strength and limitations of the evidence.

### Acceptance Criteria

- The app produces grounded insight summaries and a separate critic section.
- Critic findings are visibly useful and can weaken or qualify the candidate conclusion.
- The workflow no longer treats the first plausible interpretation as automatically final.

### Validation / Check Steps

- Add tests for critic rules and evidence packaging.
- Run the hero demo flow and verify that critic findings appear separately from the main findings.
- Manually inspect whether the critic changes confidence or caveat wording in realistic cases.

## Milestone 6: Build the Executive Brief Artifact

### Objective

Convert the workflow outputs into a final decision-ready artifact that feels useful in a real business or interview walkthrough.

### Scope

- markdown and HTML brief generation
- final brief UI rendering
- local artifact export
- final recommendation and next actions

### Concrete Implementation Tasks

- Build a report generator that assembles:
  - user question
  - dataset and schema context
  - analysis objective and path
  - key evidence tables and charts
  - selected branch decisions
  - grounded findings
  - critic review and caveats
  - confidence level
  - recommendation
  - suggested next actions
- Generate both markdown and HTML outputs.
- Render the final brief cleanly in the UI.
- Add artifact download controls and local file export behavior.

### Acceptance Criteria

- The final output reads like an executive-style decision brief rather than a raw analysis dump.
- Users can download the artifact in at least markdown and HTML formats.
- The brief clearly ties the recommendation back to evidence, branch decisions, and critic review.

### Validation / Check Steps

- Add tests for report assembly.
- Manually inspect generated markdown and HTML artifacts for structure and readability.
- Re-run the full hero demo flow and confirm the brief is coherent end-to-end.

## Milestone 7: Harden the Demo Path and Finalize MVP Readiness

### Objective

Make the MVP reliable, explainable, and demo-ready without adding production complexity.

### Scope

- hero demo walkthrough polish
- failure-state polish
- end-to-end smoke coverage
- regression checks
- minimal persistence only if needed
- documentation alignment

### Concrete Implementation Tasks

- Standardize one canonical demo dataset and one canonical walkthrough question.
- Tighten failure states and empty states for:
  - no file uploaded
  - unsupported or poorly matched questions
  - unsupported schema
  - failed analysis stages
- Add end-to-end smoke checks for the full workflow.
- Add regression coverage for the hero demo path.
- Tighten the copy, defaults, and rendered sections so the app feels intentional rather than open-ended and half-formed.
- Review whether Streamlit session state is sufficient.
  - If yes, keep persistence in-memory only.
  - If no, add the lightest possible local persistence for session resume or artifact retention.
- Update docs if implementation choices require clarification.

### Acceptance Criteria

- The app can be started from a clean local environment and used to complete the full hero demo path without manual code intervention.
- Failure states are understandable and do not leave the user guessing which stage broke.
- The MVP remains lightweight and avoids infrastructure or platform creep.

### Validation / Check Steps

- Run the full hero demo flow from a fresh session.
- Run the project test suite and smoke checks.
- Re-run `streamlit run app.py` and verify the canonical demo manually.
- Confirm the final implementation still matches `PRD.md`, `ARCHITECTURE.md`, and this plan.

## MVP Exit Criteria

The MVP is complete when all of the following are true:

- A user can upload a CSV and ask a natural-language business question.
- The system produces a structured schema and dataset profile.
- The system interprets the question into a bounded analysis path.
- The system explores the data through deterministic tools.
- The system produces grounded tables, charts, and insight summaries.
- The system presents at least one meaningful analytical branch and waits for user selection.
- The selected branch changes the downstream analysis.
- The system performs a critic pass before finalizing the conclusion.
- The system generates a decision-ready final brief with evidence, caveats, confidence, and next actions.
- The UI remains simple and local-first.
- No unnecessary infrastructure has been introduced.

## Explicitly Deferred Until After MVP

- warehouse and database connectors
- semantic-layer platform behavior
- multi-dataset joins
- authentication and multi-user session management
- cloud deployment and containerization
- advanced persistence beyond what the MVP interaction strictly needs
- vector database infrastructure
- open-ended autonomous data science behavior
- full enterprise BI platform features
