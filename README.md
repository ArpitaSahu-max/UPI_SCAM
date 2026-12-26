# UPI Scam-Warning Companion (UPI Kavach)

Advisory **"check before you pay"** web application for first-time UPI users. Analyze suspicious messages, links, Indian mobile numbers, decoded UPI payment URIs (`upi://pay?...`), QR codes, and SMS/payment screenshots in English (`en`) or Hindi (`hi`).

> **Important Limitation:** Advisory only — does not intercept payments, read SMS, verify payee identity, or guarantee safety.

## Repository Structure

- `upi-scam-backend/` — FastAPI backend (rule engine, heuristic risk scoring, UPI URI parser, SHA-256 phone spam checker, optional AI fallback, EN/HI advice, emergency `1930` / `cybercrime.gov.in` guidance, 46 Pytest tests).
- `upi-kavach-frontend/` — React + Vite frontend (**UPI Kavach**) with welcome page, `←` navigation, JPG/PNG upload & drag-and-drop, clipboard image/text paste, `jsQR` QR decoding, `tesseract.js` in-browser OCR, and Copy Result.
- `api/index.py`, `vercel.json`, `requirements.txt` — Root Vercel configuration to deploy **both** frontend and FastAPI backend in one project.
- `frontend/` — Alternative single-file HTML frontend (**Ruko**) with dark/light theme, caller number scam-rate card, bar graph, and consolation quotes.
- `temp-frontend/` — Minimal temporary backend test UI.

## Deploy on Vercel (Single Project — Recommended)

1. Push this repository to GitHub.
2. Go to [vercel.com/new](https://vercel.com/new) and import the `UPI_SCAM` repository.
3. Keep **Root Directory** as `./` (default). Vercel reads `vercel.json`, builds `upi-kavach-frontend/dist`, and serves `api/index.py` at `/api/*`.
4. The frontend automatically calls same-origin `/api/*` in production (no CORS setup needed).
5. *(Optional)* Add environment variables in Vercel Project Settings if you want custom config:
   - `PHONE_SPAM_BLOCKLIST_HASHES` — comma-separated SHA-256 hashes of normalized `+91XXXXXXXXXX` numbers
   - `PHONE_REPUTATION_API_URL`, `PHONE_REPUTATION_API_KEY` — optional external phone reputation lookup
   - `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL` — optional OpenAI-compatible enrichment
   - `VITE_API_BASE_URL` — only needed if hosting the backend separately

## Deploy Separately on Vercel (Optional)

- **Frontend only:** Set Root Directory to `upi-kavach-frontend` (uses `upi-kavach-frontend/vercel.json`) and set `VITE_API_BASE_URL` to your backend URL.
- **Backend only:** Set Root Directory to `upi-scam-backend` (uses `upi-scam-backend/vercel.json` + `upi-scam-backend/api/index.py`) and set `CORS_ORIGINS` to your frontend URL.

## Run Locally

### Backend
```powershell
cd upi-scam-backend
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend (UPI Kavach)
```powershell
cd upi-kavach-frontend
npm install
npm run dev
```

### Run Backend Tests
```powershell
cd upi-scam-backend
pytest -q
```
