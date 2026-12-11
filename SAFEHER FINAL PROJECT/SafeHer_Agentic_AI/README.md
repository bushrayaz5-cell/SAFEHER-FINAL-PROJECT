# SafeHer AI - Agentic AI starter

This is a staged starter based on the supplied SafeHer CrewAI project. It adds a Streamlit UI, FastAPI API, LangGraph route workflow, custom MCP server/client, ChromaDB + HuggingFace embeddings, and a small Agentic RAG workflow.

## Important limitations
- Route A/Route B and emergency-facility entries are synthetic demo placeholders, not live route data or real facilities.
- The risk score is an illustrative formula, not a validated safety prediction.
- RAG answers are restricted to uploaded PDF content; without relevant documents it should say it does not know.
- LangSmith is optional and requires a user-provided API key.

## Requirements
Use Python 3.11 (recommended) or Python 3.12. Do not use Python 3.14 for this dependency set.

## Windows PowerShell setup
1. Open this folder in VS Code.
2. Create environment: `py -3.11 -m venv .venv`
3. Activate: `.\.venv\Scripts\Activate.ps1`
4. Install: `python -m pip install --upgrade pip` then `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and add your new Groq key. Never commit `.env`.

## Run locally (two terminals)
Terminal 1: `uvicorn backend.main:app --reload`
Terminal 2: `streamlit run app.py`
Open `http://localhost:8501`. API docs: `http://127.0.0.1:8000/docs`.

## Test
`pytest -q`

## MCP server test
The FastAPI route workflow launches `mcp_server/server.py` over stdio via `backend/mcp_client.py`. No separate terminal is needed for the MCP server during normal use.

## LangSmith
Set `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY=...`, and `LANGSMITH_PROJECT=SafeHer-AI` in `.env` to enable tracing.

## Docker
After local setup and adding `.env`, run `docker compose up --build`. Open `http://localhost:8501`.


## Map-based route planner
The Streamlit UI uses OpenStreetMap tiles, Nominatim for user-triggered place geocoding, and the OSRM public demo API for driving route geometry, distance and duration. Set `MAP_CONTACT_EMAIL` in `.env` to your contact email for the Nominatim User-Agent. Geocoding results are cached and requests are throttled. Do not add autocomplete or bulk geocoding. Public Nominatim and OSRM services are for light demo use and have no production SLA. For production, use a managed provider or self-hosted services. A road route is not a safety guarantee, and demo safety scores/facility placeholders remain synthetic.
