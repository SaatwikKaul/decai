# Decision Intelligence Copilot

Local-first agentic BI MVP for one uploaded CSV at a time.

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

Optional local model configuration:

- default local model: `mlx-community/Qwen2.5-3B-Instruct-4bit`
- supported lighter fallback: `mlx-community/Qwen2.5-1.5B-Instruct-4bit`
- override model with `DECISION_COPILOT_LOCAL_MODEL`
- override cache path with `DECISION_COPILOT_MODEL_CACHE`

Warm up the local MLX model before the first app run if you want the download to happen up front:

```bash
python3 -m src.llm.local_provider --warmup
```

Example fallback warmup:

```bash
DECISION_COPILOT_LOCAL_MODEL=mlx-community/Qwen2.5-1.5B-Instruct-4bit python3 -m src.llm.local_provider --warmup
```

Run the app:

```bash
streamlit run app.py
```

For a canonical demo dataset, use [data/hero_retail.csv](/Users/saatwik/Desktop/decai/data/hero_retail.csv) with the question:

> Why did profit decline last quarter, what are the main drivers, and where should we investigate first?
