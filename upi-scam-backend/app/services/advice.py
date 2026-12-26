"""Reviewed English and Hindi user-facing reasons, actions, and emergency guidance."""

from typing import Dict, List, Tuple

from app.schemas.check import (
    EmergencyGuidanceResponse,
    LanguageCode,
    RiskLevel,
    ScoreBreakdownItem,
)
from app.services.risk_engine import RULE_WEIGHTS


RULE_LABELS: Dict[str, Dict[str, str]] = {
    "upi_pin_request": {"en": "UPI PIN request", "hi": "UPI PIN की मांग"},
    "reported_spam_number": {"en": "Reported spam number", "hi": "रिपोर्ट किया गया स्पैम नंबर"},
    "otp_theft": {"en": "OTP request", "hi": "OTP की मांग"},
    "urgency_threat": {"en": "Urgency / threat", "hi": "जल्दबाजी / धमकी"},
    "fake_kyc": {"en": "KYC demand", "hi": "KYC की मांग"},
    "fake_cashback": {"en": "Cashback / prize lure", "hi": "कैशबैक / इनाम का लालच"},
    "fake_refund": {"en": "Refund / collect trick", "hi": "रिफंड / कलेक्ट झांसा"},
    "qr_receive_scam": {"en": "QR-to-receive trick", "hi": "QR स्कैन करके पैसे लेने का दावा"},
    "remote_access_scam": {"en": "Remote app / APK", "hi": "रिमोट ऐप / APK"},
    "credential_disclosure": {"en": "Card / banking details", "hi": "कार्ड / बैंकिंग जानकारी"},
    "shortened_url": {"en": "Shortened link", "hi": "छोटा (shortened) लिंक"},
    "non_https_link": {"en": "Unencrypted HTTP link", "hi": "असुरक्षित HTTP लिंक"},
    "ip_address_url": {"en": "Raw IP-address URL", "hi": "सीधे IP पते वाला लिंक"},
    "suspicious_url_pattern": {"en": "Unusual URL pattern", "hi": "असामान्य लिंक बनावट"},
    "malformed_url": {"en": "Malformed URL", "hi": "गलत लिंक प्रारूप"},
    "upi_payment_uri": {"en": "UPI payment request", "hi": "UPI भुगतान लिंक"},
    "malformed_upi_uri": {"en": "Malformed UPI URI", "hi": "गलत UPI लिंक"},
    "phone_heuristic": {"en": "Caller number pattern", "hi": "कॉलर नंबर पैटर्न"},
}


CONSOLATION_QUOTES: Dict[str, Dict[str, str]] = {
    "high": {
        "en": "Take a deep breath — scammers are trained to rush even the smartest people. Pausing to check before you pay is a victory.",
        "hi": "गहरी सांस लें — ठग समझदार से समझदार लोगों पर भी दबाव बनाने में माहिर होते हैं। पैसे भेजने से पहले रुककर जाँच करना आपकी समझदारी है।",
    },
    "medium": {
        "en": "There is no shame in doubting a suspicious message or call. A two-minute pause today protects your hard-earned money.",
        "hi": "संदिग्ध संदेश या कॉल पर शक करने में कोई झिझक नहीं है। आज का दो मिनट का ठहराव आपकी मेहनत की कमाई बचा सकता है।",
    },
    "low": {
        "en": "You are building a great habit by checking before you pay. Calm, careful verification always beats haste.",
        "hi": "पैसे भेजने से पहले जाँच करने की यह आपकी बहुत अच्छी आदत है। जल्दबाजी से बेहतर हमेशा शांत और सावधान जाँच होती है।",
    },
    "emergency": {
        "en": "Please do not blame yourself. Scammers use psychological tricks — acting calmly and quickly right now gives you the best chance of recovery.",
        "hi": "कृपया खुद को दोष न दें। ठग मनोवैज्ञानिक चालों का उपयोग करते हैं — अभी शांत रहकर तुरंत कदम उठाना आपके पैसों की वापसी की सबसे अच्छी उम्मीद है।",
    },
}


def get_consolation_quote(level: str, language: LanguageCode) -> str:
    """Return a warm, reassuring quote for the risk level or emergency flow."""
    entry = CONSOLATION_QUOTES.get(level) or CONSOLATION_QUOTES["low"]
    return entry.get(language) or entry["en"]


def build_score_breakdown(
    triggered_rules: List[str],
    language: LanguageCode,
    phone_score: int = 0,
) -> List[ScoreBreakdownItem]:
    """Build sorted bar-graph breakdown items from unique triggered rules and phone score."""
    items: List[ScoreBreakdownItem] = []
    seen = set()
    for rule_id in triggered_rules:
        if rule_id in seen:
            continue
        seen.add(rule_id)
        weight = RULE_WEIGHTS.get(rule_id, 0)
        if weight <= 0:
            continue
        label_entry = RULE_LABELS.get(rule_id, {})
        label = label_entry.get(language) or label_entry.get("en") or rule_id.replace("_", " ").title()
        items.append(ScoreBreakdownItem(rule=rule_id, label=label, weight=weight))

    if phone_score > 0:
        label_entry = RULE_LABELS["phone_heuristic"]
        items.append(
            ScoreBreakdownItem(
                rule="phone_heuristic",
                label=label_entry.get(language) or label_entry["en"],
                weight=min(100, phone_score),
            )
        )

    items.sort(key=lambda item: item.weight, reverse=True)
    return items


RULE_MESSAGES: Dict[str, Dict[str, Dict[str, str]]] = {
    "upi_pin_request": {
        "en": {
            "reason": "The message appears to ask for a UPI PIN to receive money, which is a common scam pattern.",
            "action": "Never enter your UPI PIN to receive money; a PIN is only required to send money.",
        },
        "hi": {
            "reason": "यह संदेश पैसे प्राप्त करने के लिए UPI PIN मांगता दिख रहा है, जो एक आम धोखाधड़ी का तरीका है।",
            "action": "पैसे प्राप्त करने के लिए कभी भी अपना UPI PIN न डालें; PIN केवल पैसे भेजने के लिए होता है।",
        },
    },
    "otp_theft": {
        "en": {
            "reason": "The message appears to ask you to share an OTP.",
            "action": "Do not share your OTP with anyone, even if they claim to be from your bank or support.",
        },
        "hi": {
            "reason": "यह संदेश आपसे OTP साझा करने के लिए कह रहा है।",
            "action": "अपना OTP किसी के साथ साझा न करें, चाहे कोई खुद को बैंक या कस्टमर केयर से बताए।",
        },
    },
    "urgency_threat": {
        "en": {
            "reason": "The message uses urgent or threatening language about account blocking.",
            "action": "Do not panic or act on threats; verify your account status directly through your official bank app.",
        },
        "hi": {
            "reason": "यह संदेश खाता बंद होने की धमकी या जल्दबाजी का दबाव बना रहा है।",
            "action": "घबराएं नहीं; अपने आधिकारिक बैंक ऐप या वेबसाइट से सीधे स्थिति की जांच करें।",
        },
    },
    "fake_kyc": {
        "en": {
            "reason": "The message demands a KYC update, which is frequently used in phishing attempts.",
            "action": "Complete KYC only through your official bank or UPI app, never via links in messages.",
        },
        "hi": {
            "reason": "यह संदेश KYC अपडेट करने की मांग कर रहा है, जिसका उपयोग अक्सर धोखाधड़ी में किया जाता है।",
            "action": "KYC केवल अपने आधिकारिक बैंक या UPI ऐप से ही करें, संदेश में आए लिंक से नहीं।",
        },
    },
    "fake_cashback": {
        "en": {
            "reason": "The message promises unexpected cashback, a prize, or a reward.",
            "action": "Ignore unexpected prize or cashback claims and do not approve any payment request to claim them.",
        },
        "hi": {
            "reason": "यह संदेश अप्रत्याशित कैशबैक, इनाम या पुरस्कार का वादा कर रहा है।",
            "action": "अनजान इनाम या कैशबैक के दावों को अनदेखा करें और इन्हें पाने के लिए कोई भुगतान स्वीकृत न करें।",
        },
    },
    "fake_refund": {
        "en": {
            "reason": "The message mentions a refund while asking for a fee, PIN, or collect-request approval.",
            "action": "Do not pay a fee or approve a collect request to receive a refund.",
        },
        "hi": {
            "reason": "यह संदेश रिफंड के नाम पर शुल्क, PIN या कलेक्ट रिक्वेस्ट स्वीकृत करने के लिए कह रहा है।",
            "action": "रिफंड पाने के लिए कोई शुल्क न दें और न ही कोई कलेक्ट रिक्वेस्ट स्वीकृत करें।",
        },
    },
    "qr_receive_scam": {
        "en": {
            "reason": "The message asks you to scan a QR code to receive money.",
            "action": "Do not scan a QR code to receive money; scanning a payment QR sends money from your account.",
        },
        "hi": {
            "reason": "यह संदेश पैसे प्राप्त करने के लिए QR कोड स्कैन करने को कह रहा है।",
            "action": "पैसे प्राप्त करने के लिए QR कोड स्कैन न करें; पेमेंट QR स्कैन करने से आपके खाते से पैसे कटते हैं।",
        },
    },
    "remote_access_scam": {
        "en": {
            "reason": "The message asks you to install a remote-access app or unknown APK.",
            "action": "Do not install screen-sharing apps or APK files from unknown sources.",
        },
        "hi": {
            "reason": "यह संदेश आपसे रिमोट-एक्सेस ऐप या अनजान APK इंस्टॉल करने के लिए कह रहा है।",
            "action": "अनजान स्रोतों से स्क्रीन-शेयरिंग ऐप या APK फाइल इंस्टॉल न करें।",
        },
    },
    "credential_disclosure": {
        "en": {
            "reason": "The message asks for sensitive banking credentials such as CVV, ATM PIN, or password.",
            "action": "Never share your CVV, ATM PIN, card number, or netbanking password.",
        },
        "hi": {
            "reason": "यह संदेश CVV, ATM PIN या पासवर्ड जैसी संवेदनशील बैंकिंग जानकारी मांग रहा है।",
            "action": "अपना CVV, ATM PIN, कार्ड नंबर या नेटबैंकिंग पासवर्ड कभी साझा न करें।",
        },
    },
    "shortened_url": {
        "en": {
            "reason": "The input contains a shortened URL that hides the final destination.",
            "action": "Avoid clicking shortened links from unknown senders.",
        },
        "hi": {
            "reason": "इसमें एक छोटा (shortened) लिंक है जो असली वेबसाइट का पता छुपाता है।",
            "action": "अनजान लोगों द्वारा भेजे गए छोटे लिंक पर क्लिक करने से बचें।",
        },
    },
    "non_https_link": {
        "en": {
            "reason": "The link uses unencrypted HTTP instead of HTTPS.",
            "action": "Do not enter sensitive or payment details on non-HTTPS websites.",
        },
        "hi": {
            "reason": "यह लिंक सुरक्षित HTTPS के बजाय साधारण HTTP का उपयोग कर रहा है।",
            "action": "गैर-HTTPS वेबसाइटों पर कोई भी संवेदनशील या भुगतान जानकारी न डालें।",
        },
    },
    "ip_address_url": {
        "en": {
            "reason": "The link uses a raw IP address instead of a standard domain name, which is suspicious.",
            "action": "Do not open or trust payment links that use raw IP addresses.",
        },
        "hi": {
            "reason": "यह लिंक सामान्य डोमेन नाम के बजाय सीधे IP पते का उपयोग कर रहा है, जो संदिग्ध है।",
            "action": "सीधे IP पते वाले भुगतान लिंक पर भरोसा न करें और न ही उन्हें खोलें।",
        },
    },
    "suspicious_url_pattern": {
        "en": {
            "reason": "The URL structure contains unusual patterns that may be misleading.",
            "action": "Verify the official domain carefully before opening any link.",
        },
        "hi": {
            "reason": "इस लिंक की बनावट असामान्य और भ्रामक हो सकती है।",
            "action": "किसी भी लिंक को खोलने से पहले आधिकारिक वेबसाइट का नाम ध्यान से जांचें।",
        },
    },
    "malformed_url": {
        "en": {
            "reason": "The submitted link appears malformed.",
            "action": "Do not attempt to open malformed or broken links.",
        },
        "hi": {
            "reason": "दिया गया लिंक सही प्रारूप में नहीं है।",
            "action": "खराब या अधूरे लिंक को खोलने का प्रयास न करें।",
        },
    },
    "upi_payment_uri": {
        "en": {
            "reason": "This is a UPI payment URI; approving it will send money from your account.",
            "action": "Verify the payee and amount carefully before approving any UPI payment.",
        },
        "hi": {
            "reason": "यह एक UPI भुगतान URI है; इसे स्वीकृत करने पर आपके खाते से पैसे कटेंगे।",
            "action": "किसी भी UPI भुगतान को स्वीकृत करने से पहले प्राप्तकर्ता और राशि की सावधानीपूर्वक जांच करें।",
        },
    },
    "malformed_upi_uri": {
        "en": {
            "reason": "The UPI URI is malformed or missing required payment fields.",
            "action": "Do not proceed with a malformed UPI payment link.",
        },
        "hi": {
            "reason": "यह UPI लिंक गलत है या इसमें आवश्यक भुगतान जानकारी नहीं है।",
            "action": "गलत या अधूरे UPI भुगतान लिंक के साथ आगे न बढ़ें।",
        },
    },
    "reported_spam_number": {
        "en": {
            "reason": "A phone number in this input matched a configured spam blocklist or reputation report (suspicious indicator, not definitive proof).",
            "action": "Do not call this number back, send money, or share OTP/PIN details. Verify only via official bank or company channels.",
        },
        "hi": {
            "reason": "इस इनपुट में मौजूद फ़ोन नंबर कॉन्फ़िगर की गई स्पैम ब्लॉकलिस्ट या रिप्यूटेशन रिपोर्ट से मेल खाता है (संदिग्ध संकेत, पूर्ण प्रमाण नहीं)।",
            "action": "इस नंबर पर वापस कॉल न करें, पैसे न भेजें और OTP/PIN साझा न करें। केवल आधिकारिक बैंक या कंपनी चैनल से पुष्टि करें।",
        },
    },
}


def build_localized_advice(
    triggered_rules: List[str],
    risk: RiskLevel,
    language: LanguageCode,
) -> Tuple[List[str], List[str]]:
    """Build user-friendly reasons and actions in English or Hindi."""
    reasons: List[str] = []
    actions: List[str] = []

    for rule_id in triggered_rules:
        entry = RULE_MESSAGES.get(rule_id)
        if not entry:
            continue
        lang_entry = entry.get(language) or entry["en"]
        if lang_entry["reason"] not in reasons:
            reasons.append(lang_entry["reason"])
        if lang_entry["action"] not in actions:
            actions.append(lang_entry["action"])

    if risk == "low":
        if language == "hi":
            if not reasons:
                reasons.append("कोई स्पष्ट खतरे के संकेत नहीं मिले (No red flags found)।")
            caution = "सावधानी बरतें: यह जांच किसी लेन-देन या संदेश के सुरक्षित होने की गारंटी नहीं देती।"
        else:
            if not reasons:
                reasons.append("No red flags found.")
            caution = "Stay cautious: this check is advisory and does not guarantee that a message or transaction is safe."
        if caution not in actions:
            actions.append(caution)

    return reasons, actions


def get_emergency_guidance(language: LanguageCode) -> EmergencyGuidanceResponse:
    """Return static 'I already paid' emergency instructions."""
    if language == "hi":
        return EmergencyGuidanceResponse(
            language="hi",
            title="यदि आप पहले ही भुगतान कर चुके हैं",
            steps=[
                "जितनी जल्दी हो सके भारत की साइबर धोखाधड़ी हेल्पलाइन 1930 पर कॉल करें।",
                "अपने बैंक या भुगतान ऐप के आधिकारिक चैनल के माध्यम से तुरंत संपर्क करें।",
                "https://cybercrime.gov.in/ पर घटना की रिपोर्ट दर्ज करें।",
                "लेन-देन आईडी, स्क्रीनशॉट और संबंधित साक्ष्य सुरक्षित रखें; किसी के साथ OTP, PIN या पासवर्ड साझा न करें।",
            ],
            helpline="1930",
            portal_url="https://cybercrime.gov.in/",
            disclaimer="यह एक सलाहकारी सेवा है; यह ऐप स्वयं रिपोर्ट दर्ज नहीं करता या बैंक से संपर्क नहीं करता।",
            consolation_quote=get_consolation_quote("emergency", "hi"),
        )

    return EmergencyGuidanceResponse(
        language="en",
        title="If you have already paid",
        steps=[
            "Call India's cyber fraud helpline 1930 as soon as possible.",
            "Contact your bank or payment provider immediately using an official channel.",
            "Report the incident at https://cybercrime.gov.in/.",
            "Preserve transaction IDs, screenshots, and relevant evidence; do not share OTPs, PINs, or passwords with anyone.",
        ],
        helpline="1930",
        portal_url="https://cybercrime.gov.in/",
        disclaimer="This is an advisory tool; it does not file a report or contact your bank on your behalf.",
        consolation_quote=get_consolation_quote("emergency", "en"),
    )
