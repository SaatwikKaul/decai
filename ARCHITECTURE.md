# ARCHITECTURE.md

## 1. Purpose

This document defines the initial technical architecture for Decision Intelligence Copilot.

The goal of this architecture is to support a lightweight MVP that prioritizes:
- natural-language business question intake,
- grounded tool-based analysis,
- human-steerable analytical branching,
- critic and audit behavior,
- executive-style reporting,
- rapid local development.

This is intentionally not a production architecture.

---

## 2. Architecture Principles

### 2.1 Local-First
The MVP should run locally with minimal setup and minimal infrastructure.

### 2.2 Thin UI, Strong Core
The UI should remain simple. Most engineering effort should go into question interpretation, analysis execution, branching, critique, and artifact generation.

### 2.3 Grounded LLM Usage
Use the LLM for:
- question interpretation,
- plan generation,
- tool selection or suggestion,
- explanation and synthesis,
- branch explanation,
- critique narrative,
- final brief writing.

Do not use the LLM as the primary engine for:
- loading data,
- profiling schema,
- filtering rows,
- performing aggregations,
- computing comparisons,
- generating evidence tables,
- preparing chart data.

### 2.4 Bounded Tool Execution
The system should accept broad natural-language questions, but route execution into a bounded set of deterministic tools over the uploaded CSV.

### 2.5 Simple Orchestration
The workflow should be staged and inspectable.
LangGraph is appropriate, but the graph should remain simple and avoid elaborate subgraphs or agent swarms before the happy path works.

### 2.6 Controlled Scope
Avoid overengineering. Build only what is needed to support the MVP workflow for one uploaded CSV and one user session at a time.

---

## 3. High-Level System Overview

The MVP consists of a single local application with the following major layers:

1. Streamlit UI layer
2. Controller and app orchestration layer
3. Agent orchestration layer
4. Tool execution layer
5. Critic and audit layer
6. Artifact and report layer
7. Lightweight local session state

At a high level:

User -> Streamlit UI -> App Controller -> Agent Workflow -> Deterministic Tools -> Insight Synthesis -> Branch / Critic / Report -> UI Display / Download

---

## 4. Initial Tech Stack

### Core Application
- Python 3.11+
- Streamlit
- Pandas
- LangGraph or similarly lightweight staged orchestration
- LangChain-compatible model wrappers if needed

### Data and Analysis
- Pandas
- NumPy if needed
- matplotlib and/or plotly if lightweight visualization is needed

### Validation and Serialization
- Pydantic for typed state and internal models

### Persistence
- Streamlit session state
- local JSON or local file export if needed
- SQLite only if lightweight session persistence becomes necessary

### Artifact Output
- Markdown
- HTML export

---

## 5. System Components

## 5.1 UI Layer

### Responsibility
The UI is responsible for:
- file upload,
- natural-language question intake,
- displaying schema and profile summaries,
- displaying workflow status,
- presenting analytical branches,
- collecting user selections,
- rendering tables, charts, insights, critic findings, and final brief content,
- allowing artifact download.

### Initial Technology
- Streamlit

### UI Design Goals
The UI should remain simple in v1 and include:
- dataset upload area,
- question input area,
- schema and profile summary panel,
- workflow progress panel,
- tables and charts area,
- branch selection panel,
- critic findings panel,
- final brief panel,
- artifact download button.

### UI Non-Goals
The UI should not initially include:
- authentication,
- collaboration,
- advanced routing,
- production-grade styling systems,
- multi-page complexity unless clearly needed.

---

## 5.2 Controller and App Orchestration Layer

### Responsibility
This layer coordinates interaction between the UI and the workflow.

It should:
- receive user inputs,
- initialize and update session state,
- invoke the workflow,
- handle pauses for branch decisions,
- resume execution once input is provided,
- prepare outputs for the UI,
- manage local artifact export.

### Notes
This layer should remain thin and should not contain heavy analysis logic.

Possible module:
- `src/app/controller.py`

---

## 5.3 Agent Orchestration Layer

### Responsibility
This layer manages the staged analytics workflow.

It should:
- manage workflow state,
- interpret the user question relative to the dataset,
- plan the next analysis steps,
- decide which deterministic tools to invoke,
- capture structured outputs from each stage,
- determine when to pause for a human decision,
- route to critique and reporting.

### Initial Technology
- LangGraph, used simply

### Initial Workflow Stages
The first version should include the following conceptual stages:
1. input intake
2. dataset load and schema profile
3. question interpretation
4. analysis planning and tool planning
5. bounded tool execution
6. insight synthesis
7. analytical branch generation
8. human decision wait state
9. targeted follow-up execution
10. critic pass
11. report generation
12. final packaging

### Design Principle
The workflow should be graph-based or staged, but simple.
Allow at most a small bounded loop between analysis and branching if needed.
Do not build open-ended autonomous loops, advanced subgraphs, or multi-agent complexity before the hero flow works.

---

## 5.4 Tool Execution Layer

### Responsibility
This layer handles deterministic computation and low-level data operations over the uploaded CSV.

Examples:
- load CSV
- inspect schema
- detect numeric, categorical, and date-like columns
- count missing values
- filter rows
- group and aggregate metrics
- compare time periods
- compare segments
- rank top changes or contributors
- prepare chart data
- package evidence for downstream synthesis

### Design Principle
The LLM should decide or suggest what to analyze.
The tools should perform the actual analysis in deterministic Python and Pandas where possible.

### Early Tool Set
The MVP tool set should stay small and inspectable, such as:
- `load_dataset`
- `profile_schema`
- `filter_dataframe`
- `group_and_aggregate`
- `compare_segments`
- `compare_periods`
- `rank_contributors`
- `prepare_chart_data`
- `package_evidence`

Possible modules:
- `src/tools/data_loader.py`
- `src/tools/profiling.py`
- `src/tools/dataframe_ops.py`
- `src/tools/chart_prep.py`
- `src/tools/evidence.py`

---

## 5.5 Critic and Audit Layer

### Responsibility
This layer evaluates findings before final recommendations are presented.

Examples of checks:
- weak evidence for a claim
- small subgroup sizes
- high missingness in an important slice
- mismatch between the user question and the chosen metric
- possible seasonality or time-comparison issues
- outlier-driven conclusions
- mix-shift effects that weaken a simple narrative

### Design Principle
The critic is not just another summary generator.
It should challenge the strength of the interpretation and make confidence-limiting factors explicit.

Possible module:
- `src/agents/critic.py`

---

## 5.6 Artifact and Report Layer

### Responsibility
This layer converts workflow outputs into a structured final deliverable.

Artifacts should include:
- user question
- dataset and schema context
- analysis objective and path
- key tables and charts
- selected branch decisions
- findings and evidence highlights
- critic findings
- confidence and caveats
- final recommendation
- suggested next actions

### Output Formats
- Markdown
- HTML

Possible module:
- `src/artifacts/report_builder.py`

---

## 5.7 Lightweight Local Session State

### Responsibility
Session state is optional in the earliest iteration, but the workflow needs enough local state to support multi-step interaction.

If used, it should support:
- current dataset context,
- current question,
- executed workflow outputs,
- pending branch decisions,
- saved artifacts,
- minimal run metadata.

### Recommended MVP Approach
Start with:
- Streamlit session state,
- local files for artifact export.

Only introduce JSON snapshots or SQLite if persistence becomes necessary for the UX or testing workflow.

Possible modules:
- `src/storage/session_store.py`
- `src/storage/file_store.py`

---

## 6. Initial Agent Model

The MVP does not need a large number of agents.
Start with a small, clear set of roles.

### 6.1 Interpreter / Planner Agent
Responsibility:
- interpret the user question,
- connect the question to the dataset profile,
- define the analysis objective,
- propose a scoped analysis and tool plan.

Inputs:
- dataset profile,
- schema summary,
- user question.

Outputs:
- interpreted question,
- analysis objective,
- proposed plan,
- proposed tool path,
- possible branch candidates.

### 6.2 Analysis Orchestration Agent
Responsibility:
- decide which bounded tools to invoke,
- execute or coordinate the analysis path,
- synthesize grounded findings from tool outputs.

Inputs:
- dataset profile,
- analysis plan,
- selected branch option if present,
- tool outputs.

Outputs:
- executed tool sequence,
- structured findings,
- evidence tables,
- chart-ready outputs,
- candidate conclusion.

### 6.3 Branch Agent
Responsibility:
- identify meaningful next analytical cuts,
- present options, trade-offs, and a recommended default,
- trigger human selection when needed.

Inputs:
- dataset profile,
- question interpretation,
- current findings,
- current analysis path.

Outputs:
- branch question,
- options,
- trade-offs,
- recommendation,
- selected branch record.

### 6.4 Critic Agent
Responsibility:
- evaluate findings for weak assumptions, missing context, or fragile conclusions,
- challenge confidence where appropriate.

Inputs:
- dataset profile,
- analysis plan,
- selected branches,
- analysis outputs,
- candidate conclusion.

Outputs:
- risk flags,
- caveats,
- confidence commentary.

### 6.5 Report Agent
Responsibility:
- assemble the final narrative into an executive-style brief.

Inputs:
- all prior workflow outputs.

Outputs:
- final brief sections,
- recommendation,
- next-step suggestions.

---

## 7. Workflow State Model

The application needs a strongly defined workflow state so that each stage can read and write predictable fields.

Initial shared state should include the following:

### Session / Input
- `session_id`
- `uploaded_file_name`
- `user_question`

### Data Context
- `dataset_path`
- `dataset_loaded`
- `schema_summary`
- `dataset_profile`
- `data_quality_issues`

### Interpretation / Planning
- `question_interpretation`
- `analysis_objective`
- `analysis_plan`
- `tool_plan`

### Execution
- `executed_tools`
- `tool_outputs`
- `evidence_tables`
- `chart_outputs`
- `insight_summaries`
- `candidate_conclusion`

### Branching
- `decision_required`
- `branch_question`
- `branch_options`
- `branch_selected`
- `branch_rationale`

### Critic
- `critic_findings`
- `risk_flags`
- `confidence_notes`

### Artifact
- `final_brief_markdown`
- `final_brief_html`
- `download_paths`

### Execution Metadata
- `current_step`
- `status`
- `errors`

This state should be implemented as a typed model where possible.

---

## 8. Data Flow

## 8.1 End-to-End Flow

1. User uploads a CSV and enters a natural-language question.
2. UI sends input to the controller.
3. Controller initializes workflow state.
4. Workflow loads the dataset and builds a schema and profile summary.
5. Interpreter / Planner Agent turns the question into an analysis objective and tool plan.
6. Analysis Orchestration Agent runs bounded tool calls over the dataset.
7. System synthesizes grounded findings, tables, and chart outputs.
8. Branch Agent decides whether a meaningful next analytical direction should be presented.
9. If yes, workflow pauses and UI displays branch options.
10. User selects an option.
11. Workflow resumes and runs targeted follow-up analysis.
12. Critic Agent reviews the interpretation.
13. Report Agent builds the final brief.
14. UI displays outputs and allows download.

---

## 9. Tool and Branch Design

### 9.1 Tool Design Principles
Tools should be:
- deterministic,
- inspectable,
- small in scope,
- easy to test,
- based on Pandas rather than opaque agent magic.

Do not allow arbitrary code execution or unconstrained tool generation in the MVP.

### 9.2 Branch Design Principles
Branches are a key differentiator of the product.

They should be used when:
- multiple next cuts are meaningfully plausible,
- the choice affects how the story is interpreted,
- the user should steer the investigation rather than passively accept one path.

Examples:
- region first vs category first vs customer segment first
- quarter-over-quarter vs year-over-year comparison emphasis
- absolute metric change vs rate or margin quality emphasis

Not every data-cleaning decision needs to be a user-facing branch in the MVP.

---

## 10. File and Module Structure

Recommended initial file structure:

```text
project-root/
├─ app.py
├─ README.md
├─ PRD.md
├─ ARCHITECTURE.md
├─ AGENTS.md
├─ PLAN.md
├─ IMPLEMENT.md
├─ TESTS.md
├─ LESSONS.md
├─ requirements.txt
├─ data/
├─ src/
│  ├─ app/
│  │  └─ controller.py
│  ├─ agents/
│  │  ├─ interpreter_planner.py
│  │  ├─ analysis_orchestrator.py
│  │  ├─ brancher.py
│  │  ├─ critic.py
│  │  └─ reporter.py
│  ├─ workflow/
│  │  ├─ graph.py
│  │  ├─ state.py
│  │  └─ nodes.py
│  ├─ tools/
│  │  ├─ data_loader.py
│  │  ├─ profiling.py
│  │  ├─ dataframe_ops.py
│  │  ├─ chart_prep.py
│  │  └─ evidence.py
│  ├─ artifacts/
│  │  └─ report_builder.py
│  └─ storage/
│     ├─ file_store.py
│     └─ session_store.py
└─ tests/
```

This structure is a guide, not a mandate.
Do not introduce extra folders or abstractions unless they are needed for the current milestone.
