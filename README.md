# ClinicalRx · Simulated inventory review

**Dinesan Salimkumar** · [GitHub](https://github.com/Idineshs) · [LinkedIn](https://www.linkedin.com/in/idineshs/)

**Portfolio prototype under active development.** ClinicalRx lets a reviewer preview and confirm stock reservations for fictional medication brands. Use synthetic requests only.

Two operators each request eight packs when only twelve remain. Both previews can pass. The first confirmation leaves four packs, so the second must fail. This local FastAPI demo tests that distinction between preview and confirmation.

![Fictional inventory and local reservation history](demo.png)

```mermaid
flowchart LR
  A[Fictional request] --> B[Local parser or optional Gemini]
  B --> C[Check exact demo brand and stock]
  C --> D[Review draft]
  D --> E[Single use confirmation]
  E --> F[SQLite write transaction] --> G[Simulation history]
```

## Walkthrough

After setup run `python -m uvicorn main:app --host 127.0.0.1`. Open http://127.0.0.1:8000 and review **Reserve DemoBlue quantity 2**. Confirm once. On a fresh database the balance drops from 12 to 10. Try DemoGold to see an out-of-stock rejection. Explore the endpoints at /docs.

The default local grammar is **Reserve BRAND quantity N** with 1–99 packs. Optional Gemini mode extracts a fictional brand and quantity from text. Copy `.env.example` to `.env` and set the Google API key and a model supporting structured JSON. Selecting Gemini sends input to Google. Review extracted values before confirming.

[Confirmation](main.py) consumes a five-minute draft. The [database transaction](database.py) rechecks stock under a write lock and inserts history together with the deduction. A rejected request needs a fresh preview. [Tests](test_api.py) cover replay, stale inventory, rejected requests and expiry.

## Scope

This revision uses invented stock, replaces the original agent loop with a constrained parser and optional model extraction, and records only local simulations. No clinical advice, dosing, substitutions, prescription issuance or pharmacy transmission. Never enter real patient data. Run a single local worker. Drafts live in memory and confirmed records persist in simulation.db. There is no authentication or multi-user isolation.

## Setup on macOS or Linux

Use Python 3.12 in this directory. These checks run without external service credentials.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
```

## Future work

Potential next steps include persistent review drafts and a clearer reservation history.

## Authorship

© 2026 Dinesan Salimkumar. All rights reserved for original contributions. Please credit the author and do not present this project as your own. ChatGPT assisted with this portfolio revision, implementation and testing. Third-party materials retain their own terms.
