import json
import os
import time
from datetime import date

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent

from database import search_medicines
from schemas import PrescriptionDraft


@tool
def lookup_pharmacy_inventory(query: str) -> str:
    """
    Search the local pharmacy SQLite database by brand name or generic name.
    Returns matching medicines with medicine_id, brand_name, generic_name, strength, form, and stock_available.
    Always call this tool before proposing any prescription.
    """
    results = search_medicines(query)
    if not results:
        return json.dumps({"status": "NOT_FOUND", "matches": []})
    return json.dumps({"status": "FOUND", "matches": results})


def _make_llm(model_name: str, api_key: str) -> ChatGoogleGenerativeAI:
    kwargs: dict = {
        "model": model_name,
        "timeout": 30,
        "max_retries": 1,
        "google_api_key": api_key,
    }
    # Avoid fixed-sampling warnings/errors on newer Gemini models
    if "4-" not in model_name:
        kwargs["temperature"] = 0.0
    return ChatGoogleGenerativeAI(**kwargs)


def analyze_prescription_instruction(patient_name: str, instruction: str) -> PrescriptionDraft:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    today_str = date.today().isoformat()
    weekday_str = date.today().strftime("%A")

    system_prompt = f"""
You are a strict, database-grounded clinical prescription assistant.
Today's date is {today_str} ({weekday_str}).

CRITICAL RULES & GUARDRAILS:
1. NEVER hallucinate or prescribe a medicine that is not returned by `lookup_pharmacy_inventory`.
2. ALWAYS call `lookup_pharmacy_inventory` first using the medicine name mentioned in the user's request.
3. RESOLVE DATES: Convert relative dates like "today", "tomorrow", "next Monday", or weekday names into strict `YYYY-MM-DD` format using today's date ({today_str}).
4. OUT-OF-STOCK GENERIC FALLBACK:
   - If the requested brand has `stock_available == 0` (or less than the requested quantity), extract its `generic_name` from the tool result and call `lookup_pharmacy_inventory` again using that `generic_name`.
   - If an in-stock generic equivalent with sufficient stock is found, select that in-stock `medicine_id`, set `is_valid_in_db = True`, and clearly explain the generic substitution in `agent_note`.
   - If neither the brand nor any generic equivalent has enough stock, set `is_valid_in_db = False`, `medicine_id = None`, and explain why in `agent_note`.
5. UNKNOWN MEDICINE:
   - If `lookup_pharmacy_inventory` returns no matches at all, set `is_valid_in_db = False`, `medicine_id = None`, and explain in `agent_note` that the medicine is not in the formulary.
6. Ensure `quantity` is a positive integer extracted from the prompt (default to 1 only if not specified).
"""

    models_to_try = ["gemini-4-hydrogen", "gemini-3.8-flash"]
    last_exc: Exception | None = None
    user_message = f"Patient Name: {patient_name}\nPrescription Instruction: {instruction}"

    for model_name in models_to_try:
        for attempt in range(2):
            try:
                llm = _make_llm(model_name=model_name, api_key=api_key)
                react_agent = create_react_agent(
                    model=llm,
                    tools=[lookup_pharmacy_inventory],
                    prompt=SystemMessage(content=system_prompt),
                )
                agent_out = react_agent.invoke(
                    {"messages": [HumanMessage(content=user_message)]},
                    config={"recursion_limit": 8},
                )
                final_text = agent_out["messages"][-1].content

                structurer = llm.with_structured_output(PrescriptionDraft)
                draft = structurer.invoke(
                    [
                        SystemMessage(
                            content=(
                                f"Today is {today_str} ({weekday_str}). Convert the prescription analysis below "
                                "into a strict PrescriptionDraft object. Do not invent medicine_id or stock status "
                                "beyond what was verified in the analysis."
                            )
                        ),
                        HumanMessage(content=str(final_text)),
                    ]
                )
                return draft
            except Exception as exc:
                last_exc = exc
                err_text = str(exc)
                is_transient = (
                    "503" in err_text
                    or "UNAVAILABLE" in err_text
                    or "429" in err_text
                )
                if is_transient and attempt == 0:
                    time.sleep(2)
                    continue
                if is_transient:
                    break
                raise

    raise last_exc if last_exc else RuntimeError("Gemini request failed.")