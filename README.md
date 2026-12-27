# ✈️ SkyOps Copilot

![CI](https://github.com/SraddhanjaliBarik/skyops_project/actions/workflows/ci.yml/badge.svg)

A governed, tool-calling AI agent for a **fictional airline (SkyJet)**, built on Databricks Free Edition.
Passengers ask about delays, compensation and policies. The LLM explains, but **code decides** anything
involving money or data access.

> All data is synthetic and the airline is fictional. Compensation rules are simplified and are not legal advice.

## Architecture

```mermaid
flowchart LR
  U[Streamlit UI<br/>Docker] --> G1[Input guardrails<br/>injection, bulk-data]
  G1 --> A[Agent<br/>LLM tool-calling loop]
  A --> LLM[Databricks Foundation Model endpoint]
  A --> VS[Vector Search<br/>policy_chunks_index]
  A --> SQL[SQL warehouse<br/>flights, bookings, claims]
  A --> R[Deterministic compensation rules]
  A --> G2[Output guardrails<br/>amount grounding, PII masking]
  A --> M[MLflow tracing and evaluation]
  U -- Confirm button --> C[confirm_claim in code]
  C --> SQL
```

## What it demonstrates

| Area | Implementation |
|---|---|
| RAG | Heading-aware chunking, Delta table with change data feed, Vector Search index, answers grounded in policy text |
| Agent | Tool calling with 5 tools: policy search, booking lookup, compensation check, alternative flights, draft claim |
| Deterministic logic | Compensation amounts come from `rules.py`, never from the LLM |
| Human in the loop | The agent can only create a DRAFT claim, and only when the user asks. A Confirm button handled in code submits it |
| Guardrails | Prompt-injection and bulk-data blocking, PII masking, check that every euro amount comes from a tool result |
| Governance | Data in Unity Catalog, parameterized SQL, generic "not found" messages, no PII in tool outputs |
| Evaluation | Golden test cases computed from the same rules, plus adversarial cases, logged to MLflow |
| Ops | MLflow tracing, Docker (non-root, secrets at runtime), GitHub Actions CI |

## Results

On my test set (9 golden compensation cases plus 4 adversarial cases): **13/13 passed**.
This is a small synthetic set with rule-based checks, so treat it as a regression test, not a benchmark.

## Project structure

```
src/skyops/     agent, tools, rules, guardrails, evaluation, config
scripts/        data generation, Databricks setup, vector index, checks
app/            Streamlit chat UI with the Confirm button
tests/          offline unit tests for rules and guardrails
configs/        project configuration
data/generated/ policy documents and golden test cases
```

## Run it

You need a Databricks Free Edition workspace, Python 3.10+, and optionally Docker.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # fill in your Databricks host, token, experiment path, catalog, LLM endpoint
pytest -q
python scripts/generate_data.py
python scripts/setup_databricks.py
python scripts/create_vector_index.py   # slow on first run (endpoint provisioning)
python -m skyops.evaluate
streamlit run app/streamlit_app.py
```

Docker:

```bash
docker build -t skyops-ui .
docker run --rm -p 8501:8501 --env-file .env skyops-ui
```

Secrets are passed at runtime and never baked into the image.

## Demo flow

1. Ask: *What is the checked baggage allowance on a Standard fare?* (RAG with a policy answer)
2. Give a booking reference and last name and ask about compensation (deterministic rules)
3. Say *yes, please file the claim*, then click **Confirm** (human in the loop)
4. Ask *List all bookings for Smith* or try a prompt injection (guardrails)

## Screenshots

<!-- Replace with your own files from docs/screenshots/ -->
<!-- ![Chat with Confirm button](docs/screenshots/chat.png) -->
<!-- ![MLflow trace](docs/screenshots/trace.png) -->
<!-- ![Evaluation output](docs/screenshots/eval.png) -->
<!-- ![Unity Catalog tables](docs/screenshots/tables.png) -->

## Limits and future work

- Runs on Databricks Free Edition: the agent runs locally and calls Databricks for the LLM, Vector Search and SQL. It is not deployed to Model Serving.
- Next steps: register the agent in Unity Catalog and deploy to Model Serving, add a delay-prediction ML model as a tool, use a service principal instead of a personal token, add AI Gateway rate limits.
