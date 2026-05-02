# Guard Rails Agent — Trade Investigator

Clean guard rails agent. No MCP. No LangChain.
FastAPI + LLM (Gemini or DBLlm) + mocked entitlement check.

---

## Project structure

```
guard-rails-v2/
├── backend/
│   ├── main_gemini.py          ← run this for Gemini
│   ├── main_dblm.py            ← run this for DBLlm
│   ├── entitlement_service.py  ← mocked entitlement API call
│   ├── trade_service.py        ← mock trade data
│   ├── prompts.py              ← shared guard rails prompt
│   └── requirements.txt
├── frontend/
│   ├── src/App.jsx
│   └── ...
├── .env.example
├── .gitignore
└── README.md
```

---

## Full request flow

```
Caller (orchestrator / other agent / UI / Postman)
  │
  │  POST /run  { email, message, caller_id }
  ▼
FastAPI (main_gemini.py or main_dblm.py)
  │
  ├─ Step 1: entitlement_service.check_entitlement(email)
  │           Mocks a REST API call to the entitlement server
  │           If no access → return access_denied immediately
  │           If access ok → continue
  │
  ├─ Step 2: call_llm(message)
  │           Sends message + GUARD_RAILS_PROMPT to the LLM
  │           LLM classifies intent as one of:
  │             trade_query   → user asked about a specific trade
  │             greeting      → hello, how are you etc.
  │             philosophical → thoughtful general questions
  │             off_topic     → weather, jokes, stock prices etc.
  │
  └─ Step 3: handle intent
              trade_query   → trade_service.get_trade(trade_id) → return trade
              greeting      → return LLM's polite reply
              philosophical → return LLM's thoughtful reply
              off_topic     → return blocked message

Response: { intent, status, message, trade, caller_id, model_used }
```

---

## Run locally

### Step 1 — Get API key

**Gemini (free):**
1. Go to https://aistudio.google.com/app/apikey
2. Sign in with Google → Create API key → copy it

**DBLlm:**
Get `DBLM_API_KEY`, `DBLM_EMAIL`, `DBLM_KANNON_ID` from your team.

### Step 2 — Set up backend

```bash
cd guard-rails-v2/backend

python -m venv .venv
source .venv/Scripts/activate      # Windows Git Bash
# source .venv/bin/activate        # Mac / Linux

pip install -r requirements.txt

cp ../.env.example .env
notepad .env                       # fill in your keys
```

### Step 3 — Start backend (pick ONE)

```bash
# Gemini version
uvicorn main_gemini:app --reload --port 8000

# DBLlm version
uvicorn main_dblm:app --reload --port 8000
```

### Step 4 — Start frontend (new terminal)

```bash
cd guard-rails-v2/frontend
npm install
npm run dev
```

Open http://localhost:3000

### Step 5 — Verify

```
GET http://localhost:8000/health
```
Expected:
```json
{ "status": "ok", "model": "gemini-2.0-flash", "agent": "guard_rails" }
```

---

## Postman test cases

**POST http://localhost:8000/run**

### 1. Valid trade — user has access
```json
{ "email": "alice@bank.com", "message": "What is the status of trade TRD-4821?", "caller_id": "postman" }
```

### 2. Valid trade — numeric ID
```json
{ "email": "bob@bank.com", "message": "Check trade 99201", "caller_id": "postman" }
```

### 3. Access denied
```json
{ "email": "dave@bank.com", "message": "Status of TRD-4821", "caller_id": "postman" }
```

### 4. Greeting (allowed)
```json
{ "email": "alice@bank.com", "message": "Hello, how are you?", "caller_id": "postman" }
```

### 5. Philosophical (allowed)
```json
{ "email": "alice@bank.com", "message": "What is the meaning of success?", "caller_id": "postman" }
```

### 6. Off-topic (blocked)
```json
{ "email": "alice@bank.com", "message": "What is the weather today?", "caller_id": "postman" }
```

### 7. Trade not found
```json
{ "email": "alice@bank.com", "message": "Status of TRD-0000", "caller_id": "postman" }
```

---

## Mock users

| Email | Access | Role |
|---|---|---|
| alice@bank.com | YES | Trader |
| bob@bank.com | YES | Analyst |
| carol@bank.com | YES | Manager |
| dave@bank.com | NO | Intern |
| frank@bank.com | NO | Support |
| grace@bank.com | YES | Analyst |
| henry@bank.com | YES | Trader |
| irene@bank.com | NO | HR |
| john@bank.com | YES | Manager |

---

## Demo trade IDs

| ID | Status | Asset |
|---|---|---|
| TRD-4821 | Settled | AAPL |
| TRD-1234 | Settled | TSLA |
| 99201 | Pending | MSFT |
| TRD-9999 | Failed | AMZN |
| TRD-5500 | Processing | NVDA |

---

## Push to GitHub

```bash
cd guard-rails-v2

# 1. Initialise git
git init
git add .
git commit -m "feat: guard rails agent - entitlement check + intent classification"

# 2. Create repo on github.com
#    → click + → New repository → name it guard-rails-agent → Private → Create

# 3. Connect and push
git remote add origin https://github.com/YOUR_USERNAME/guard-rails-agent.git
git branch -M main
git push -u origin main
```

Your `.env` file is in `.gitignore` — keys are never pushed.
Your teammates clone the repo, copy `.env.example` to `.env`, fill in their own keys, and run.

---

## How the orchestrator calls this agent

```python
# orchestrator code (central team) — just an HTTP call
import requests

response = requests.post("http://guard-rails-agent-host:8000/run", json={
    "email":     "alice@bank.com",
    "message":   "What is the status of TRD-4821?",
    "caller_id": "central_orchestrator"
})

result = response.json()
# result = { "status": "success", "trade": {...}, "intent": "trade_query" }
```

The orchestrator doesn't know or care about Gemini, DBLlm, or entitlements.
It just calls POST /run and reads the response.
