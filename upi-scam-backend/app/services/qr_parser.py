"""UPI payment URI parser using urllib.parse."""

import math
from typing import List, Optional
from urllib.parse import parse_qs, urlsplit

from app.schemas.check import PaymentDetails


class UpiParseError(ValueError):
    """Raised when a UPI payment URI is malformed or invalid."""


def parse_upi_uri(uri: str) -> PaymentDetails:
    """Parse and validate a decoded UPI payment URI (upi://pay?...)."""
    if not uri or not uri.strip():
        raise UpiParseError("UPI URI is empty.")

    cleaned = uri.strip()
    try:
        parsed = urlsplit(cleaned)
    except ValueError as exc:
        raise UpiParseError("Malformed UPI URI.") from exc

    if parsed.scheme.lower() != "upi":
        raise UpiParseError("Invalid URI scheme; expected 'upi://'.")

    if parsed.netloc.lower() != "pay":
        raise UpiParseError("Unsupported UPI action; only 'upi://pay' is supported.")

    if not parsed.query:
        raise UpiParseError("UPI URI is missing payment query parameters.")

    params = parse_qs(parsed.query, keep_blank_values=True)
    warnings: List[str] = [
        "Scanning or opening a UPI payment QR/URI may initiate a payment from your account; "
        "it does not mean you will receive money.",
        "Payee VPA and name are unverified self-declared fields from the URI.",
    ]

    for key, values in params.items():
        if len(values) > 1:
            warnings.append(f"Duplicate parameter '{key}' detected in UPI URI.")

    def _first(key: str) -> Optional[str]:
        vals = params.get(key)
        if not vals:
            return None
        val = vals[0].strip()
        return val if val else None

    payee_vpa = _first("pa")
    if not payee_vpa or "@" not in payee_vpa:
        raise UpiParseError("UPI URI is missing a valid payee VPA ('pa').")

    amount = _first("am")
    if amount is not None:
        try:
            numeric_amount = float(amount)
        except ValueError as exc:
            raise UpiParseError("Invalid amount ('am') in UPI URI.") from exc
        if not math.isfinite(numeric_amount) or numeric_amount <= 0:
            raise UpiParseError("Amount ('am') in UPI URI must be a positive number.")

    return PaymentDetails(
        payee_vpa=payee_vpa,
        payee_name=_first("pn"),
        amount=amount,
        currency=_first("cu"),
        transaction_note=_first("tn"),
        merchant_code=_first("mc"),
        transaction_reference=_first("tr"),
        warnings=warnings,
    )
