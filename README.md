# Decision Intelligence Copilot

API-backed agentic BI MVP for one uploaded CSV at a time.

## Local Setup

Create and activate a local virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies into the virtual environment:

```bash
python3 -m pip install -r requirements.txt
```

Configure an API-backed LangChain chat model:

- set `OPENAI_API_KEY`
- optional model override: `DECISION_COPILOT_API_MODEL`
- optional provider override: `DECISION_COPILOT_MODEL_PROVIDER`
- optional base URL override: `DECISION_COPILOT_API_BASE_URL`

Example:

```bash
export OPENAI_API_KEY=your_key_here
export DECISION_COPILOT_API_MODEL=gpt-4.1-mini
```

Run the app:

```bash
streamlit run app.py
```

For a canonical demo dataset, use [data/hero_retail.csv](/Users/saatwik/Desktop/decai/data/hero_retail.csv) with the question:

> Why did profit decline last quarter, what are the main drivers, and where should we investigate first?
