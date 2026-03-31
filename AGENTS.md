# AGENTS.md

## Purpose

This file gives global instructions to Codex for working on Decision Intelligence Copilot.

Codex should treat this repository as an MVP-first, portfolio-oriented, agentic BI project. The goal is to build a strong, interview-worthy analytics copilot with a lightweight implementation, not a production BI platform.

---

## Product Context

Decision Intelligence Copilot is a lightweight, human-steerable, self-auditing agentic BI application for tabular data.

Its core purpose is to:
- ingest a tabular dataset,
- understand the dataset and schema,
- interpret a natural-language business question,
- plan a bounded analysis path,
- explore the data through deterministic tools,
- surface meaningful analytical branches for human selection,
- critique weak interpretations before finalization,
- and generate a decision-ready final brief.

The key differentiators are:
- natural-language question intake with grounded tool use,
- structured human steering through analytical branches,
- critic and audit behavior,
- executive-style outputs rather than generic chatbot answers.

---

## Source of Truth

When working in this repository, use the following documents as the source of truth:

1. `PRD.md`
2. `ARCHITECTURE.md`
3. `PLAN.md` once created
4. `IMPLEMENT.md` once created
5. `TESTS.md` once created
6. `LESSONS.md` once created

If there is a conflict:
- `PRD.md` defines product intent and scope.
- `ARCHITECTURE.md` defines technical structure.
- `PLAN.md` defines milestone sequencing.
- `IMPLEMENT.md` defines execution behavior.
- `TESTS.md` defines validation expectations.
- `LESSONS.md` defines mistakes to avoid in future changes.

Do not invent features or architecture that contradict these files.

---

## Top-Level Build Philosophy

### 1. MVP First
This project should be built as a lightweight MVP.

Prioritize:
- functional agent workflow,
- grounded analysis tooling,
- clean module boundaries,
- critic behavior,
- report generation,
- local demoability.

Do not prioritize:
- production readiness,
- enterprise breadth,
- scaling infrastructure,
- premature optimization,
- frontend polish.

### 2. Thin UI, Strong Core
The UI should stay simple in early iterations.
The main engineering effort should go into:
- dataset and schema understanding,
- workflow state,
- tool execution,
- branching logic,
- critic logic,
- artifact generation.

### 3. Grounded Analytics Over LLM Magic
Do not make the LLM do raw unbounded analytics.

Use deterministic Python and Pandas for:
- file parsing,
- schema detection,
- profiling,
- filtering,
- grouping,
- aggregation,
- comparison,
- chart data preparation,
- evidence packaging.

Use LLM-powered logic only where it materially helps:
- interpreting the user question,
- planning the analysis path,
- choosing or suggesting bounded tool use,
- proposing meaningful next cuts or branches,
- explaining findings,
- critiquing conclusions,
- writing the final brief.

### 4. Keep Infrastructure Minimal
Avoid adding complexity unless explicitly requested.

Do not add by default:
- Postgres
- Redis
- Celery
- Kafka
- Docker Compose
- microservices
- cloud deployment layers
- authentication systems
- vector databases
- queueing systems
- warehouse connectors
- semantic-layer infrastructure

Use the lightest practical implementation for the current milestone.

### 5. Build One Polished Vertical Slice First
The first goal is not broad coverage. The first goal is one excellent end-to-end walkthrough.

Optimize early milestones around:
- one uploaded CSV,
- one natural-language business question,
- one grounded tool-based analysis path,
- one meaningful branch point,
- one convincing critic pass,
- one strong final brief.

### 6. Build for Demonstration
This project is portfolio-oriented.
Every milestone should preserve or improve the project’s value as a demo.

Optimize for:
- clarity,
- explainability,
- visible progress,
- grounded outputs,
- ease of walkthrough in interviews.

---

## Planning Rules

### Always Plan Before Non-Trivial Work
For any task beyond a very small edit, use plan mode first.

Examples of non-trivial work:
- adding workflow nodes,
- changing architecture,
- introducing persistence,
- adding or changing agent roles,
- refactoring state models,
- changing report generation structure,
- expanding the tool layer.

### Allow Broad Question Intake, But Keep Execution Bounded
The product should accept natural-language business questions broadly.
That does not mean the implementation should promise arbitrary autonomous data science.

When planning or building:
- route questions into bounded, inspectable tools,
- keep supported analysis patterns explicit in the implementation,
- fail clearly when a question exceeds current tool support,
- avoid pretending the system can analyze anything.

### Milestone Discipline
Work only on the requested milestone or subtask.
Do not implement future milestones early.

If asked to implement Milestone 1:
- do not partially implement Milestone 2,
- do not add speculative abstractions for future scale,
- do not add infrastructure for possible future platform ambitions.

### Keep the Plan Concrete
When creating or updating `PLAN.md`, make milestones:
- sequential,
- testable,
- scoped,
- implementation-oriented.

Avoid vague milestones like:
- “build BI copilot”
- “improve agent system”
- “make analytics smarter”

Prefer milestones like:
- scaffold Streamlit app and workflow shell
- implement CSV upload and schema profiling
- add deterministic analysis tools
- implement first hero analysis flow
- add analytical branch workflow
- implement critic pass and final brief

---

## Coding Rules

### Keep Diffs Scoped
Make the smallest reasonable change required for the task.

Avoid:
- broad refactors unless necessary,
- unrelated cleanup,
- speculative abstractions,
- renaming files without strong reason.

### Prefer Readable Over Clever
Use explicit, maintainable code.
This repository should be easy for a human reviewer to understand quickly.

### Preserve Working State
After each milestone, the app should remain runnable unless the task explicitly involves broken intermediate restructuring.

### Respect Existing Structure
Follow the structure defined in `ARCHITECTURE.md` unless the user asks to revise it.

### Keep Data Logic Inspectable
Prefer small deterministic tools over opaque generated logic.

Do:
- write clear Pandas utilities,
- keep tool inputs and outputs structured,
- make evidence generation traceable.

Do not:
- hide core calculations inside prompts,
- replace data operations with free-form LLM text,
- build notebook-like magic execution as the default approach.

### Do Not Add Dependencies Lightly
Before adding any dependency:
- confirm it is necessary,
- prefer the standard library or an existing dependency,
- avoid adding dependencies for minor convenience.

If a dependency is required, keep the addition minimal and justified.

### Do Not Introduce Production Complexity Prematurely
Avoid:
- repository patterns,
- service containers,
- event buses,
- dependency injection frameworks,
- advanced config systems,
- plugin architectures,
- multi-agent coordination frameworks

unless explicitly required by the milestone.

---

## UI Rules

### Use Streamlit for Early Iterations
The first versions should use Streamlit and keep the UI simple.

### Focus UI on the Core Workflow
Early UI should support only what is necessary to demo the workflow:
- file upload,
- question input,
- schema and profile display,
- workflow progress,
- tables and charts,
- branch selection,
- critic findings,
- final brief output,
- artifact download.

### Avoid UI Scope Creep
Do not add:
- authentication,
- advanced styling systems,
- unnecessary routing,
- admin dashboards,
- collaboration features,
- complex stateful frontend frameworks

unless explicitly requested.

---

## Backend / Runtime Rules

### Local-First Execution
Prefer local, in-process execution.
Do not assume network services or cloud infrastructure.

### Persistence Should Be Minimal
Prefer:
- in-memory state,
- local files,
- SQLite only if truly needed.

Do not introduce a heavier persistence layer unless explicitly requested.

### No Standalone API Required Initially
Unless requested, the Streamlit app can call internal Python modules directly.
Do not build a separate backend service by default.

---

## Agent Workflow Rules

### Start Simple
Do not begin with a large swarm of agents.

The first meaningful workflow should use a small number of clear roles such as:
- interpreter or planner
- analysis orchestrator
- brancher
- critic
- reporter

### Natural-Language Intake Should Still Be Grounded
The product should feel flexible at the input layer, but grounded underneath.

That means:
- questions can be open-ended,
- plans can be adaptive,
- outputs can be natural and polished,
- but evidence should come from deterministic tools and inspectable code.

### Human Decision Branches Are Mandatory
This project’s novelty depends on structured human steering.
Do not silently choose every important analytical direction when the next cut materially affects interpretation.

### Critic Layer Is Mandatory
Do not present major findings as final without a critique and audit pass.

### Prefer Product-Visible Reasoning Artifacts
Expose results in forms users can understand, such as:
- schema and profile summaries,
- analysis plan,
- executed analytical path,
- tables and charts,
- branch options,
- selected branch,
- evidence highlights,
- caveats,
- confidence notes,
- final recommendation.

Avoid dumping raw internal chain-of-thought style reasoning.

---

## Validation Rules

### Validate After Every Milestone
After implementing a milestone:
- run the relevant tests or checks,
- fix failures before moving on,
- confirm the project remains in a good state.

### Prefer Real Validation
Where possible, validate with:
- tests,
- static checks,
- linting,
- app startup checks,
- import checks,
- sample run-throughs,
- hero demo walkthroughs.

Do not claim success without verification.

### Surface Validation Results Clearly
When finishing a task, summarize:
- what was changed,
- what validations were run,
- whether any issues remain.

---

## Documentation Rules

### Keep Docs Current
If implementation changes architecture, workflow, setup, or milestone assumptions, update the relevant docs.

### Do Not Let Docs Drift
If code diverges from:
- `PRD.md`
- `ARCHITECTURE.md`
- `PLAN.md`

either:
- update the docs intentionally, or
- revise the code to match them.

### Record Repeated Mistakes
If a mistake, mis-scoping pattern, or implementation issue happens more than once, add it to `LESSONS.md`.

---

## Error Handling Rules

### Fail Clearly
Do not swallow exceptions silently.
Prefer explicit, diagnosable errors.

### Keep Failure States Understandable
If a workflow step fails:
- show which stage failed,
- preserve enough information to debug,
- avoid cascading hidden failures.

### Avoid Fake Resilience
Do not add complicated retry or fallback systems unless requested.
Simple, clear failure behavior is better for the MVP.

---

## What Not to Do

Unless explicitly requested, do not:
- build production infrastructure,
- add auth,
- add cloud deployment,
- add Docker just for completeness,
- add multiple databases,
- add async task queues,
- add Slack or Jira integrations,
- build warehouse connectors,
- build a full semantic-layer platform,
- add a full React frontend,
- add vector search infrastructure,
- turn the app into a full enterprise BI system,
- replace deterministic analytics with free-form LLM behavior,
- optimize for scale over clarity,
- implement future milestone work early.

---

## Preferred Working Style

When asked to perform work:
1. read the relevant docs first,
2. make a scoped plan,
3. implement only the requested task,
4. validate immediately,
5. update docs if needed,
6. summarize clearly.

When uncertain, prefer:
- smaller scope,
- simpler implementation,
- explicit structure,
- deterministic code,
- maintainability,
- grounded outputs.

---

## Success Standard

A good result in this repository is not “most features added.”
A good result is:

- the app works,
- the workflow is understandable,
- the outputs are grounded in evidence,
- the architecture is clean,
- the milestone is complete,
- the repo remains easy to iterate on,
- the project feels more agentic and BI-like than a generic CSV chatbot,
- the project becomes more compelling as a portfolio piece.

Codex should optimize for that standard at all times.
