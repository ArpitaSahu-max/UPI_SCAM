# UPI Scam-Warning Companion Backend

An advisory **"check before you pay"** FastAPI backend for first-time UPI users. Users can submit a suspicious message, URL, or decoded UPI payment URI (`upi://pay?...`) to receive a heuristic risk level, likely scam category, plain-language reasons, and recommended actions in English (`en`) or Hindi (`hi`).

> **Important Limitation:** This is an advisory application only. It does **not** intercept UPI payments, read SMS messages, verify the identity of a payee, or guarantee that any transaction or message is safe.

## Features

- **Deterministic Rule Engine (`app/services/detector.py`)**: Detects UPI PIN requests, OTP theft, urgency/account-blocking threats, fake KYC demands, fake cashback/prizes, refund/collect-request scams, QR-to-receive scams, remote-access/APK scams, and suspicious URLs without requiring any external AI key.
- **Heuristic Risk Scoring (`app/services/risk_engine.py`)**: Configurable rule weights and thresholds (`low` 0–29, `medium` 30–59, `high` 60–100).
- **UPI URI Parser (`app/services/qr_parser.py`)**: Safely parses `upi://pay?...` URIs using `urllib.parse` without initiating payments.
- **Optional AI/ML Extension (`app/services/ai_service.py`)**: Clean interface for optional OpenAI-compatible LLM or future ML/NLP models, with strict timeouts and automatic rules-only fallback.
- **Privacy-First**: No database, no persistence of user-submitted content, and no logging of request bodies, URLs, UPI IDs, OTPs, or PINs.

## API Endpoints

- `GET /` — Service name and running status
- `GET /health` — Health check (`{"status": "ok"}`)
- `POST /check` — Analyze `text`, `link`, `upi`, or `call` input (supports optional `phone_number` for `call`; returns `score_breakdown`, `consolation_quote`, and `phone_analysis`)
- `POST /check-phone` — Heuristic caller phone-number scam-rate estimate (pattern-based + synthetic demo numbers only; not live telecom data)
- `POST /parse-upi` — Parse a decoded UPI payment URI
- `GET /emergency-guidance?language=en|hi` — Static "I already paid" emergency instructions (1930 helpline, `https://cybercrime.gov.in/`, and `consolation_quote`)

Interactive API docs: `http://127.0.0.1:8000/docs`

## Requirements

- Python 3.11+

## Setup & Run

### Windows PowerShell

```powershell
cd upi-scam-backend
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### macOS / Linux

```bash
cd upi-scam-backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Run Tests

```powershell
pytest -q
```

## Environment Variables

Copy `.env.example` to `.env` if you want to customize settings or enable optional AI enrichment:

- `CORS_ORIGINS` — Comma-separated allowed frontend origins (set to your exact frontend URL in production).
- `SHORTENED_URL_HOSTS` — Comma-separated shortened URL hostnames flagged as suspicious signals.
- `MAX_CONTENT_LENGTH` — Maximum allowed input length for `/check` (default: `10000`).
- `AI_API_KEY` — Optional API key for OpenAI-compatible LLM enrichment. Leave empty to run deterministically with rules only.
- `AI_BASE_URL` — Provider base URL (default: `https://api.openai.com/v1`).
- `AI_MODEL` — Model name (default: `gpt-4o-mini`).
- `AI_TIMEOUT_SECONDS` — Strict timeout for AI calls (default: `5.0`).

## Example Request & Response

`POST /check`

```json
{
  "type": "text",
  "content": "Enter your UPI PIN to receive cashback",
  "language": "en"
}
```

Response:

```json
{
  "risk": "high",
  "scam_type": "upi_pin_request",
  "reasons": [
    "The message appears to ask for a UPI PIN to receive money, which is a common scam pattern.",
    "The message promises unexpected cashback, a prize, or a reward."
  ],
  "actions": [
    "Never enter your UPI PIN to receive money; a PIN is only required to send money.",
    "Ignore unexpected prize or cashback claims and do not approve any payment request to claim them."
  ],
  "risk_score": 60,
  "language": "en",
  "analysis_method": "rules",
  "payment_details": null
}
```

## Render Deployment

- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/health`
