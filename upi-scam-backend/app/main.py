"""FastAPI application entrypoint with security headers, rate limiting, and size guards."""

import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.config import get_settings


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description=(
            "Advisory 'check before you pay' backend for first-time UPI users. "
            "Does not intercept payments, read SMS, or guarantee transaction safety."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)

    @app.middleware("http")
    async def security_and_rate_limit_middleware(request: Request, call_next):
        # 1. Request body size guard
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit():
            if int(content_length) > settings.max_request_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request payload too large."},
                )

        # 2. Sliding-window rate limiting per client IP (skip health checks)
        if request.url.path not in ("/health", "/api/health"):
            client_ip = request.client.host if request.client else "unknown"
            now = time.monotonic()
            window_start = now - 60.0
            bucket = rate_buckets[client_ip]
            while bucket and bucket[0] < window_start:
                bucket.popleft()
            if len(bucket) >= settings.rate_limit_per_minute:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please try again shortly."},
                )
            bucket.append(now)

        response = await call_next(request)

        # 3. Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response

    @app.exception_handler(Exception)
    async def safe_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
        """Return a generic error without leaking stack traces or secrets."""
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal error occurred while processing the request."},
        )

    app.include_router(router)
    return app


app = create_app()
