"""Resilience tests for optional AI integration and rules-only fallback."""

import asyncio
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app
from app.services.ai_service import AIAnalysisResult, analyze_with_ai


client = TestClient(app)


def test_ai_disabled_returns_none():
    settings = Settings(ai_api_key="")
    result = asyncio.run(analyze_with_ai("Enter UPI PIN", "text", "en", settings))
    assert result is None


def test_ai_timeout_returns_none():
    settings = Settings(ai_api_key="test-key", ai_timeout_seconds=1.0)
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.side_effect = httpx.TimeoutException("timeout")
        result = asyncio.run(analyze_with_ai("Enter UPI PIN", "text", "en", settings))
    assert result is None


def test_ai_malformed_response_returns_none():
    settings = Settings(ai_api_key="test-key")
    mock_response = AsyncMock()
    mock_response.raise_for_status = lambda: None
    mock_response.json = lambda: {"choices": [{"message": {"content": "not-json"}}]}

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_response):
        result = asyncio.run(analyze_with_ai("Enter UPI PIN", "text", "en", settings))
    assert result is None


def test_check_endpoint_falls_back_to_rules_when_ai_fails():
    with patch("app.api.routes.analyze_with_ai", new_callable=AsyncMock, return_value=None):
        response = client.post(
            "/check",
            json={
                "type": "text",
                "content": "Enter your UPI PIN to receive cashback",
                "language": "en",
            },
        )
    assert response.status_code == 200
    data = response.json()
    assert data["analysis_method"] == "rules"
    assert data["scam_type"] == "upi_pin_request"


def test_ai_enrichment_cannot_downgrade_high_risk_rule_result():
    fake_ai = AIAnalysisResult(
        scam_type="unknown",
        reasons=["AI note"],
        actions=["AI action"],
    )
    with patch("app.api.routes.analyze_with_ai", new_callable=AsyncMock, return_value=fake_ai):
        response = client.post(
            "/check",
            json={
                "type": "text",
                "content": "Enter your UPI PIN to receive cashback",
                "language": "en",
            },
        )
    assert response.status_code == 200
    data = response.json()
    assert data["analysis_method"] == "rules_and_ai"
    assert data["risk"] == "high"
    assert data["risk_score"] >= 60
    assert data["scam_type"] == "upi_pin_request"
    assert "AI note" in data["reasons"]
