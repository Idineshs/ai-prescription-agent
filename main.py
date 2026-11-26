import traceback
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

load_dotenv(override=True)

from agent import analyze_prescription_instruction
from database import (
    create_prescription,
    get_all_medicines,
    get_all_prescriptions,
    init_db,
    search_medicines,
)
from schemas import (
    AnalyzeRequest,
    ConfirmPrescriptionRequest,
    PrescriptionDraft,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Database-Grounded Medicine Prescription Agent",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
def serve_frontend():
    return FileResponse("static/index.html")


@app.get("/api/medicines")
def list_medicines(q: str | None = None):
    if q and q.strip():
        return {"medicines": search_medicines(q)}
    return {"medicines": get_all_medicines()}


@app.get("/api/prescriptions")
def list_prescriptions():
    return {"prescriptions": get_all_prescriptions()}


@app.post("/api/prescriptions/analyze", response_model=PrescriptionDraft)
def analyze_prescription(payload: AnalyzeRequest):
    try:
        return analyze_prescription_instruction(
            patient_name=payload.patient_name,
            instruction=payload.instruction,
        )
    except Exception as exc:
        traceback.print_exc()
        err_text = str(exc)
        if "503" in err_text or "UNAVAILABLE" in err_text:
            raise HTTPException(
                status_code=503,
                detail="Gemini is temporarily experiencing high demand. Please try again in a few seconds.",
            )
        raise HTTPException(status_code=500, detail=err_text)


@app.post("/api/prescriptions/confirm")
def confirm_prescription(payload: ConfirmPrescriptionRequest):
    try:
        record = create_prescription(
            patient_name=payload.patient_name,
            medicine_id=payload.medicine_id,
            dosage=payload.dosage_instructions,
            quantity=payload.quantity,
            start_date=payload.start_date,
        )
        return {
            "message": "Prescription dispatched to pharmacy.",
            "prescription": record,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc))