"""Heuristic risk scoring engine separate from pattern detection."""

from typing import Dict, List, Tuple

from app.schemas.check import RiskLevel


# Provisional heuristic weights (not a calibrated probability).
RULE_WEIGHTS: Dict[str, int] = {
    "upi_pin_request": 40,
    "reported_spam_number": 35,
    "remote_access_scam": 35,
    "otp_theft": 30,
    "fake_refund": 30,
    "credential_disclosure": 30,
    "qr_receive_scam": 30,
    "fake_kyc": 25,
    "urgency_threat": 20,
    "shortened_url": 20,
    "ip_address_url": 20,
    "suspicious_url_pattern": 15,
    "fake_cashback": 20,
    "non_https_link": 10,
    "malformed_url": 10,
    "malformed_upi_uri": 15,
    "upi_payment_uri": 10,
}

# Provisional risk band thresholds.
HIGH_RISK_THRESHOLD = 60
MEDIUM_RISK_THRESHOLD = 30


def score_to_level(score: int) -> RiskLevel:
    """Convert a heuristic 0-100 score into a risk band."""
    if score >= HIGH_RISK_THRESHOLD:
        return "high"
    if score >= MEDIUM_RISK_THRESHOLD:
        return "medium"
    return "low"


def calculate_risk(triggered_rules: List[str]) -> Tuple[int, RiskLevel]:
    """Compute a capped heuristic risk score (0-100) and risk level."""
    unique_rules = set(triggered_rules)
    score = sum(RULE_WEIGHTS.get(rule, 0) for rule in unique_rules)
    score = min(100, max(0, score))
    return score, score_to_level(score)
