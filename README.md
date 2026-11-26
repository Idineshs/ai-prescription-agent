# Database-Grounded Medicine Prescription Agent

A clinical pharmacy prescription assistant built with **FastAPI**, **SQLite**, **LangChain / LangGraph**, **Pydantic**, and a lightweight **HTML/CSS/JS** web interface (`static/index.html`). It grounds prescription drafting in live pharmacy inventory, handles out-of-stock generic substitutions, resolves relative dates, and deducts stock upon confirmation.

## Architecture & Modules

* **`main.py`** — FastAPI application entry point, lifespan database initialization, frontend route (`/`), inventory/prescription endpoints, and HTTP error handling (`400`, `429`, `503`, `500`).
* **`agent.py`** — LangGraph ReAct agent and `lookup_pharmacy_inventory` tool enforcing database grounding, relative date resolution (`YYYY-MM-DD`), generic fallback logic, and structured `PrescriptionDraft` output.
* **`database.py`** — SQLite initialization, seeding, inventory lookup, prescription creation, and stock deduction.
* **`schemas.py`** — Pydantic models (`AnalyzeRequest`, `ConfirmPrescriptionRequest`, `PrescriptionDraft`) for request validation and structured agent output.
* **`static/index.html`** — Clinical web UI for searching stock, analyzing prescription instructions, reviewing verified drafts, and dispatching prescriptions.

## Current Setup & Running Locally

1. **Create and activate a virtual environment, then install dependencies:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install fastapi uvicorn python-dotenv pydantic langchain langchain-google-genai langgraph


   Builder Note & Privacy Disclaimer: Built by Dinesh—a Data Engineer who started out in System Administration and learns new technologies hands-on out of genuine curiosity, experimenting with agentic workflows alongside Claude and Gemini. This repository is a local Proof of Concept (PoC) intended strictly for testing with synthetic/fictional data. Never record real customer Personally Identifiable Information (PII), policy numbers, or confidential company details using public API endpoints.