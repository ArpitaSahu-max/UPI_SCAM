"""Deterministic rule-based scam signal detector."""

import ipaddress
import re
from dataclasses import dataclass, field
from typing import List, Optional, Set
from urllib.parse import urlsplit

from app.schemas.check import InputType, PaymentDetails
from app.services.phone_checker import extract_indian_mobiles, is_blocklisted_number
from app.services.qr_parser import UpiParseError, parse_upi_uri


SHORTENED_URL_HOSTS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "buff.ly",
    "rb.gy",
    "cutt.ly",
    "shorturl.at",
    "tiny.cc",
}

# Phrases that warn users NOT to share sensitive credentials.
SAFETY_WARNING_RE = re.compile(
    r"\b(never|do\s+not|don't|dont|mat|kabhi\s+nahi|na\s+batayen|not\s+to)\b"
    r".{0,40}\b(share|disclose|enter|give|tell|batao|batayen|dalo|dalen|bhejo)\b"
    r"|\b(kabhi|कभी)\b.{0,30}\b(saajha|साझा|share)\b.{0,15}\b(na|न)\b",
    re.IGNORECASE,
)

CLAUSE_SPLIT_RE = re.compile(r"[.!?;।\n]+")
UPI_URI_EXTRACT_RE = re.compile(r"upi://pay\?[^\s<>\"']+", re.IGNORECASE)

# 1. UPI PIN request
UPI_PIN_REQUEST_RE = re.compile(
    r"(?:\b(?:enter|type|input|put|share|give|send|dal[eo]|daal[eo]|bata[eo]|bhej[eo])\b"
    r".{0,35}\b(?:upi\s*pin|m\s*pin|mpin|pin)\b)"
    r"|(?:\b(?:upi\s*pin|m\s*pin|mpin)\b.{0,35}\b(?:to\s+receive|for\s+receiving|cashback|refund|prize|reward|dalo|daalo|batao|enter\s*karo)\b)"
    r"|(?:(?:upi\s*pin|पिन).{0,25}(?:डालें|डालो|बताएं|बताओ|भेजें|भेजो))",
    re.IGNORECASE,
)

# 2. OTP disclosure request
OTP_REQUEST_RE = re.compile(
    r"(?:\b(?:share|tell|send|give|enter|forward|provide|verify\s+with|bata[eo]|bhej[eo]|d[eo]|dal[eo])\b"
    r".{0,30}\b(?:otp|one\s*time\s*password)\b)"
    r"|(?:\b(?:otp)\b.{0,30}\b(?:bata[eo]|share\s*karo|bhej[eo]|to\s+claim|to\s+receive|for\s+refund|for\s+kyc)\b)"
    r"|(?:(?:otp|ओटीपी).{0,25}(?:बताएं|बताओ|भेजें|भेजो|साझा\s*करें|शेयर\s*करें))",
    re.IGNORECASE,
)

# 3. Urgent / threatening account-blocking language
URGENCY_THREAT_RE = re.compile(
    r"\b(?:account\s+(?:will\s+be\s+|is\s+)?(?:blocked|suspended|frozen|closed|deactivated|band\s+ho\s+jayega|band\s+hoga)"
    r"|within\s+\d+\s*(?:hours?|hrs?|minutes?|mins?)"
    r"|act\s+now|urgent\s+action\s+required|immediately\s+verify|last\s+warning|sim\s+will\s+be\s+blocked)\b"
    r"|(?:खाता\s+(?:बंद|ब्लॉक)\s+हो\s+(?:जाएगा|सकता\s+है))",
    re.IGNORECASE,
)

# 4. Fake KYC demand
FAKE_KYC_RE = re.compile(
    r"\b(?:update|complete|verify|re-?verify|renew)\s+(?:your\s+)?kyc\b"
    r"|\bkyc\s+(?:update|verification|pending|expired|karo|karein|karwayein)\b"
    r"|(?:kyc|केवाईसी)\s*(?:अपडेट|सत्यापित|पूरा)\s*(?:करें|करो|करवाएं)",
    re.IGNORECASE,
)

# 5. Unexpected cashback / prize / reward
FAKE_CASHBACK_RE = re.compile(
    r"\b(?:won|win|claim|receive|received|congratulations|lucky\s+draw|lottery|jackpot)\b"
    r".{0,40}\b(?:cashback|prize|reward|bonus|gift|voucher|lakh|crore)\b"
    r"|\b(?:cashback|prize|reward)\b.{0,30}\b(?:claim\s+now|to\s+receive|click\s+here|enter\s+pin)\b",
    re.IGNORECASE,
)

# 6. Refund fee / collect-request indicator
FAKE_REFUND_RE = re.compile(
    r"\b(?:refund|reversal)\b.{0,45}\b(?:pay\s+(?:a\s+)?fee|processing\s+fee|approve\s+(?:the\s+)?(?:collect\s+)?request|enter\s+(?:upi\s+)?pin|scan\s+qr)\b"
    r"|\b(?:approve|accept)\s+(?:the\s+)?(?:collect\s+request|payment\s+request)\s+to\s+(?:receive|get)\b",
    re.IGNORECASE,
)

# 7. QR code to receive money
QR_RECEIVE_RE = re.compile(
    r"\b(?:scan|open)\s+(?:this\s+|the\s+)?qr(?:\s*code)?\s+(?:to\s+)?(?:receive|get|claim)\b"
    r"|\bqr\s+scan\s+karo\s+(?:paise|money|cashback|refund)\b",
    re.IGNORECASE,
)

# 8. Remote access / unknown APK
REMOTE_ACCESS_RE = re.compile(
    r"\b(?:anydesk|teamviewer|quicksupport|rustdesk|ammyy|screen\s*share\s+app)\b"
    r"|\b(?:download|install)\b.{0,35}\b(?:\.apk|apk\s+file|support\s+app)\b",
    re.IGNORECASE,
)

# 9. Banking credential disclosure
CREDENTIAL_DISCLOSURE_RE = re.compile(
    r"\b(?:share|enter|send|provide|bata[eo])\b.{0,30}\b(?:cvv|atm\s*pin|card\s*number|net\s*banking\s*password|debit\s*card\s*pin)\b",
    re.IGNORECASE,
)

URL_EXTRACT_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)


@dataclass
class DetectionResult:
    """Output of the deterministic rule detector."""

    triggered_rules: List[str] = field(default_factory=list)
    scam_type: str = "unknown"
    payment_details: Optional[PaymentDetails] = None
    url_signals: List[str] = field(default_factory=list)
    extracted_phones: List[str] = field(default_factory=list)


def _analyze_url(url: str, shortened_hosts: Optional[Set[str]] = None) -> List[str]:
    """Inspect a URL string without fetching or crawling it."""
    hosts = shortened_hosts if shortened_hosts is not None else SHORTENED_URL_HOSTS
    signals: List[str] = []
    try:
        parsed = urlsplit(url.strip())
    except ValueError:
        return ["malformed_url"]

    scheme = parsed.scheme.lower()
    if scheme == "http":
        signals.append("non_https_link")
    elif scheme not in ("http", "https"):
        return signals

    host = (parsed.hostname or "").lower()
    if not host:
        signals.append("malformed_url")
        return signals

    if host in hosts:
        signals.append("shortened_url")

    try:
        ipaddress.ip_address(host)
        signals.append("ip_address_url")
    except ValueError:
        pass

    if "@" in parsed.netloc or host.count("-") >= 3:
        signals.append("suspicious_url_pattern")

    return signals


def detect_signals(
    input_type: InputType,
    content: str,
    shortened_hosts: Optional[Set[str]] = None,
    phone_blocklist_hashes: Optional[Set[str]] = None,
) -> DetectionResult:
    """Run deterministic rules on text, link, UPI URI, call, or phone input."""
    triggered: List[str] = []
    url_signals: List[str] = []
    extracted_phones: List[str] = []
    payment_details: Optional[PaymentDetails] = None

    def _add_rule(rule_id: str) -> None:
        if rule_id not in triggered:
            triggered.append(rule_id)

    if input_type == "phone":
        extracted_phones = extract_indian_mobiles(content)
        if is_blocklisted_number(content, phone_blocklist_hashes):
            _add_rule("reported_spam_number")
        else:
            for phone in extracted_phones:
                if is_blocklisted_number(phone, phone_blocklist_hashes):
                    _add_rule("reported_spam_number")
                    break
        scam_type = _infer_scam_type(triggered)
        return DetectionResult(
            triggered_rules=triggered,
            scam_type=scam_type,
            payment_details=None,
            url_signals=[],
            extracted_phones=extracted_phones,
        )

    if input_type == "upi":
        try:
            payment_details = parse_upi_uri(content)
            _add_rule("upi_payment_uri")
        except UpiParseError:
            _add_rule("malformed_upi_uri")

    if input_type == "link":
        url_signals = _analyze_url(content, shortened_hosts=shortened_hosts)
        for sig in url_signals:
            _add_rule(sig)

    # Extract URLs and embedded UPI payment URIs from text/call descriptions as well
    if input_type in ("text", "call"):
        for match in URL_EXTRACT_RE.findall(content):
            for sig in _analyze_url(match, shortened_hosts=shortened_hosts):
                if sig not in url_signals:
                    url_signals.append(sig)
                _add_rule(sig)

        upi_match = UPI_URI_EXTRACT_RE.search(content)
        if upi_match:
            try:
                payment_details = parse_upi_uri(upi_match.group(0))
                _add_rule("upi_payment_uri")
            except UpiParseError:
                _add_rule("malformed_upi_uri")

        extracted_phones = extract_indian_mobiles(content)
        for phone in extracted_phones:
            if is_blocklisted_number(phone, phone_blocklist_hashes):
                _add_rule("reported_spam_number")
                break

    # Context check per clause: warnings telling users NOT to share PIN/OTP
    # should not trigger theft rules, without masking a separate request clause.
    for clause in CLAUSE_SPLIT_RE.split(content):
        if not clause.strip() or SAFETY_WARNING_RE.search(clause):
            continue
        if UPI_PIN_REQUEST_RE.search(clause):
            _add_rule("upi_pin_request")
        if OTP_REQUEST_RE.search(clause):
            _add_rule("otp_theft")
        if CREDENTIAL_DISCLOSURE_RE.search(clause):
            _add_rule("credential_disclosure")

    if URGENCY_THREAT_RE.search(content):
        _add_rule("urgency_threat")
    if FAKE_KYC_RE.search(content):
        _add_rule("fake_kyc")
    if FAKE_CASHBACK_RE.search(content):
        _add_rule("fake_cashback")
    if FAKE_REFUND_RE.search(content):
        _add_rule("fake_refund")
    if QR_RECEIVE_RE.search(content):
        _add_rule("qr_receive_scam")
    if REMOTE_ACCESS_RE.search(content):
        _add_rule("remote_access_scam")

    scam_type = _infer_scam_type(triggered)
    return DetectionResult(
        triggered_rules=triggered,
        scam_type=scam_type,
        payment_details=payment_details,
        url_signals=url_signals,
        extracted_phones=extracted_phones,
    )


def _infer_scam_type(triggered_rules: List[str]) -> str:
    """Map triggered rules to a primary stable scam_type category."""
    priority_order = [
        ("upi_pin_request", "upi_pin_request"),
        ("remote_access_scam", "remote_access_scam"),
        ("otp_theft", "otp_theft"),
        ("fake_refund", "fake_refund"),
        ("fake_kyc", "fake_kyc"),
        ("fake_cashback", "fake_cashback"),
        ("qr_receive_scam", "upi_pin_request"),
        ("credential_disclosure", "otp_theft"),
        ("reported_spam_number", "suspicious_caller"),
        ("shortened_url", "suspicious_link"),
        ("ip_address_url", "suspicious_link"),
        ("suspicious_url_pattern", "suspicious_link"),
        ("non_https_link", "suspicious_link"),
        ("malformed_url", "suspicious_link"),
    ]
    for rule_id, category in priority_order:
        if rule_id in triggered_rules:
            return category
    return "unknown"
