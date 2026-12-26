"""API contract and validation tests."""

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "running"
    assert "service" in data


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_check_text_request():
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
    assert data["risk"] == "high"
    assert data["scam_type"] == "upi_pin_request"
    assert isinstance(data["reasons"], list) and len(data["reasons"]) > 0
    assert isinstance(data["actions"], list) and len(data["actions"]) > 0
    assert 60 <= data["risk_score"] <= 100
    assert data["language"] == "en"
    assert data["analysis_method"] == "rules"


def test_check_link_request():
    response = client.post(
        "/check",
        json={
            "type": "link",
            "content": "http://bit.ly/fake-kyc-link",
            "language": "en",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["scam_type"] == "suspicious_link"
    assert data["risk_score"] >= 30
    assert data["risk"] in ("medium", "high")


def test_check_upi_request():
    response = client.post(
        "/check",
        json={
            "type": "upi",
            "content": "upi://pay?pa=merchant@upi&pn=ABC%20Store&am=500&cu=INR&tn=Order",
            "language": "en",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["payment_details"] is not None
    assert data["payment_details"]["payee_vpa"] == "merchant@upi"
    assert data["payment_details"]["payee_name"] == "ABC Store"
    assert data["payment_details"]["amount"] == "500"


def test_reject_empty_content():
    response = client.post(
        "/check",
        json={"type": "text", "content": "   ", "language": "en"},
    )
    assert response.status_code == 422


def test_reject_unsupported_type_and_language():
    bad_type = client.post(
        "/check",
        json={"type": "image", "content": "hello", "language": "en"},
    )
    assert bad_type.status_code == 422

    bad_lang = client.post(
        "/check",
        json={"type": "text", "content": "hello", "language": "fr"},
    )
    assert bad_lang.status_code == 422


def test_reject_oversized_content():
    response = client.post(
        "/check",
        json={"type": "text", "content": "a" * 10001, "language": "en"},
    )
    assert response.status_code == 422


def test_emergency_guidance_en_and_hi():
    en_res = client.get("/emergency-guidance?language=en")
    assert en_res.status_code == 200
    assert en_res.json()["helpline"] == "1930"
    assert "cybercrime.gov.in" in en_res.json()["portal_url"]

    hi_res = client.get("/emergency-guidance?language=hi")
    assert hi_res.status_code == 200
    assert hi_res.json()["language"] == "hi"
    assert hi_res.json()["helpline"] == "1930"


def test_security_headers_present():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "no-referrer"


def test_parse_upi_endpoint_valid_and_invalid():
    valid_res = client.post(
        "/parse-upi",
        json={"uri": "upi://pay?pa=merchant@upi&pn=ABC%20Store&am=500&cu=INR"},
    )
    assert valid_res.status_code == 200
    valid_data = valid_res.json()
    assert valid_data["valid"] is True
    assert valid_data["payment_details"]["payee_name"] == "ABC Store"
    assert valid_data["payment_details"]["amount"] == "500"

    invalid_res = client.post(
        "/parse-upi",
        json={"uri": "https://example.com/pay"},
    )
    assert invalid_res.status_code == 200
    invalid_data = invalid_res.json()
    assert invalid_data["valid"] is False
    assert invalid_data["error"]


def test_check_text_hindi_low_risk_wording():
    res = client.post(
        "/check",
        json={"type": "text", "content": "Hello, meeting is at 4 PM today.", "language": "hi"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["risk"] == "low"
    assert data["language"] == "hi"
    assert any("No red flags found" in r for r in data["reasons"])


def test_oversized_request_body_rejected_with_413():
    res = client.post(
        "/check",
        headers={"Content-Length": "999999"},
        json={"type": "text", "content": "hello", "language": "en"},
    )
    assert res.status_code == 413
