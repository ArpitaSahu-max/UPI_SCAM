"""Unit and API tests for heuristic phone checking, score breakdown, and call flow."""

import asyncio
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app
from app.services.detector import detect_signals
from app.services.phone_checker import (
    analyze_phone_number,
    check_phone_reputation_api,
    extract_indian_mobiles,
    hash_phone_number,
    is_blocklisted_number,
    normalize_indian_mobile,
)
from app.services.risk_engine import RULE_WEIGHTS, calculate_risk


client = TestClient(app)


def test_synthetic_demo_phone_numbers():
    high = analyze_phone_number("+91 9800000001", language="en")
    assert high.scam_rate >= 60
    assert high.risk == "high"
    assert high.is_demo_sample is True
    assert "not live" in high.disclaimer.lower()

    med = analyze_phone_number("9800000002", language="hi")
    assert 30 <= med.scam_rate < 60
    assert med.risk == "medium"
    assert med.is_demo_sample is True


def test_foreign_number_claiming_indian_bank_increases_scam_rate():
    res = analyze_phone_number("+44 7700900123", context_text="He said he is from SBI bank KYC", language="en")
    assert res.scam_rate >= 45
    assert res.risk in ("medium", "high")
    assert res.is_demo_sample is False


def test_normal_indian_mobile_format_is_low_risk_and_masked():
    res = analyze_phone_number("+91 9823456712", language="en")
    assert res.valid_format is True
    assert res.scam_rate == 0
    assert res.risk == "low"
    assert "9823456712" not in res.display_number


def test_check_phone_endpoint():
    res = client.post(
        "/check-phone",
        json={"phone_number": "9800000001", "context": "Asked for OTP", "language": "en"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["scam_rate"] >= 60
    assert data["risk"] == "high"
    assert data["is_demo_sample"] is True


def test_check_call_with_phone_only():
    res = client.post(
        "/check",
        json={"type": "call", "content": "", "phone_number": "9800000001", "language": "en"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["risk"] == "high"
    assert data["scam_type"] == "suspicious_caller"
    assert data["phone_analysis"] is not None
    assert data["phone_analysis"]["scam_rate"] >= 60
    assert data["consolation_quote"]
    assert any(item["rule"] == "phone_heuristic" for item in data["score_breakdown"])


def test_check_call_without_phone_or_content_rejected():
    res = client.post(
        "/check",
        json={"type": "call", "content": "   ", "language": "en"},
    )
    assert res.status_code == 422


def test_check_call_with_phone_and_scam_text_does_not_downgrade():
    res = client.post(
        "/check",
        json={
            "type": "call",
            "content": "Account will be blocked today, update KYC",
            "phone_number": "9800000001",
            "language": "hi",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["risk"] == "high"
    assert data["risk_score"] >= data["phone_analysis"]["scam_rate"]
    assert data["language"] == "hi"
    assert data["consolation_quote"]
    assert len(data["score_breakdown"]) >= 2


def test_emergency_guidance_includes_consolation_quote():
    for lang in ("en", "hi"):
        res = client.get(f"/emergency-guidance?language={lang}")
        assert res.status_code == 200
        assert res.json()["consolation_quote"]


def test_normalize_and_hash_indian_mobile():
    assert normalize_indian_mobile("9823456712") == "+919823456712"
    assert normalize_indian_mobile("+91 98234-56712") == "+919823456712"
    assert normalize_indian_mobile("09823456712") == "+919823456712"
    assert normalize_indian_mobile("0091 9823456712") == "+919823456712"
    assert normalize_indian_mobile("5123456789") is None
    assert normalize_indian_mobile("12345") is None

    assert hash_phone_number("+91 9823456712") == hash_phone_number("9823456712")
    assert len(hash_phone_number("9823456712")) == 64


def test_extract_indian_mobiles_ignores_long_utr_ids():
    text = "Call +91 98234-56712 or 9123456789. UTR: 4123456789012345"
    found = extract_indian_mobiles(text)
    assert found == ["+919823456712", "+919123456789"]


def test_custom_sha256_blocklist_detection_in_phone_and_text():
    sample = "9823456712"
    digest = hash_phone_number(sample)
    assert is_blocklisted_number("+91 98234 56712", {digest}) is True
    assert is_blocklisted_number("9123456789", {digest}) is False

    phone_det = detect_signals("phone", "+91 98234-56712", phone_blocklist_hashes={digest})
    assert "reported_spam_number" in phone_det.triggered_rules
    assert phone_det.scam_type == "suspicious_caller"

    text_det = detect_signals(
        "text",
        "Please call 9823456712 for verification",
        phone_blocklist_hashes={digest},
    )
    assert "reported_spam_number" in text_det.triggered_rules
    assert RULE_WEIGHTS["reported_spam_number"] == 35
    score, risk = calculate_risk(text_det.triggered_rules)
    assert score == 35
    assert risk == "medium"


def test_external_phone_reputation_api_and_fallback():
    disabled = Settings(phone_reputation_api_url="")
    assert asyncio.run(check_phone_reputation_api("9823456712", disabled)) is None

    enabled = Settings(
        phone_reputation_api_url="https://example.invalid/reputation",
        phone_reputation_api_key="demo-key",
        phone_reputation_timeout_seconds=1.0,
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = httpx.TimeoutException("timeout")
        assert asyncio.run(check_phone_reputation_api("9823456712", enabled)) is None

    mock_spam = AsyncMock()
    mock_spam.raise_for_status = lambda: None
    mock_spam.json = lambda: {"is_spam": True}
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_spam):
        assert asyncio.run(check_phone_reputation_api("9823456712", enabled)) is True


def test_api_phone_input_blocklisted_and_unlisted_wording():
    custom_num = "9823456712"
    custom_hash = hash_phone_number(custom_num)

    # Unlisted number: low risk, "No red flags found", never claims "safe" as a guarantee
    unlisted = client.post(
        "/check",
        json={"type": "phone", "content": "+91 9823456712", "language": "en"},
    )
    assert unlisted.status_code == 200
    u_data = unlisted.json()
    assert u_data["risk"] == "low"
    assert u_data["risk_score"] == 0
    assert any("No red flags found" in r for r in u_data["reasons"])
    assert not any("genuine" in r.lower() or "is safe" in r.lower() for r in u_data["reasons"])

    # Blocklisted via configured SHA-256 hash (EN & HI)
    app.dependency_overrides[get_settings] = lambda: Settings(
        phone_spam_blocklist_hashes=custom_hash
    )
    try:
        en_res = client.post(
            "/check",
            json={"type": "phone", "content": custom_num, "language": "en"},
        )
        assert en_res.status_code == 200
        en_data = en_res.json()
        assert en_data["risk_score"] == 35
        assert en_data["risk"] == "medium"
        assert en_data["scam_type"] == "suspicious_caller"
        assert any("blocklist" in r.lower() for r in en_data["reasons"])

        hi_res = client.post(
            "/check",
            json={"type": "phone", "content": f"Call me on {custom_num}", "language": "hi"},
        )
        assert hi_res.status_code == 200
        hi_data = hi_res.json()
        assert hi_data["risk_score"] == 35
        assert hi_data["language"] == "hi"
        assert any("ब्लॉकलिस्ट" in r for r in hi_data["reasons"])
    finally:
        app.dependency_overrides.clear()


def test_api_phone_external_reputation_hit():
    app.dependency_overrides[get_settings] = lambda: Settings(
        phone_reputation_api_url="https://example.invalid/reputation",
    )
    try:
        with patch(
            "app.api.routes.check_phone_reputation_api",
            new_callable=AsyncMock,
            return_value=True,
        ):
            res = client.post(
                "/check",
                json={"type": "phone", "content": "+91 9823456712", "language": "en"},
            )
        assert res.status_code == 200
        data = res.json()
        assert data["risk_score"] >= 35
        assert data["scam_type"] == "suspicious_caller"
        assert any(item["rule"] == "reported_spam_number" for item in data["score_breakdown"])
    finally:
        app.dependency_overrides.clear()
