# © 2026 Dinesan Salimkumar. All rights reserved for original contributions.
from contextlib import asynccontextmanager
from datetime import date
from secrets import token_urlsafe
from time import monotonic
from threading import Lock
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import database as db
from agent import parse, match

load_dotenv()
pending = {}
lock = Lock()


class Analyze(BaseModel):
    instruction: str = Field(min_length=3, max_length=180)
    use_ai: bool = False


class Confirm(BaseModel, extra="forbid"):
    token: str


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield


app = FastAPI(title="ClinicalRx • Inventory simulation", lifespan=lifespan)


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.get("/api/medicines")
def inventory(q: str = ""):
    return {"medicines": db.search_medicines(q) if q else db.get_all_medicines()}


@app.get("/api/prescriptions")
def history():
    return {"prescriptions": db.get_all_prescriptions()}


@app.post("/api/prescriptions/analyze")
def analyze(data: Analyze):
    try:
        req = parse(data.instruction, data.use_ai)
    except Exception:
        raise HTTPException(422, "Check the request format or optional Gemini settings.") from None
    try:
        med = match(data.instruction, req)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    token = token_urlsafe()
    with lock:
        now = monotonic()
        for old in list(pending):
            if pending[old][0] < now:
                pending.pop(old)
        if len(pending) >= 200:
            raise HTTPException(429, "Too many pending requests.")
        pending[token] = now + 300, med["medicine_id"], req.quantity
    return dict(token=token, brand=med["brand_name"], quantity=req.quantity)


@app.post("/api/prescriptions/confirm")
def confirm(data: Confirm):
    with lock:
        row = pending.pop(data.token, None)
    if not row or row[0] < monotonic():
        raise HTTPException(409, "Draft expired or already used.")
    try:
        return db.create_prescription(data.token, "DEMO", row[1], "Inventory only",
                                      row[2], date.today().isoformat())
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
