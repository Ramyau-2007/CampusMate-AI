# CampusMate — TECHNOPIA 2.0

CampusMate is an AI-powered university campus helpdesk built for the TECHNOPIA 2.0 competition. Students can ask natural-language questions about academics, examinations, placements, hostel life, library services, administration, and university events. Each query is sent to Groq's `openai/gpt-oss-20b` model with the supplied campus information as context.

## Problem statement

Students often need quick, clear guidance about university services and processes. CampusMate provides a single conversational interface to the official campus information. It is designed to say when a requested fact is missing rather than inventing dates, policies, fees, timings, or contacts.

> **Knowledge-base note:** [`campus_information.md`](campus_information.md) contains the sample facts supplied in the competition problem statement. It is labeled as sample information, not a complete official university policy. The sample does not provide exact examination dates, attendance percentages, library timings, contact details, fees, or other specific rules.

## Features

- Natural-language campus questions with a conversational history.
- Groq model responses grounded in a local university knowledge base.
- Explicit handling for unavailable information and missing API configuration.
- No hardcoded API keys; `.env` is ignored by Git.
- Warm ivory, coral, and sage interface with topic shortcuts, suggested questions, and clear-chat control.
- User-friendly handling of API and network errors.

## Technologies

- Python and Streamlit
- Groq Python SDK
- `openai/gpt-oss-20b`
- `python-dotenv`

## Architecture

1. `app.py` renders the Streamlit interface and maintains chat history.
2. `knowledge_base.py` loads `campus_information.md` from the project folder.
3. `ai_engine.py` sends the system instructions, campus context, and conversation to Groq on every student query.
4. The system instructions require the model to mark missing facts as unavailable and prohibit unsupported university-specific claims.

## Groq AI integration

The app uses the Groq SDK's chat completions API with `GROQ_MODEL` (default `openai/gpt-oss-20b`). The key is loaded from the local environment using `python-dotenv`. When the key is missing, the app remains open and explains how to configure it. No static question/answer lookup is used: each submitted query is processed by the model.

## Setup

Requires Python 3.10 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Open `.env` and set `GROQ_API_KEY` to your Groq API key. Keep `.env` private; it is excluded by `.gitignore`. Set `GROQ_MODEL=openai/gpt-oss-20b`.

The included `campus_information.md` contains only the sample competition facts. Do not add unverified university details.

## Run

```powershell
streamlit run app.py
```

Streamlit prints a local URL (usually `http://localhost:8501`) to open in a browser.

## Project files

- `app.py` — interface and chat flow
- `ai_engine.py` — Groq integration and answer-grounding instructions
- `knowledge_base.py` — campus information loader
- `campus_information.md` — editable official information source
- `requirements.txt` — Python dependencies
- `.env.example` — safe environment-variable template
- `.gitignore` — excludes secrets and generated files
