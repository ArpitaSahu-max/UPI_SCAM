"""Request and response schemas for /check, /parse-upi, and /emergency-guidance."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


InputType = Literal["text", "link", "upi", "call", "phone"]
LanguageCode = Literal["en", "hi"]
RiskLevel = Literal["low", "medium", "high"]
AnalysisMethod = Literal["rules", "rules_and_ai"]


class ScoreBreakdownItem(BaseModel):
    """Single heuristic signal contribution for bar-graph visualization."""

    rule: str
    label: str
    weight: int = Field(..., ge=0, le=100)


class PhoneAnalysis(BaseModel):
    """Heuristic caller phone-number risk indicator (not live telecom data)."""

    display_number: str
    valid_format: bool
    scam_rate: int = Field(..., ge=0, le=100)
    risk: RiskLevel
    is_demo_sample: bool = False
    notes: List[str] = Field(default_factory=list)
    disclaimer: str


class CheckRequest(BaseModel):
    """Input payload for POST /check."""

    type: InputType
    content: str = Field(default="", max_length=100000)
    language: LanguageCode = "en"
    phone_number: Optional[str] = Field(default=None, max_length=32)

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        """Trim surrounding whitespace."""
        return value.strip() if value else ""

    @field_validator("phone_number")
    @classmethod
    def clean_phone_number(cls, value: Optional[str]) -> Optional[str]:
        """Trim whitespace and normalize empty string to None."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None

    @model_validator(mode="after")
    def require_content_or_phone(self) -> "CheckRequest":
        """Reject empty content except when type='call' includes a phone_number."""
        if self.type == "call":
            if not self.content and not self.phone_number:
                raise ValueError("Provide what the caller said, a phone number, or both.")
        elif not self.content:
            raise ValueError("Content must not be empty or whitespace-only.")
        return self


class PhoneCheckRequest(BaseModel):
    """Input payload for POST /check-phone."""

    phone_number: str = Field(..., min_length=3, max_length=32)
    context: str = Field(default="", max_length=2000)
    language: LanguageCode = "en"

    @field_validator("phone_number")
    @classmethod
    def phone_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Phone number must not be empty.")
        return cleaned


class PaymentDetails(BaseModel):
    """Parsed UPI payment URI details (unverified)."""

    payee_vpa: Optional[str] = None
    payee_name: Optional[str] = None
    amount: Optional[str] = None
    currency: Optional[str] = None
    transaction_note: Optional[str] = None
    merchant_code: Optional[str] = None
    transaction_reference: Optional[str] = None
    warnings: List[str] = Field(default_factory=list)


class CheckResponse(BaseModel):
    """Response payload for POST /check."""

    risk: RiskLevel
    scam_type: str
    reasons: List[str]
    actions: List[str]
    risk_score: int = Field(..., ge=0, le=100)
    language: LanguageCode
    analysis_method: AnalysisMethod
    payment_details: Optional[PaymentDetails] = None
    score_breakdown: List[ScoreBreakdownItem] = Field(default_factory=list)
    consolation_quote: Optional[str] = None
    phone_analysis: Optional[PhoneAnalysis] = None


class ParseUpiRequest(BaseModel):
    """Input payload for POST /parse-upi."""

    uri: str = Field(..., min_length=1, max_length=4096)

    @field_validator("uri")
    @classmethod
    def uri_must_not_be_blank(cls, value: str) -> str:
        """Reject whitespace-only URI."""
        if not value or not value.strip():
            raise ValueError("UPI URI must not be empty.")
        return value.strip()


class ParseUpiResponse(BaseModel):
    """Response payload for POST /parse-upi."""

    valid: bool
    payment_details: Optional[PaymentDetails] = None
    error: Optional[str] = None


class EmergencyGuidanceResponse(BaseModel):
    """Static emergency guidance for users who already paid."""

    language: LanguageCode
    title: str
    steps: List[str]
    helpline: str
    portal_url: str
    disclaimer: str
    consolation_quote: Optional[str] = None
