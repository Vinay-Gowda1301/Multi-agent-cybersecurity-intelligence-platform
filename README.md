# Cybersecurity Intelligence & Compliance Platform — Capstone 2

A local-first, evidence-grounded cybersecurity research and preliminary assessment application built on the Capstone-1 RAG foundation.

## Included capabilities

- Seven cooperating agent roles: supervisor, policy research, threat intelligence, control mapping, risk assessment, report generation and verification.
- LangGraph workflow with SQLite checkpoint persistence and a human approval interrupt.
- Hybrid semantic + BM25 retrieval with fallback to the original semantic retriever.
- ChromaDB knowledge base with source/page metadata.
- Upload and incremental indexing of text-extractable PDF policies and standards.
- Public NIST NVD CVE lookup and CISA Known Exploited Vulnerabilities search.
- Streamlit dashboard, agent trace, evidence inspection, assessment history and Markdown report export.
- Voice input using microphone recording + OpenAI Whisper transcription; voice playback using OpenAI text-to-speech.
- Evaluation targets and operational limitations documented in the UI.

## Requirements

- macOS, Windows or Linux
- Python 3.13 recommended
- OpenAI API key with access to embeddings, chat completions, audio transcription and speech generation
- Internet connection for OpenAI and public threat-intelligence lookups

## Setup on macOS

```bash
cd ~/Generative_AI/cybersec_policy_assistant_capstone2
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-capstone2.txt
cp .env.capstone2.example .env.capstone2
```

Open `.env.capstone2` and set:

```env
OPENAI_API_KEY=your_real_key_here
OPENAI_CHAT_MODEL=gpt-4o-mini
DATABASE_URL=sqlite:///./data/capstone2_history.db
```

Do not share or commit your real API key. The application also reads `.env` if you already keep the key there.

## Build / refresh the original knowledge base

The supplied project archive includes the processed chunks JSON and the original PDFs. If the Chroma vector store is not present, run:

```bash
python build.py
```

This generates embeddings and can incur OpenAI API charges. Do not run it unnecessarily if your existing Chroma database is already populated.

## Run the browser application

```bash
streamlit run app_capstone2.py
```

Open the Local URL printed by Streamlit, usually `http://localhost:8501`.

## Voice features

1. Open **AI Investigation**.
2. Record a question using **Record your question**.
3. Select **Transcribe voice** and review/edit the resulting text.
4. Run the agent workflow only after confirming the transcription.
5. After the report is finalised, select **Listen to report summary** for spoken output.

Microphone permission is required. Audio transcription and speech generation use OpenAI APIs and may incur usage charges. Browser microphone capture is generally best supported in current Chrome/Edge; local loopback origins such as `localhost` are treated as secure contexts by modern browsers.

## Notes and limitations

- The workflow is a research prototype, not a compliance certification product or an autonomous security scanner.
- CISA KEV and NVD are public feeds; verify CVE applicability against vendor advisories and the organisation's actual asset inventory.
- PDF upload supports text-extractable PDFs. Scanned/image-only PDFs need OCR first.
- Uploaded PDF vectors are added to ChromaDB. This build intentionally does not expose destructive vector deletion because safe deletion needs per-document vector ownership and collision management.
- SQLite is the default local database. PostgreSQL can be configured with a SQLAlchemy-compatible `DATABASE_URL` for later deployment.
- Keep `.env`, `.env.capstone2`, uploaded sensitive documents, SQLite files and `data/chroma/` out of Git.
- For production, add authentication/role-based access, secret management, backups, rate limiting, audit logging, tenant isolation and persistent storage before exposing the service publicly.

## Project structure

```text
app_capstone2.py                 Streamlit dashboard
capstone2/agents/                Seven agent roles
capstone2/graph/                 LangGraph workflow and checkpointing
capstone2/tools/                 RAG, threat intelligence, PDF indexing
capstone2/database/              Assessment history
src/                             Capstone-1 ingestion, retrieval and generation
evaluation/                      Test questions and evaluation utilities
data/raw/                        Original reference PDFs
data/processed/                  Extracted chunks
```
