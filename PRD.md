# PRD.md

## Project Title
Decision Intelligence Copilot

## One-Line Summary
A lightweight, local-first agentic BI copilot for tabular data that lets users upload a CSV, ask natural-language business questions, explore the data through bounded tool use, steer key analytical branches, critique weak conclusions, and generate an executive-style final brief.

---

## 1. Product Overview

Decision Intelligence Copilot is a lightweight agentic BI and analytics copilot for uploaded tabular data.

It is inspired by the experience of asking natural-language business questions about data, but it is intentionally narrower and more grounded than a production BI platform.

Instead of behaving like a generic chatbot or an opaque autonomous analyst, the application should:
- ingest one uploaded CSV,
- profile the dataset and schema,
- interpret a natural-language business question,
- plan a bounded analysis path,
- execute the analysis through deterministic tools,
- generate tables, charts, and insight summaries,
- propose meaningful next analytical directions or decision branches,
- let the user choose a branch,
- critique weak or overconfident conclusions,
- and produce a decision-ready final brief.

The first version prioritizes grounded analysis, human steering, and demo value over infrastructure, enterprise breadth, or frontend polish.

---

## 2. Problem Statement

There are two common failure modes in AI analytics products:

1. lightweight CSV chat tools often feel shallow or ungrounded:
- they produce plausible-sounding answers with weak evidence,
- they do not expose the analytical path clearly,
- they do not let the user steer important next cuts,
- and they rarely critique their own conclusions.

2. enterprise BI platforms are often too heavy for a local MVP:
- they assume warehouses, semantic layers, connectors, and shared infrastructure,
- they optimize for broad organizational deployment,
- and they are too large in scope for a portfolio-first local application.

This creates an opportunity for a third category:
- a local-first,
- lightweight,
- tool-grounded,
- human-steerable
agentic BI copilot for tabular data.

Decision Intelligence Copilot is intended to fill that gap.

---

## 3. Goal

Build an MVP analytics copilot that:
1. accepts one uploaded CSV and a natural-language business question,
2. profiles the dataset and schema,
3. interprets the question into a bounded analysis plan,
4. explores the data through deterministic tools and grounded evidence generation,
5. proposes meaningful analytical branches or next directions,
6. lets the user choose how to proceed,
7. critiques weak conclusions before finalization,
8. produces an executive-style final brief that a stakeholder could review.

---

## 4. Target Users

### Primary Users
- hiring managers and recruiters evaluating technical portfolio projects
- technical interviewers assessing AI, analytics, and product thinking
- data professionals, analysts, and students exploring tabular data with AI assistance

### Secondary Users
- product managers or business stakeholders working from exported CSV data
- founders or operators trying to investigate business questions without standing up a BI stack
- researchers or domain users who want a guided, inspectable analysis assistant

---

## 5. Core Product Vision

The application should feel like:
- an AI analytics teammate,
- a lightweight BI copilot,
- a grounded exploration tool,
- not just a chat wrapper around a CSV,
- not a notebook generator,
- not an enterprise warehouse product,
- not a black-box autonomous agent.

It should be differentiated by five core properties:
1. natural-language business question intake,
2. bounded tool-based analysis execution,
3. human-steerable analytical branching,
4. critic and audit behavior before final conclusions,
5. executive-style decision-ready output.

---

## 6. MVP Scope

### MVP In Scope
The first iteration should support:

#### Input
- upload of one tabular dataset, with CSV required
- free-text natural-language business questions

#### Core Workflow
- dataset and schema profiling
- question interpretation
- analysis planning
- bounded tool selection and execution over the uploaded CSV
- generation of tables, charts, and insight summaries
- meaningful analytical branch suggestions
- user selection of a branch or next direction
- follow-up analysis on the selected path
- critic and audit pass
- final executive brief generation

#### Analysis Capabilities
- filtering and slicing
- grouping and aggregation
- comparison across segments
- comparison across time periods when time fields exist
- simple ranking and contribution summaries
- chart data preparation
- evidence packaging for downstream synthesis

#### Output
- schema and profile summary
- analysis plan
- evidence tables
- lightweight charts
- insight summaries
- branch options and decision log
- critic findings
- executive-style final brief
- downloadable markdown or HTML artifact

#### UX
- simple local Streamlit UI
- visible workflow progress
- visible schema and profile summary
- explicit decision and branch points
- clearly separated findings and critic notes

#### Persistence
- in-memory session state by default
- local file export for artifacts
- minimal local persistence only if needed

### MVP Out of Scope
The following are explicitly not part of v1:
- a full enterprise BI platform
- production-grade WrenAI-style infrastructure
- database or warehouse connectors
- semantic-layer platform behavior
- multi-user collaboration
- authentication
- cloud deployment
- Docker as a requirement
- microservices
- Postgres, Redis, or queue-based runtimes
- external SaaS integrations
- vector database infrastructure unless explicitly justified later
- autonomous end-to-end data science or ML platform behavior
- polished production frontend

---

## 7. Why This Product Is Different

### 7.1 Natural-Language to Grounded Tool Use
The application should accept broad natural-language business questions, but it should not answer them through free-form LLM improvisation alone.

Instead, the LLM should:
- interpret the question,
- propose the analysis path,
- choose or suggest bounded tool use,
- explain findings,
- critique weak interpretations,
- and write the final brief.

The underlying data operations should remain grounded in deterministic Python and Pandas.

### 7.2 Human-Steerable Analytical Branching
The system should not silently choose every analytical direction on the user’s behalf.

It should propose useful next cuts such as:
- investigate overall vs by region,
- compare quarter-over-quarter vs year-over-year,
- focus on absolute profit decline vs margin-rate deterioration,
- inspect category mix vs customer segment mix first.

These branches should feel like real analytical choices, not decorative prompts.

### 7.3 Critic / Audit Layer
Before presenting a final recommendation, the system should critique its own work.

Examples:
- a conclusion may rely on a small subgroup,
- a trend may ignore seasonality,
- an apparent driver may really be mix shift,
- missing data may weaken confidence,
- a narrative may overstate what the evidence supports.

### 7.4 Executive-Style Final Brief
The final output should feel more like a manager-facing decision brief than a chatbot answer.

It should clearly show:
- the question,
- the analysis path,
- the evidence,
- the branch choices,
- the caveats,
- the confidence level,
- the recommended next action.

---

## 8. User Stories

### Core User Story
As a user, I want to upload a CSV and ask a natural-language business question so that the system can explore the data in a grounded way and help me reach a better-supported conclusion.

### Supporting User Stories
- As a user, I want to see what the dataset looks like before trusting the analysis.
- As a user, I want the system to show how it plans to investigate my question.
- As a user, I want the system to suggest meaningful next analytical directions instead of silently choosing one.
- As a user, I want the system to back claims with tables, charts, and explicit evidence.
- As a user, I want the system to critique its own interpretation before presenting a final answer.
- As a user, I want a final output that I could show to a manager or interviewer as a structured analytical brief.

---

## 9. Example MVP Use Case

A user uploads a retail or business performance dataset and asks:

> “Why did profit decline last quarter, what are the main drivers, and where should we investigate first?”

The application should:
1. load and profile the dataset,
2. identify relevant fields such as time, region, category, segment, revenue, cost, and profit,
3. interpret the question into an analysis objective,
4. run bounded tool-based exploration over the data,
5. generate grounded tables, comparisons, and chart-ready outputs,
6. propose useful analytical branches such as investigating the decline by region, category, or customer segment first,
7. let the user choose the next direction,
8. run the selected follow-up analysis,
9. critique weak or incomplete interpretations,
10. produce an executive-style final brief with evidence, caveats, confidence, and recommended next actions.

This should serve as the hero demo for v1.

---

## 10. Functional Requirements

### FR1. Dataset Ingestion
- The system must allow the user to upload at least one CSV file.
- The system must validate that the file is readable and tabular.
- The system must load the CSV into a deterministic local analysis workflow.

### FR2. Schema and Dataset Profiling
- The system must extract schema information such as columns, inferred types, row count, and missingness.
- The system must generate an initial profile of the dataset.
- The system must identify data-quality issues relevant to analysis.

### FR3. Natural-Language Question Intake
- The system must allow the user to submit a natural-language business question.
- The system must preserve that question throughout the workflow.

### FR4. Question Interpretation and Planning
- The system must interpret the user question relative to the dataset profile.
- The system must generate a bounded, reviewable analysis plan.
- The plan must describe the intended analytical direction in product-visible form.

### FR5. Bounded Tool-Based Analysis Execution
- The system must execute analysis through deterministic tools and code.
- The system must support core operations such as filtering, grouping, aggregation, comparison, and chart data preparation.
- The system must not depend on free-form, unbounded LLM-only calculation for core evidence generation.

### FR6. Insight and Evidence Generation
- The system must generate structured findings from tool outputs.
- The system must produce evidence tables and charts when relevant.
- The system must keep the analysis grounded in the uploaded data.

### FR7. Analytical Branching
- The system must propose meaningful next analytical cuts or branches when multiple reasonable paths exist.
- The user must be able to choose a branch before execution continues.
- The selected branch must affect the downstream analysis path.

### FR8. Critic Pass
- The system must evaluate findings for caveats, risks, or weak assumptions.
- Critic findings must be shown separately from the main findings.

### FR9. Final Brief Generation
- The system must generate a final structured brief.
- The brief must include:
  - user question,
  - dataset and schema context,
  - analysis path,
  - key findings,
  - branch decisions,
  - critic findings,
  - confidence and caveats,
  - recommendation,
  - suggested next actions.

### FR10. Session State
- The system must preserve enough state during a session to support multi-step interaction.
- Minimal local persistence is allowed but should remain lightweight.

---

## 11. Non-Functional Requirements

### NFR1. Simplicity
The MVP should favor clarity and speed of iteration over architectural complexity.

### NFR2. Grounding
Core calculations and evidence generation should be deterministic and inspectable.

### NFR3. Transparency
The system should surface product-visible intermediate artifacts such as:
- schema and profile summary,
- analysis plan,
- executed analytical path,
- evidence summaries,
- branch decisions,
- caveats and confidence notes.

### NFR4. Modularity
The implementation should separate:
- UI,
- controller and orchestration,
- tools,
- synthesis logic,
- critic logic,
- artifact generation.

### NFR5. Local-First Development
The MVP should run locally with minimal setup.

### NFR6. Controlled Scope
The codebase should avoid premature optimization, enterprise assumptions, and unnecessary infrastructure.

---

## 12. Success Criteria

The MVP is successful if it can reliably demonstrate the following end-to-end flow:

1. user uploads a dataset,
2. user asks a natural-language business question,
3. system profiles the dataset and schema,
4. system plans a grounded analysis path,
5. system explores the data through bounded tools,
6. system produces tables, charts, and insight summaries,
7. system proposes at least one meaningful branch or next direction,
8. user selects a branch,
9. system completes the selected follow-up analysis,
10. system critiques weak conclusions,
11. system generates a coherent executive-style final brief.

Additional success indicators:
- the workflow is understandable in a live demo,
- the final artifact looks useful and intentional,
- the product feels more agentic and BI-like than a generic CSV chatbot,
- the outputs are clearly grounded in evidence rather than pure LLM narration.

---

## 13. Technical Direction

### Initial Stack
- Python
- Streamlit
- Pandas
- LangGraph or similarly lightweight staged orchestration
- local file storage and/or SQLite only if needed
- markdown or HTML artifact generation

### Why This Stack
- fast local iteration
- low setup overhead
- strong fit for a portfolio-first project
- good support for tool-grounded analytics workflows
- sufficient orchestration without requiring production infrastructure

This may evolve later, but the MVP should remain lightweight.

---

## 14. Product Principles

The application should follow these principles:

### 14.1 Natural Language In, Bounded Tools Underneath
Allow broad question intake, but route execution into deterministic data tools.

### 14.2 Do Not Hide Important Analytical Choices
If a meaningful next analytical direction could change the story, surface it.

### 14.3 Do Not Present Unchecked Conclusions as Final
Major outputs should pass through a critic or audit layer.

### 14.4 Ground Claims in Evidence
The system should show tables, comparisons, and chart-backed support for key claims.

### 14.5 Prefer Bounded Intelligence Over Fake Autonomy
The MVP should guide and structure analysis, not pretend to be an unlimited autonomous BI system.

### 14.6 Build for Demonstrability
The product should be easy to explain and walkthrough in interviews.

---

## 15. Risks and Open Questions

### Risks
- scope creep into a full BI platform
- over-reliance on free-form LLM behavior instead of grounded tools
- too much orchestration complexity too early
- weak branching if the system does not propose meaningful next cuts
- shallow insights if the tool layer is too limited

### Open Questions
- how broad should natural-language question coverage be in v1?
- how many branch patterns are needed for a compelling MVP?
- how many iterative analysis turns should the MVP allow before producing the final brief?
- when, if ever, should lightweight local persistence be added?

Current recommendation:
- accept natural-language questions broadly,
- keep execution bounded to a small deterministic tool set,
- optimize around one strong hero dataset and walkthrough,
- keep persistence minimal,
- defer connectors and platform features.

---

## 16. Future Directions

Potential future enhancements:
- additional analysis tools and richer branching patterns
- richer memory of previous decisions and metric definitions
- warehouse or document connectors
- semantic-layer or metric-definition support
- richer artifact generation such as slide decks or executive summaries
- better frontend and multi-session support
- evaluation harnesses and benchmarking

---

## 17. MVP Summary

Decision Intelligence Copilot v1 is a lightweight, local-first, agentic BI copilot for tabular data.

Its promise is:

> Help a user ask a natural-language business question about a CSV, explore the data through grounded tools, steer important analytical directions, critique weak interpretations, and leave with a decision-ready brief.

The MVP should prioritize:
- grounded analytics,
- human-steerable workflow,
- bounded tool execution,
- analytical transparency,
- scoped implementation,
- demo readiness.

Everything else is secondary.
