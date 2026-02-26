# AI Support Triage Assistant (V1)

Standalone service that processes **one ticket synchronously** and returns category, severity, recommended team, reasoning, a customer-ready response draft, and confidence score.

## Features

- **POST `/triage`**: Submit a ticket (ticket_id, customer_id, message) and get structured triage result
- **Strict schema**: Category (Billing | Technical Bug), Severity (Low | Medium | High), Recommended team (Finance Team | Engineering Team)
- **Deterministic-ish**: Low temperature (0.1), retry once on LLM parse failure
- **Logging**: Request/response and timing logged (file-based by default; sanitized, no API keys)
- **Optional idempotency**: Same `ticket_id` returns cached result when available

## Setup

### Local development

1. **Clone and create env**
   ```bash
   cp .env.example .env
   # Edit .env and set OPENAI_API_KEY=sk-...
   ```

2. **Install dependencies**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # or .venv\Scripts\activate on Windows
   pip install -r requirements-dev.txt
   ```

3. **Run backend**
   ```bash
   make dev
   # or: uvicorn app.main:app --reload
   ```
   API: http://localhost:8000  
   Docs: http://localhost:8000/docs

4. **Run tests**
   ```bash
   PYTHONPATH=. pytest tests/ -v
   # or: make test
   ```

### Docker

```bash
# Ensure .env has OPENAI_API_KEY
docker compose up --build
# Backend: http://localhost:8000
```

## API

### POST `/triage`

**Request**
```json
{
  "ticket_id": "string",
  "customer_id": "string",
  "message": "string"
}
```

**Response**
```json
{
  "category": "Billing | Technical Bug",
  "severity": "Low | Medium | High",
  "recommended_team": "Finance Team | Engineering Team",
  "reasoning": "Short explanation (max 160 chars)",
  "response_draft": "Customer-ready message",
  "confidence_score": 0.0
}
```

- No extra keys; `confidence_score` is float in [0, 1].
- If the LLM returns invalid JSON/schema, the service retries once with a stricter prompt; on second failure returns 500.

## Sample tickets (manual testing)

- **A**: "Hi, I was charged twice for my subscription this month. Can you refund one of the charges? Order #12933."
- **B**: "App crashes every time I tap 'Login' on iOS 17. I reinstalled twice. Please help ASAP."
- **C**: "Can you send me a copy of my invoice for last month?"
- **D**: "The dashboard button is slightly misaligned on the settings page."

## Project layout

```
app/
  main.py              # FastAPI app
  api/
    triage.py          # POST /triage endpoint
    schemas.py         # Request/response Pydantic models
  core/
    config.py          # Env (OPENAI_API_KEY, MODEL, TEMPERATURE, etc.)
  services/
    triage_service.py  # Orchestration + retry + logging
  llm/
    client.py          # OpenAI client wrapper
    prompts.py         # System prompt + severity definitions
    schemas.py         # Structured output Pydantic
  repositories/
    log_repo.py        # Logging interface (file-based default)
  utils/
    errors.py          # Custom errors + exception handlers
    rate_limit.py      # Rate limit placeholder
tests/
  test_api.py
  test_schemas.py
  test_llm_client.py
  test_triage_service.py
  test_prompt_guardrails.py
```

## Environment

| Variable         | Default        | Description        |
|------------------|----------------|--------------------|
| OPENAI_API_KEY   | (required)     | OpenAI API key     |
| MODEL            | gpt-4o-mini    | Chat model         |
| TEMPERATURE      | 0.1            | Sampling temp      |
| LLM_TIMEOUT      | 30             | LLM request timeout (s) |
| LOG_DB_PATH      | (optional)     | Log path (default: ./data/triage.log) |

## Frontend

A minimal React + Vite + TypeScript frontend is in `frontend/`. To run:

1. Start the backend first (e.g. `make dev` in the project root) so the Vite proxy can forward `/triage` to it.
2. In another terminal: `cd frontend && npm install && npm run dev`
3. Open the app (e.g. http://localhost:5173), paste ticket text, and click **Triage** to see the result.
