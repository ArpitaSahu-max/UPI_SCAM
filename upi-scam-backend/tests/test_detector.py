"""Unit tests for the deterministic rule detector and risk engine."""

from app.services.detector import detect_signals
from app.services.risk_engine import calculate_risk


def test_upi_pin_cashback_triggers_high_risk_signal():
    result = detect_signals("text", "Enter your UPI PIN to receive cashback")
    score, risk = calculate_risk(result.triggered_rules)
    assert "upi_pin_request" in result.triggered_rules
    assert "fake_cashback" in result.triggered_rules
    assert score >= 60
    assert risk == "high"


def test_otp_prize_triggers_otp_signal():
    result = detect_signals("text", "Share your OTP to claim your prize")
    score, risk = calculate_risk(result.triggered_rules)
    assert "otp_theft" in result.triggered_rules
    assert score >= 30
    assert risk in ("medium", "high")


def test_account_blocked_kyc_triggers_relevant_signals():
    result = detect_signals("text", "Your account will be blocked today; update KYC")
    score, risk = calculate_risk(result.triggered_rules)
    assert "urgency_threat" in result.triggered_rules
    assert "fake_kyc" in result.triggered_rules
    assert score >= 45
    assert risk in ("medium", "high")


def test_safety_warning_not_classified_as_credential_theft():
    result = detect_signals("text", "Never share your OTP or UPI PIN with anyone")
    score, risk = calculate_risk(result.triggered_rules)
    assert "otp_theft" not in result.triggered_rules
    assert "upi_pin_request" not in result.triggered_rules
    assert risk == "low"
    assert score == 0


def test_genuine_message_with_keyword_is_low_risk():
    result = detect_signals("text", "Your refund of Rs 250 has been credited to your bank account.")
    score, risk = calculate_risk(result.triggered_rules)
    assert risk == "low"
    assert score < 30


def test_hinglish_and_hindi_examples():
    res1 = detect_signals("text", "Cashback lene ke liye UPI PIN dalo")
    assert "upi_pin_request" in res1.triggered_rules

    res2 = detect_signals("text", "Aapka account band ho jayega, KYC update karo")
    assert "urgency_threat" in res2.triggered_rules
    assert "fake_kyc" in res2.triggered_rules

    res3 = detect_signals("text", "अपना OTP कभी साझा न करें")
    assert "otp_theft" not in res3.triggered_rules

    res4 = detect_signals("text", "आपका खाता बंद हो जाएगा, तुरंत KYC अपडेट करें")
    assert "urgency_threat" in res4.triggered_rules
    assert "fake_kyc" in res4.triggered_rules

    res5 = detect_signals("text", "कृपया अपना OTP बताएं")
    assert "otp_theft" in res5.triggered_rules


def test_safety_warning_clause_does_not_hide_separate_scam_clause():
    result = detect_signals(
        "text",
        "Never share your OTP with anyone. Enter your UPI PIN to receive cashback.",
    )
    score, risk = calculate_risk(result.triggered_rules)
    assert "upi_pin_request" in result.triggered_rules
    assert risk == "high"
    assert score >= 60


def test_qr_receive_with_embedded_upi_uri():
    result = detect_signals(
        "text",
        "Scan this QR code to receive money: upi://pay?pa=scam@upi&pn=Fake&am=2000&cu=INR",
    )
    assert "qr_receive_scam" in result.triggered_rules
    assert "upi_payment_uri" in result.triggered_rules
    assert result.payment_details is not None
    assert result.payment_details.payee_vpa == "scam@upi"
    assert result.payment_details.amount == "2000"
