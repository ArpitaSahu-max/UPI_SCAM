"""Vercel Serverless entrypoint exposing the FastAPI backend at both /* and /api/*."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "upi-scam-backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.routes import router  # noqa: E402
from app.main import create_app  # noqa: E402

app = create_app()
app.include_router(router, prefix="/api")
