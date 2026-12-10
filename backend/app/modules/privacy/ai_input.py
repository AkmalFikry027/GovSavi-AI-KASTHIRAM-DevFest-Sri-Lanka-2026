"""Privacy firewall for citizen questions before retrieval or external AI use."""

import re
import unicodedata
from enum import StrEnum

from pydantic import Field

from app.shared.schemas.domain import DomainModel, SupportedLanguage


class AIPrivacyReason(StrEnum):
    ALLOWED = "allowed"
    EMPTY = "empty"
    TOO_LONG = "too_long"
    CONTROL_CHARACTER = "unsupported_control_character"
    SENSITIVE_IDENTIFIER = "sensitive_identifier_detected"
    CONTACT_DETAIL = "contact_detail_detected"
    CREDENTIAL = "credential_detected"
    SENSITIVE_ACCOUNT_OR_DOCUMENT = "sensitive_account_or_document_content"


_SAFE_MESSAGES = {
    AIPrivacyReason.EMPTY: "Please enter a question about a government service.",
    AIPrivacyReason.TOO_LONG: "Please shorten your question and try again.",
    AIPrivacyReason.CONTROL_CHARACTER: (
        "Please remove unsupported control characters and try again."
    ),
    AIPrivacyReason.SENSITIVE_IDENTIFIER: (
        "Please remove personal identity numbers and rephrase without personal information."
    ),
    AIPrivacyReason.CONTACT_DETAIL: (
        "Please remove email addresses or phone numbers and rephrase your question."
    ),
    AIPrivacyReason.CREDENTIAL: (
        "Please do not include passwords, access tokens, or other credentials."
    ),
    AIPrivacyReason.SENSITIVE_ACCOUNT_OR_DOCUMENT: (
        "Please do not include account or private document details. Rephrase without them."
    ),
}
_LOCALIZED_MESSAGES = {
    SupportedLanguage.SINHALA: {
        AIPrivacyReason.EMPTY: "කරුණාකර රාජ්‍ය සේවාවක් පිළිබඳ ප්‍රශ්නයක් ඇතුළත් කරන්න.",
        AIPrivacyReason.TOO_LONG: "ඔබේ ප්‍රශ්නය කෙටි කර නැවත උත්සාහ කරන්න.",
        AIPrivacyReason.CONTROL_CHARACTER: "සහාය නොදක්වන පාලන අක්ෂර ඉවත් කර නැවත උත්සාහ කරන්න.",
        AIPrivacyReason.SENSITIVE_IDENTIFIER: (
            "පුද්ගලික හැඳුනුම් අංක ඉවත් කර පුද්ගලික තොරතුරු නොමැතිව නැවත ලියන්න."
        ),
        AIPrivacyReason.CONTACT_DETAIL: "ඊමේල් ලිපින හෝ දුරකථන අංක ඉවත් කර ප්‍රශ්නය නැවත ලියන්න.",
        AIPrivacyReason.CREDENTIAL: "මුරපද හෝ ප්‍රවේශ ටෝකන ඇතුළත් නොකරන්න.",
        AIPrivacyReason.SENSITIVE_ACCOUNT_OR_DOCUMENT: "ගිණුම් හෝ පෞද්ගලික ලේඛන තොරතුරු ඉවත් කර නැවත ලියන්න.",
    },
    SupportedLanguage.TAMIL: {
        AIPrivacyReason.EMPTY: "அரசாங்கச் சேவை பற்றிய கேள்வியை உள்ளிடவும்.",
        AIPrivacyReason.TOO_LONG: "உங்கள் கேள்வியைச் சுருக்கி மீண்டும் முயற்சிக்கவும்.",
        AIPrivacyReason.CONTROL_CHARACTER: "ஆதரிக்கப்படாத கட்டுப்பாட்டு எழுத்துகளை நீக்கி மீண்டும் முயற்சிக்கவும்.",
        AIPrivacyReason.SENSITIVE_IDENTIFIER: (
            "தனிப்பட்ட அடையாள எண்களை நீக்கி, தனிப்பட்ட தகவலின்றி மீண்டும் எழுதவும்."
        ),
        AIPrivacyReason.CONTACT_DETAIL: "மின்னஞ்சல் முகவரி அல்லது தொலைபேசி எண்ணை நீக்கி மீண்டும் எழுதவும்.",
        AIPrivacyReason.CREDENTIAL: "கடவுச்சொல் அல்லது அணுகல் டோக்கனை உள்ளிட வேண்டாம்.",
        AIPrivacyReason.SENSITIVE_ACCOUNT_OR_DOCUMENT: (
            "கணக்கு அல்லது தனிப்பட்ட ஆவண விவரங்களை நீக்கி மீண்டும் எழுதவும்."
        ),
    },
}

_EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_OLD_NIC = re.compile(r"\b\d{9}[vVxX]\b")
_NEW_NIC = re.compile(r"\b\d{12}\b")
_SPACED_NIC = re.compile(r"(?<!\d)(?:\d[\s-]?){12}(?!\d)")
_PASSPORT = re.compile(r"\b[A-Z]\d{7}\b", re.IGNORECASE)
_SL_PHONE = re.compile(r"(?<!\d)(?:\+94|0094|0)?\s*7\d(?:[\s().-]*\d){7}(?!\d)")
_SL_FIXED_PHONE = re.compile(r"(?<!\d)(?:(?:\+94|0094)\s*|0)[1-9](?:[\s().-]*\d){8}(?!\d)")
_CREDENTIAL = re.compile(
    r"\b(?:bearer\s+[A-Za-z0-9._~+/=-]{12,}|"
    r"(?:my\s+)?(?:api[_ -]?key|access[_ -]?token|refresh[_ -]?token|"
    r"auth(?:entication)?[_ -]?token|"
    r"password|passwd|secret)\b(?:\s+is\s+|\s*[:=]\s*|\s+)\S+|"
    r"(?:otp|pin|cvv|passcode|one[- ]time\s+(?:password|code))\b|"
    r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)\b",
    re.IGNORECASE,
)
_LOCAL_PRIVATE_VALUE = re.compile(
    r"(?:මුරපදය|රහස්\s*අංකය|ගිණුම්\s*අංකය|හැඳුනුම්පත්\s*අංකය|"
    r"கடவுச்சொல்|ரகசிய\s*எண்|கணக்கு\s*எண்|அடையாள\s*அட்டை\s*எண்)"
    r"\s*(?:[:=]|என்பது|is)?\s*\S+",
    re.IGNORECASE,
)
_SENSITIVE_CONTEXT = re.compile(
    r"\b(?:my\s+)?(?:nic|national\s+identity\s+card|passport|bank\s+account|account\s+number|"
    r"identity\s+document|login\s+details|medical\s+record)\b.{0,40}\b(?:is|:|number|no\.?|"
    r"says|shows|contains|reads)\b",
    re.IGNORECASE,
)
_PRIVATE_DOCUMENT_VALUE = re.compile(
    r"\b(?:bank\s+account|account\s+number|identity\s+document|medical\s+record|"
    r"passport\s+(?:number|no)|nic)\s*[:=]\s*\S+",
    re.IGNORECASE,
)
_UNSUPPORTED_BIDI_CONTROLS = frozenset(
    "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"
)


class AIPrivacyDecision(DomainModel):
    allowed: bool
    reason: AIPrivacyReason
    safe_message: str | None = None
    normalized_question: str | None = Field(default=None, repr=False)


def inspect_ai_question(
    question: str,
    *,
    maximum_length: int = 2000,
    language: SupportedLanguage = SupportedLanguage.ENGLISH,
) -> AIPrivacyDecision:
    """Normalize safe text, or deny sensitive-looking content without echoing it."""
    if not isinstance(question, str):
        return _deny(AIPrivacyReason.EMPTY, language)
    normalized = unicodedata.normalize("NFC", question)
    if any(
        (unicodedata.category(char) == "Cc" and char not in "\t\n\r")
        or char in _UNSUPPORTED_BIDI_CONTROLS
        for char in normalized
    ):
        return _deny(AIPrivacyReason.CONTROL_CHARACTER, language)
    normalized = " ".join(normalized.split())
    if not normalized:
        return _deny(AIPrivacyReason.EMPTY, language)
    if len(normalized) > maximum_length:
        return _deny(AIPrivacyReason.TOO_LONG, language)
    if _CREDENTIAL.search(normalized) or _LOCAL_PRIVATE_VALUE.search(normalized):
        return _deny(AIPrivacyReason.CREDENTIAL, language)
    if (
        _EMAIL.search(normalized)
        or _SL_PHONE.search(normalized)
        or _SL_FIXED_PHONE.search(normalized)
    ):
        return _deny(AIPrivacyReason.CONTACT_DETAIL, language)
    if (
        _OLD_NIC.search(normalized)
        or _NEW_NIC.search(normalized)
        or _SPACED_NIC.search(normalized)
        or _PASSPORT.search(normalized)
    ):
        return _deny(AIPrivacyReason.SENSITIVE_IDENTIFIER, language)
    if _SENSITIVE_CONTEXT.search(normalized) or _PRIVATE_DOCUMENT_VALUE.search(normalized):
        return _deny(AIPrivacyReason.SENSITIVE_ACCOUNT_OR_DOCUMENT, language)
    return AIPrivacyDecision(
        allowed=True,
        reason=AIPrivacyReason.ALLOWED,
        normalized_question=normalized,
    )


def _deny(reason: AIPrivacyReason, language: SupportedLanguage) -> AIPrivacyDecision:
    message = _LOCALIZED_MESSAGES.get(language, {}).get(reason, _SAFE_MESSAGES[reason])
    return AIPrivacyDecision(allowed=False, reason=reason, safe_message=message)
