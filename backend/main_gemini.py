"""
main_gemini.py — Guard Rails Agent using Google Gemini
=======================================================
Run with: uvicorn main_gemini:app --reload --port 8000
"""

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import google.generativeai as genai
import os, json, re

from entitlement_service import check_entitlement
from trade_service import get_trade
from prompts import GUARD_RAILS_PROMPT

# ---------------------------------------------------------------------------
# Gemini setup
# ---------------------------------------------------------------------------
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel(
    model_name="gemini-2.0-flash",
    system_instruction=GUARD_RAILS_PROMPT,
)

app = FastAPI(title="Guard Rails Agent — Gemini")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class QueryRequest(BaseModel):
    email:     str
    message:   str
    caller_id: str = "ui"

class QueryResponse(BaseModel):
    intent:            str
    status:            str
    message:           str
    trade:             dict | None = None
    caller_id:         str = "ui"
    model_used:        str = "gemini-2.0-flash"

# ---------------------------------------------------------------------------
# Helper — call Gemini and parse response
# ---------------------------------------------------------------------------
def call_llm(user_message: str) -> dict:
    response = model.generate_content(user_message)
    raw = re.sub(r"```json|```", "", response.text.strip()).strip()
    json_match = re.search(r'\{.*\}', raw, re.DOTALL)
    if json_match:
        return json.loads(json_match.group())
    raise ValueError(f"Could not parse LLM response: {raw}")

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/health")
def health():
    return {"status": "ok", "model": "gemini-2.0-flash", "agent": "guard_rails"}


@app.post("/run", response_model=QueryResponse)
def run(req: QueryRequest):
    print(f"\n[GEMINI AGENT] caller={req.caller_id} | user={req.email} | msg={req.message}")

    # Step 1 — Entitlement check
    entitlement = check_entitlement(req.email)
    if not entitlement["has_access"]:
        return QueryResponse(
            intent="access_denied",
            status="access_denied",
            message=entitlement["message"],
            caller_id=req.caller_id,
        )

    # Step 2 — Guard rails via Gemini
    try:
        classified = call_llm(req.message)
    except Exception as e:
        print(f"[GEMINI AGENT] LLM error: {e}")
        return QueryResponse(intent="error", status="error", message=str(e), caller_id=req.caller_id)

    intent   = classified.get("intent")
    trade_id = classified.get("trade_id")
    reply    = classified.get("reply")
    reason   = classified.get("reason")

    # Step 3 — Handle each intent
    if intent == "greeting":
        return QueryResponse(intent=intent, status="ok", message=reply, caller_id=req.caller_id)

    if intent == "philosophical":
        return QueryResponse(intent=intent, status="ok", message=reply, caller_id=req.caller_id)

    if intent == "off_topic":
        return QueryResponse(intent=intent, status="off_topic", message=reason, caller_id=req.caller_id)

    if intent == "trade_query" and trade_id:
        trade = get_trade(trade_id)
        if trade:
            return QueryResponse(intent=intent, status="success", message=f"Trade {trade_id} found.", trade=trade, caller_id=req.caller_id)
        else:
            return QueryResponse(intent=intent, status="not_found", message=f"Trade ID {trade_id} not found.", caller_id=req.caller_id)

    return QueryResponse(intent="unknown", status="error", message="Could not process request.", caller_id=req.caller_id)
