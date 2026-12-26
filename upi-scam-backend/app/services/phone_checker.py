"""Heuristic caller phone-number risk indicator (no external DB or logging).

IMPORTANT:
- This module does NOT connect to a live telecom or spam-report database.
- It does NOT persist or log any submitted phone number.
- It computes a provisional heuristic scam-rate estimate (0-100) from number
  structure, formatting anomalies, call-context clues, and a tiny set of
  clearly labeled synthetic demo numbers for hackathon testing.
"""

import hashlib
import re
from typing import Dict, List, Optional, Set, Tuple

import httpx

from app.core.config import Settings
from app.schemas.check import LanguageCode, PhoneAnalysis, RiskLevel


# Synthetic demo-only numbers (never real individuals' numbers).
# Clearly flagged with is_demo_sample=True in responses.
SYNTHETIC_DEMO_NUMBERS: Dict[str, Tuple[int, str, str]] = {
    "9800000001": (
        92,
        "Matched a synthetic high-risk demo number (sample test data only, not live reports).",
        "यह एक सिंथेटिक हाई-रिस्क डेमो नंबर से मेल खाता है (केवल परीक्षण डेटा, वास्तविक रिपोर्ट नहीं)।",
    ),
    "9800000002": (
        58,
        "Matched a synthetic medium-risk demo number (sample test data only, not live reports).",
        "यह एक सिंथेटिक मध्यम-रिस्क डेमो नंबर से मेल खाता है (केवल परीक्षण डेटा, वास्तविक रिपोर्ट नहीं)।",
    ),
    "9999900000": (
        85,
        "Matched a synthetic high-risk demo number (sample test data only, not live reports).",
        "यह एक सिंथेटिक हाई-रिस्क डेमो नंबर से मेल खाता है (केवल परीक्षण डेटा, वास्तविक रिपोर्ट नहीं)।",
    ),
}

HIGH_RISK_THRESHOLD = 60
MEDIUM_RISK_THRESHOLD = 30

PREMIUM_PREFIXES = ("900", "1900", "0900")
CLAIMING_LOCAL_BANK_RE = re.compile(
    r"\b(?:bank|sbi|hdfc|icici|axis|rbi|kyc|upi|npci|paytm|phonepe|gpay|customer\s*care|police|customs|cbi|fedex)\b"
    r"|(?:बैंक|केवाईसी|पुलिस|कस्टमर\s*केयर)",
    re.IGNORECASE,
)

# Match Indian mobile numbers with optional +91 / 0091 / 91 / 0 prefix and separators,
# avoiding substrings inside longer numeric IDs (e.g., UTR / transaction IDs).
INDIAN_MOBILE_EXTRACT_RE = re.compile(
    r"(?<!\d)(?:(?:\+|00)91[\s\-]?|91[\s\-]?|0)?([6-9]\d{4}[\s\-]?\d{5})(?!\d)"
)


def normalize_indian_mobile(raw: str) -> Optional[str]:
    """Normalize an Indian mobile number (+91 / 0091 / 91 / 0 / 10-digit) to '+91XXXXXXXXXX'."""
    if not raw or not raw.strip():
        return None
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 10:
        national = digits
    elif len(digits) == 11 and digits.startswith("0"):
        national = digits[1:]
    elif len(digits) == 12 and digits.startswith("91"):
        national = digits[2:]
    elif len(digits) == 14 and digits.startswith("0091"):
        national = digits[4:]
    else:
        return None

    if len(national) != 10 or national[0] not in ("6", "7", "8", "9"):
        return None
    return f"+91{national}"


def hash_phone_number(raw: str) -> Optional[str]:
    """Return lowercase SHA-256 hex digest of normalized '+91XXXXXXXXXX' (never logs raw number)."""
    normalized = normalize_indian_mobile(raw)
    if not normalized:
        return None
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


# Precomputed SHA-256 hashes of synthetic high-risk demo numbers only.
DEFAULT_BLOCKLIST_HASHES: Set[str] = {
    hashlib.sha256(f"+91{num}".encode("utf-8")).hexdigest()
    for num, (demo_score, _, _) in SYNTHETIC_DEMO_NUMBERS.items()
    if demo_score >= HIGH_RISK_THRESHOLD
}


def extract_indian_mobiles(text: str) -> List[str]:
    """Extract unique normalized Indian mobile numbers ('+91XXXXXXXXXX') from text."""
    if not text:
        return []
    found: List[str] = []
    seen: Set[str] = set()
    for match in INDIAN_MOBILE_EXTRACT_RE.findall(text):
        normalized = normalize_indian_mobile(match)
        if normalized and normalized not in seen:
            seen.add(normalized)
            found.append(normalized)
    return found


def is_blocklisted_number(
    raw: str,
    blocklist_hashes: Optional[Set[str]] = None,
) -> bool:
    """Return True if the SHA-256 hash of a normalized Indian mobile is in the blocklist."""
    digest = hash_phone_number(raw)
    if not digest:
        return False
    hashes = (
        DEFAULT_BLOCKLIST_HASHES | {h.lower() for h in blocklist_hashes}
        if blocklist_hashes is not None
        else DEFAULT_BLOCKLIST_HASHES
    )
    return digest in hashes


async def check_phone_reputation_api(
    raw_number: str,
    settings: Settings,
) -> Optional[bool]:
    """Optionally query an external phone-reputation API via httpx with strict timeout.

    Returns True if reported spam, False if explicitly not spam, or None if disabled
    or on any network/timeout/HTTP/parse error. Never logs raw numbers or API keys.
    """
    if not settings.phone_reputation_enabled:
        return None

    normalized = normalize_indian_mobile(raw_number)
    if not normalized:
        return None

    headers = {"Accept": "application/json"}
    if settings.phone_reputation_api_key and settings.phone_reputation_api_key.strip():
        headers["Authorization"] = f"Bearer {settings.phone_reputation_api_key.strip()}"

    try:
        async with httpx.AsyncClient(timeout=settings.phone_reputation_timeout_seconds) as client:
            response = await client.get(
                settings.phone_reputation_api_url.strip(),
                params={"number": normalized},
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                return None
            for key in ("is_spam", "spam", "reported"):
                if key in data and isinstance(data[key], bool):
                    return data[key]
            return None
    except Exception:
        # Fail safely: never crash or leak provider details or submitted numbers.
        return None


def _normalize_digits(raw: str) -> Tuple[str, bool, bool]:
    """Return (digits_only, has_plus, had_invalid_chars)."""
    cleaned = raw.strip()
    has_plus = cleaned.startswith("+")
    had_invalid_chars = bool(re.search(r"[^\d\s\-\+\(\)]", cleaned))
    digits = re.sub(r"\D", "", cleaned)
    return digits, has_plus, had_invalid_chars


def _mask_number(raw: str, digits: str) -> str:
    """Return a lightly masked display string so full numbers are not echoed excessively."""
    if len(digits) <= 4:
        return raw.strip()
    prefix = "+" if raw.strip().startswith("+") else ""
    if len(digits) == 10:
        return f"{prefix}{digits[:2]}••••{digits[-4:]}"
    if len(digits) > 10:
        return f"{prefix}{digits[:len(digits)-8]}••••{digits[-4:]}"
    return f"{prefix}•••{digits[-4:]}"


def _band(score: int) -> RiskLevel:
    if score >= HIGH_RISK_THRESHOLD:
        return "high"
    if score >= MEDIUM_RISK_THRESHOLD:
        return "medium"
    return "low"


def _disclaimer(language: LanguageCode) -> str:
    if language == "hi":
        return (
            "यह केवल अनुमानित पैटर्न-आधारित जोखिम सूचक है — लाइव टेलीकॉम या असली कॉल-रिपोर्ट डेटा नहीं। "
            "यह कॉलर की पहचान सत्यापित नहीं करता।"
        )
    return (
        "Estimated pattern-based risk indicator only — not live telecom or caller-report data. "
        "It cannot verify a caller's identity."
    )


def analyze_phone_number(
    raw_number: str,
    context_text: str = "",
    language: LanguageCode = "en",
) -> PhoneAnalysis:
    """Analyze a phone number heuristically and return an estimated scam rate (0-100)."""
    digits, has_plus, had_invalid_chars = _normalize_digits(raw_number)
    display = _mask_number(raw_number, digits)
    notes: List[str] = []
    score = 0
    is_demo_sample = False
    valid_format = True

    if not digits or len(digits) < 7 or len(digits) > 15:
        valid_format = False
        score += 35
        notes.append(
            "नंबर का प्रारूप असामान्य है (यह स्पूफ किया गया हो सकता है)।"
            if language == "hi"
            else "The number format is unusual for standard phone numbers (may be malformed or spoofed)."
        )
    if had_invalid_chars:
        valid_format = False
        score += 15
        notes.append(
            "नंबर में असामान्य अक्षर या चिह्न हैं।"
            if language == "hi"
            else "The number contains unusual characters."
        )

    # Extract Indian 10-digit national number if present
    national_10: Optional[str] = None
    is_foreign = False
    if len(digits) == 10:
        national_10 = digits
    elif len(digits) == 11 and digits.startswith("0"):
        national_10 = digits[1:]
    elif len(digits) == 12 and digits.startswith("91"):
        national_10 = digits[2:]
    elif has_plus and not digits.startswith("91") and len(digits) >= 8:
        is_foreign = True

    # 1. Synthetic demo test list
    if national_10 and national_10 in SYNTHETIC_DEMO_NUMBERS:
        demo_score, en_note, hi_note = SYNTHETIC_DEMO_NUMBERS[national_10]
        score = max(score, demo_score)
        is_demo_sample = True
        notes.append(hi_note if language == "hi" else en_note)

    # 2. International caller claiming Indian bank/KYC/government identity
    if is_foreign:
        if context_text and CLAIMING_LOCAL_BANK_RE.search(context_text):
            score += 45
            notes.append(
                "अंतर्राष्ट्रीय (+ गैर-91) नंबर से भारतीय बैंक, KYC, पुलिस या UPI के नाम पर कॉल संदिग्ध हो सकती है।"
                if language == "hi"
                else "An international (non-+91) caller claiming to be an Indian bank, KYC desk, UPI app, or authority is a strong scam indicator."
            )
        else:
            score += 20
            notes.append(
                "यह एक अंतर्राष्ट्रीय नंबर दिख रहा है; अनजान होने पर सावधानी बरतें।"
                if language == "hi"
                else "This appears to be an international number; be cautious if you were not expecting a call from abroad."
            )

    # 3. Official Indian helpline note (1930)
    if digits == "1930":
        notes.append(
            "1930 भारत की आधिकारिक साइबर अपराध हेल्पलाइन है। फिर भी कॉल करने वाला कभी OTP या PIN नहीं मांगेगा।"
            if language == "hi"
            else "1930 is India's official cybercrime helpline — note that real officials will never ask for your OTP or UPI PIN."
        )
    # 4. Indian mobile format anomaly check
    elif national_10:
        if national_10[0] not in ("6", "7", "8", "9"):
            score += 25
            notes.append(
                "यह मानक भारतीय मोबाइल नंबर श्रृंखला (6-9) से शुरू नहीं होता।"
                if language == "hi"
                else "This number does not start with a standard Indian mobile prefix (6–9); it could be a landline, virtual, or spoofed caller ID."
            )
        # Repeated or simple sequential pattern
        if len(set(national_10)) <= 2:
            score += 30
            notes.append(
                "इस नंबर में बार-बार दोहराए गए अंक हैं, जो अनौपचारिक/परीक्षण या नकली पैटर्न हो सकता है।"
                if language == "hi"
                else "The number uses highly repeated digits, which is unusual for a normal verified number."
            )
        elif national_10 in ("1234567890", "0123456789", "9876543210"):
            score += 25
            notes.append(
                "यह एक क्रमिक/नमूना नंबर जैसा दिखता है।"
                if language == "hi"
                else "The number follows a sequential sample pattern."
            )

    # 5. Premium-rate prefix check
    if digits.startswith(PREMIUM_PREFIXES):
        score += 30
        notes.append(
            "यह प्रीमियम-रेट प्रीफ़िक्स जैसा दिख रहा है; कॉलबैक करने से पहले जांचें।"
            if language == "hi"
            else "This number matches a premium-rate prefix pattern; verify before calling back."
        )

    # 6. Toll-free style caution when combined with urgent/bank context
    if (
        (digits.startswith("1800") or digits.startswith("1860"))
        and context_text
        and CLAIMING_LOCAL_BANK_RE.search(context_text)
    ):
        score += 10
        notes.append(
            "टोल-फ्री नंबर भी स्पूफ हो सकते हैं — आधिकारिक बैंक ऐप या कार्ड पर लिखे नंबर से दोबारा कॉल करें।"
            if language == "hi"
            else "Even toll-free caller IDs can be spoofed — call back using the official number on your card or bank app."
        )

    # If no heuristic note fired
    if not notes:
        notes.append(
            "इस नंबर के पैटर्न में कोई स्पष्ट तकनीकी गड़बड़ी नहीं मिली। फिर भी यह पुष्टि नहीं करता कि कॉलर असली है।"
            if language == "hi"
            else "No obvious format anomaly was found for this number. However, this does not verify that the caller is genuine."
        )

    scam_rate = min(100, max(0, score))
    return PhoneAnalysis(
        display_number=display,
        valid_format=valid_format,
        scam_rate=scam_rate,
        risk=_band(scam_rate),
        is_demo_sample=is_demo_sample,
        notes=notes,
        disclaimer=_disclaimer(language),
    )
