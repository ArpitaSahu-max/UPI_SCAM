"""FastAPI routes for UPI Scam-Warning Companion."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import Settings, get_settings
from app.schemas.check import (
    CheckRequest,
    CheckResponse,
    EmergencyGuidanceResponse,
    LanguageCode,
    ParseUpiRequest,
    ParseUpiResponse,
    PhoneAnalysis,
    PhoneCheckRequest,
)
from app.services.advice import (
    build_localized_advice,
    build_score_breakdown,
    get_consolation_quote,
    get_emergency_guidance,
)
from app.services.ai_service import analyze_with_ai
from app.services.detector import DetectionResult, _infer_scam_type, detect_signals
from app.services.phone_checker import (
    analyze_phone_number,
    check_phone_reputation_api,
    is_blocklisted_number,
)
from app.services.qr_parser import UpiParseError, parse_upi_uri
from app.services.risk_engine import calculate_risk, score_to_level


router = APIRouter()


@router.get("/")
async def root(settings: Settings = Depends(get_settings)) -> dict:
    """Return service name and running status."""
    return {
        "service": settings.app_name,
        "status": "running",
        "advisory_notice": "Advisory only; does not intercept payments or guarantee safety.",
    }


@router.get("/health")
async def health() -> dict:
    """Health check endpoint for Render and monitoring."""
    return {"status": "ok"}


@router.post("/check", response_model=CheckResponse)
async def check_content(
    payload: CheckRequest,
    settings: Settings = Depends(get_settings),
) -> CheckResponse:
    """Analyze suspicious text, URL, UPI payment URI, or caller report."""
    if len(payload.content) > settings.max_content_length:
        raise HTTPException(
            status_code=422,
            detail=f"Content exceeds maximum length of {settings.max_content_length} characters.",
        )

    detection = (
        detect_signals(
            payload.type,
            payload.content,
            shortened_hosts=settings.shortened_url_host_set,
            phone_blocklist_hashes=settings.phone_spam_hash_set,
        )
        if payload.content
        else DetectionResult()
    )

    triggered_rules = list(detection.triggered_rules)

    # Check optional phone_number field on type='call' against hashed blocklist too
    if payload.phone_number and is_blocklisted_number(
        payload.phone_number, settings.phone_spam_hash_set
    ):
        if "reported_spam_number" not in triggered_rules:
            triggered_rules.append("reported_spam_number")

    # Optional external phone-reputation API check (graceful fallback on error/timeout)
    if settings.phone_reputation_enabled and "reported_spam_number" not in triggered_rules:
        candidates = []
        if payload.type == "phone" and payload.content:
            candidates.append(payload.content)
        if payload.phone_number:
            candidates.append(payload.phone_number)
        candidates.extend(detection.extracted_phones[:3])
        for candidate in candidates:
            if await check_phone_reputation_api(candidate, settings):
                triggered_rules.append("reported_spam_number")
                break

    risk_score, _ = calculate_risk(triggered_rules)

    phone_analysis = None
    phone_score = 0
    phone_target = payload.content if payload.type == "phone" else payload.phone_number
    if phone_target:
        phone_analysis = analyze_phone_number(
            phone_target,
            context_text="" if payload.type == "phone" else payload.content,
            language=payload.language,
        )
        phone_score = phone_analysis.scam_rate
        if payload.type == "phone":
            risk_score = min(100, max(risk_score, phone_score))
        else:
            combined = risk_score + (phone_score // 2) if triggered_rules else phone_score
            risk_score = min(100, max(risk_score, phone_score, combined))

    risk_level = score_to_level(risk_score)
    reasons, actions = build_localized_advice(
        triggered_rules, risk_level, payload.language
    )

    if phone_analysis and phone_analysis.scam_rate > 0:
        for note in phone_analysis.notes:
            if note not in reasons:
                reasons.append(note)
        phone_action = (
            "इस नंबर पर दोबारा कॉल न करें; अपने बैंक या कंपनी के आधिकारिक नंबर पर ही संपर्क करें।"
            if payload.language == "hi"
            else "Do not call this number back; contact your bank or company only on an official number."
        )
        if phone_action not in actions:
            actions.append(phone_action)

    scam_type = _infer_scam_type(triggered_rules)
    if scam_type == "unknown" and phone_analysis and phone_analysis.scam_rate >= 30:
        scam_type = "suspicious_caller"

    analysis_method = "rules"

    # Optional AI enrichment: never reduces a high-confidence rule-based warning.
    if payload.content and payload.type != "phone":
        ai_result = await analyze_with_ai(
            content=payload.content,
            input_type=payload.type,
            language=payload.language,
            settings=settings,
        )
        if ai_result is not None:
            analysis_method = "rules_and_ai"
            if scam_type == "unknown" and ai_result.scam_type:
                scam_type = ai_result.scam_type
            for extra_reason in ai_result.reasons:
                if extra_reason and extra_reason not in reasons:
                    reasons.append(extra_reason)
            for extra_action in ai_result.actions:
                if extra_action and extra_action not in actions:
                    actions.append(extra_action)

    score_breakdown = build_score_breakdown(
        triggered_rules,
        payload.language,
        phone_score=0 if "reported_spam_number" in triggered_rules and phone_score == 0 else phone_score,
    )

    return CheckResponse(
        risk=risk_level,
        scam_type=scam_type,
        reasons=reasons,
        actions=actions,
        risk_score=risk_score,
        language=payload.language,
        analysis_method=analysis_method,
        payment_details=detection.payment_details,
        score_breakdown=score_breakdown,
        consolation_quote=get_consolation_quote(risk_level, payload.language),
        phone_analysis=phone_analysis,
    )


@router.post("/check-phone", response_model=PhoneAnalysis)
async def check_phone(payload: PhoneCheckRequest) -> PhoneAnalysis:
    """Heuristically analyze a caller phone number (not live telecom data)."""
    return analyze_phone_number(
        payload.phone_number,
        context_text=payload.context,
        language=payload.language,
    )


@router.post("/parse-upi", response_model=ParseUpiResponse)
async def parse_upi(payload: ParseUpiRequest) -> ParseUpiResponse:
    """Parse a decoded UPI payment URI without initiating any payment."""
    try:
        details = parse_upi_uri(payload.uri)
        return ParseUpiResponse(valid=True, payment_details=details)
    except UpiParseError as exc:
        return ParseUpiResponse(valid=False, error=str(exc))


@router.get("/emergency-guidance", response_model=EmergencyGuidanceResponse)
async def emergency_guidance(
    language: LanguageCode = Query(default="en"),
) -> EmergencyGuidanceResponse:
    """Return static 'I already paid' emergency instructions."""
    return get_emergency_guidance(language)
