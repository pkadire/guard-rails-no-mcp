"""
main_dblm.py — Guard Rails Agent using your org's DBLlm
=========================================================
Run with: uvicorn main_dblm:app --reload --port 8000
"""

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
import os, json, re

from entitlement_service import check_entitlement
from trade_service import get_trade
from prompts import GUARD_RAILS_PROMPT

# ---------------------------------------------------------------------------
# DBLlm config from .env
# ---------------------------------------------------------------------------
DBLM_URL            = os.getenv("DBLM_URL",           "https://mydev/api/llm/process")
DBLM_API_KEY        = os.getenv("DBLM_API_KEY",        "your_api_key")
DBLM_EMAIL          = os.getenv("DBLM_EMAIL",          "your_email@org.com")
DBLM_KANNON_ID      = os.getenv("DBLM_KANNON_ID",      "2010.216")
DBLM_CLASSIFICATION = os.getenv("DBLM_CLASSIFICATION", "Public")

app = FastAPI(title="Guard Rails Agent — DBLlm")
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
    intent:     str
    status:     str
    message:    str
    trade:      dict | None = None
    caller_id:  str = "ui"
    model_used: str = "DBLlm"

# ---------------------------------------------------------------------------
# Helper — call DBLlm and parse response
# ---------------------------------------------------------------------------
def call_llm(user_message: str) -> dict:
    """
    Calls your org's DBLlm API.
    System prompt is prepended to the message field since DBLlm
    uses a single 'message' field (no separate system field).
    """
    payload = {
        "email":               DBLM_EMAIL,
        "apiKey":              DBLM_API_KEY,
        "data_classification": DBLM_CLASSIFICATION,
        "message":             GUARD_RAILS_PROMPT + "\n\nUser message: " + user_message,
        "kannon_id":           DBLM_KANNON_ID,
    }
    resp = requests.post(DBLM_URL, json=payload, verify=False, timeout=60)
    resp.raise_for_status()
    raw = re.sub(r"```json|```", "", resp.text.strip()).strip()
    json_match = re.search(r'\{.*\}', raw, re.DOTALL)
    if json_match:
        return json.loads(json_match.group())
    raise ValueError(f"Could not parse DBLlm response: {raw}")

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/health")
def health():
    return {"status": "ok", "model": "DBLlm", "agent": "guard_rails", "endpoint": DBLM_URL}


@app.post("/run", response_model=QueryResponse)
def run(req: QueryRequest):
    print(f"\n[DBLM AGENT] caller={req.caller_id} | user={req.email} | msg={req.message}")

    # Step 1 — Entitlement check
    entitlement = check_entitlement(req.email)
    if not entitlement["has_access"]:
        return QueryResponse(
            intent="access_denied",
            status="access_denied",
            message=entitlement["message"],
            caller_id=req.caller_id,
        )

    # Step 2 — Guard rails via DBLlm
    try:
        classified = call_llm(req.message)
    except Exception as e:
        print(f"[DBLM AGENT] LLM error: {e}")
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
