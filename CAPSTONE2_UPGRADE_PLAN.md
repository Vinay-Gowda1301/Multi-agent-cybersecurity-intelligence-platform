# Capstone-2 Upgrade: Advanced Cybersecurity Intelligence & Compliance Automation

## What this upgrade includes
- Seven-role LangGraph workflow: supervisor, policy researcher, threat intelligence, control mapper, risk assessor, report generator, verifier.
- Hybrid retrieval integration with semantic fallback to the existing Capstone-1 retriever.
- Public CISA Known Exploited Vulnerabilities feed and NVD CVE API connector.
- Human approval pause/resume using LangGraph `interrupt` and SQLite checkpoints.
- Long-term assessment history using PostgreSQL when `DATABASE_URL` is configured; local SQLite fallback otherwise.
- Streamlit dashboard with agent trace, evidence view, approval controls and Markdown report download.
- Starter retrieval metrics and evaluation test cases.

## Important implementation notes
This is a runnable development scaffold, not a validated production security product. The workflow currently executes specialist agents in a fixed sequence after supervisor classification; conditional supervisor routing, parallel fan-out, iterative verifier repair, authentication/authorization, multi-tenant isolation, robust database migrations, upload scanning, and comprehensive evaluation remain future hardening tasks. The seven roles are separate graph nodes, not seven independent autonomous services.

CISA KEV is queried as a public catalogue. The connector currently filters downloaded KEV entries by query terms; it does not claim complete threat coverage. NVD lookup is available for a specific CVE ID. Add an NVD API key for improved rate limits.

## Setup
1. Keep the original Capstone-1 folder as backup.
2. Create/activate a Python 3.13 virtual environment.
3. Install: `pip install -r requirements-capstone2.txt`.
4. Copy `.env.capstone2.example` to `.env.capstone2` and set `OPENAI_API_KEY`. Never commit secrets.
5. Ensure `data/chroma` exists and contains the existing vector store. If absent, run `python build.py` (requires API key and embedding usage).
6. Launch: `streamlit run app_capstone2.py`.

## PostgreSQL
For local SQLite history, no setup is required. For PostgreSQL, set `DATABASE_URL` to a SQLAlchemy psycopg URL such as `postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME`. Keep credentials in deployment secrets, never in Git. LangGraph execution checkpoints remain in local SQLite for this starter. For multi-instance production, move checkpoint storage to a shared durable backend and attach persistent storage or use a managed database-backed checkpointer.

## Deployment
Deploy Streamlit as a Render web service with build command `pip install -r requirements-capstone2.txt` and start command `streamlit run app_capstone2.py --server.address 0.0.0.0 --server.port $PORT`. Configure `OPENAI_API_KEY`, optionally `DATABASE_URL` and `NVD_API_KEY`. Ensure Chroma data is present via a persistent disk or rebuild during deployment. Render ephemeral filesystems do not guarantee persistence.

## Security and research limitations
- Do not upload confidential organisational policies until authentication, access controls, encryption, retention and tenant isolation are implemented.
- Treat all retrieved documents and web data as untrusted input; the model can still make mistakes.
- Human approval is required before final report release. This scaffold does not execute remediation or make changes to external systems.
- Risk ratings are qualitative model outputs and require expert validation.
- Record actual evaluation results; do not invent accuracy figures.
