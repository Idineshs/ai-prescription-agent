# System Architecture & Engineering Notes

## 1. System Architecture

```text
+-------------------------------------------------------------------------+
|                           Browser Frontend                              |
|                          (static/index.html)                            |
|  - Search & browse pharmacy stock    - Submit prescription instructions   |
|  - Inspect verified draft & notes    - Confirm & dispatch prescription    |
+------------------------------------+------------------------------------+
                                     | HTTP / JSON
                                     v
+-------------------------------------------------------------------------+
|                        FastAPI Web & API Layer                          |
|                               (main.py)                                 |
|  - Lifespan startup -> init_db()     - GET /api/medicines               |
|  - load_dotenv(override=True)        - GET /api/prescriptions           |
|  - GET / (serves static/index.html)  - POST /api/prescriptions/analyze  |
|  - Error mapping (400/429/503/500)   - POST /api/prescriptions/confirm  |
+------------------+-----------------------------------+------------------+
                   |                                   |
                   | Patient + Instruction             | Confirmed Draft
                   v                                   v
+-----------------------------------+   +---------------------------------+
|      LangGraph Agent Layer        |   |        SQLite Data Layer        |
|            (agent.py)             |   |          (database.py)          |
|  - Injects current date & weekday |   |  - Medicines stock table        |
|    into system guardrails         |   |  - Prescriptions audit/log      |
|  - ReAct loop + @tool             |   |  - Search & stock deduction     |
|    lookup_pharmacy_inventory      |   +----------------+----------------+
|  - Out-of-stock generic fallback  |                    ^
|  - Structured PrescriptionDraft   |                    |
+------------------+----------------+                    |
                   |                                     |
                   +----------> search_medicines() ------+
                   |
                   v
+-----------------------------------+
|         Google Gemini API         |
|  - Tool selection & reasoning     |
|  - Structured output generation   |
+-----------------------------------+

**##4. Future Updates**
Status: Currently under construction.

Multi-Medicine Prescriptions (Fixing Current Single-Drug Limitation): Today, the prescription flow processes only one drug at a time per instruction—passing multiple medicines in a single prompt behaves like a bug/limitation in the current release and only captures a single medication. The next version will parse multiple medicines in one order, validate stock and generic substitutions for each item independently, and deduct stock across all confirmed medicines.

Structured Dosing Frequency Notation (1-0-0, 0-0-1, 1-1-1, etc.): Add support for standard morning–afternoon–night dosing patterns (such as 1-0-0, 0-0-1, 1-1-1, and related schedules) so the agent interprets frequency notation accurately, displays clear dosing schedules in the draft and prescription log, and calculates total quantities consistently.