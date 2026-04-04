# Decki

Decki is a chat-first analytical workspace for tabular data.

It lets you upload a CSV, explore the dataset conversationally, run grounded SQL analysis over a DuckDB-backed working table, apply guarded transformations, inspect evidence artifacts, and iterate inside a persistent multi-turn workspace.

![Decki analytical workspace](./.github/assets/decki.png)

## What It Does

- Upload a CSV and create a fresh analytical workspace session
- Keep a persistent conversation with active specialist ownership across turns
- Analyze data through validated DuckDB SQL instead of free-form LLM reasoning
- Preserve working-table versions separately from the immutable source dataset
- Package query results into evidence tables, inspector artifacts, and inline previews
- Generate grounded findings, a current thesis, and structured analytical follow-ups

## Why It Is Different

Decki is not a generic "chat with your CSV" demo.

The application is built around a workspace model:

- `data_prep` handles dataset understanding and working-table changes
- `analysis` handles read-only SQL analysis and grounded findings
- the backend persists workspace state, query history, evidence artifacts, findings, handoffs, and conversation state
- the frontend renders that workspace directly through a typed view-model layer

The result is closer to an analytical copilot than a one-shot chatbot.

## Current MVP

The current MVP includes:

- Next.js analytical workspace UI under [`frontend/`](./frontend)
- Python backend API under [`src/api/`](./src/api)
- DuckDB-backed source and working dataset model
- Structured SQL request validation and execution
- Read-only previews and inline table rendering
- Evidence inspector, SQL trace, and findings rail
- On-demand session creation from uploaded CSVs

## Stack

- Next.js App Router
- TypeScript
- shadcn/ui
- Python
- FastAPI
- DuckDB
- LangGraph / LangChain
- OpenAI-compatible chat model API

## Run Locally

### 1. Backend

```bash
cd decai
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
export OPENAI_API_KEY=your_key_here
uvicorn backend_api:app --reload --host 127.0.0.1 --port 8000
```

Optional model configuration:

```bash
export DECISION_COPILOT_API_MODEL=gpt-4.1-mini
export DECISION_COPILOT_MODEL_PROVIDER=openai
export DECISION_COPILOT_API_BASE_URL=
```

### 2. Frontend

```bash
cd decai/frontend
npm install
DECKI_BACKEND_URL=http://127.0.0.1:8000 npm run dev
```

Then open [http://127.0.0.1:3000](http://127.0.0.1:3000).

## Suggested Demo Flow

Use [`data/hero_retail.csv`](./data/hero_retail.csv) and try prompts like:

- `What is this dataset about?`
- `Show me 3 rows from the table`
- `Can we create a profitability ratio column?`
- `Analyze revenue over time`
- `Which regions look strongest and why?`

## Repository Structure

- [`frontend/`](./frontend): Next.js workspace UI
- [`src/api/`](./src/api): backend API and session orchestration
- [`src/app/`](./src/app): controller/runtime integration
- [`src/swarm/`](./src/swarm): specialist agents, tools, and runtime wiring
- [`src/tools/`](./src/tools): DuckDB workspace and evidence utilities
- [`tests/`](./tests): backend and workflow tests

## Current Status

This repository is currently at a strong MVP stage:

- the end-to-end analytical workspace works
- backend and frontend are integrated
- grounded query/evidence/finding loops are in place
- the main remaining work is product polish, stronger critique/trust behavior, and persistence hardening

## Notes

Internal planning and architecture markdown files used to develop the MVP are intentionally kept out of the public repository state. The public repo is meant to stay focused on the runnable product, setup, and code.
