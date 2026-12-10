"""Bounded privacy preflight for informational life-event descriptions.

Pattern checks are defense in depth, not comprehensive personal-data detection.
No rejected value is returned, logged or persisted by this module.
"""

import re

from app.modules.privacy.ai_input import inspect_ai_question
from app.shared.schemas.domain import SupportedLanguage

_PRIVATE_VALUE = re.compile(
    r"(?<!\d)(?:\d[ -]?){12}(?!\d)|"
    r"(?<!\d)(?:(?:\+94|0094)\s*|0)[1-9](?:[\s().-]*\d){8}(?!\d)|"
    r"\b(?:otp|pin|cvv|passcode|one[- ]time\s+(?:code|password))"
    r"\s*(?:is\s*|[:=]\s*)?\d{3,8}\b|"
    r"\b(?:bank\s+account|account\s+number|identity\s+document|medical\s+record|"
    r"password|access[_ -]?token|refresh[_ -]?token)\s*[:=]\s*\S+|"
    r"(?:මුරපදය|රහස්\s*අංකය|ගිණුම්\s*අංකය|கடவுச்சொல்|கணக்கு\s*எண்)"
    r"\s*[:=]\s*\S+",
    re.IGNORECASE,
)


def safe_life_event_query(
    value: str, language: SupportedLanguage = SupportedLanguage.ENGLISH
) -> str | None:
    """Return normalized general text, or None without retaining refused text."""
    decision = inspect_ai_question(value, maximum_length=100, language=language)
    text = decision.normalized_question
    if not decision.allowed or text is None or len(text) < 2:
        return None
    if _PRIVATE_VALUE.search(text):
        return None
    return text
