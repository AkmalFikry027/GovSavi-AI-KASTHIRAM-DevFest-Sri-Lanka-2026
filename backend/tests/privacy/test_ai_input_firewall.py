"""Privacy firewall regression tests using synthetic sensitive-looking strings."""

import pytest

from app.modules.privacy.ai_input import AIPrivacyReason, inspect_ai_question
from app.shared.schemas.domain import SupportedLanguage


@pytest.mark.parametrize(
    ("question", "reason"),
    [
        ("My NIC is 199012345678", AIPrivacyReason.SENSITIVE_IDENTIFIER),
        ("My old NIC is 901234567V", AIPrivacyReason.SENSITIVE_IDENTIFIER),
        ("My passport number is N1234567", AIPrivacyReason.SENSITIVE_IDENTIFIER),
        ("Email me at citizen@example.com", AIPrivacyReason.CONTACT_DETAIL),
        ("Call me on 0771234567", AIPrivacyReason.CONTACT_DETAIL),
        ("Bearer abcdefghijklmnopqrstuvwxyz", AIPrivacyReason.CREDENTIAL),
        ("api_key=synthetic-secret-value", AIPrivacyReason.CREDENTIAL),
        ("my authentication token is synthetic-private-token", AIPrivacyReason.CREDENTIAL),
        ("my password is synthetic-private-password", AIPrivacyReason.CREDENTIAL),
        ("My bank account number is 123456", AIPrivacyReason.SENSITIVE_ACCOUNT_OR_DOCUMENT),
    ],
)
def test_sensitive_looking_questions_are_denied_without_echoing_value(
    question: str,
    reason: AIPrivacyReason,
) -> None:
    decision = inspect_ai_question(question)

    assert decision.allowed is False
    assert decision.reason is reason
    assert question not in (decision.safe_message or "")
    assert decision.normalized_question is None


def test_legitimate_numeric_service_question_remains_usable() -> None:
    decision = inspect_ai_question("How do I apply for service 123?")

    assert decision.allowed is True
    assert decision.normalized_question == "How do I apply for service 123?"


def test_question_is_normalized_with_unicode_preserved() -> None:
    decision = inspect_ai_question("  கேள்வி\tසේවාව  ")

    assert decision.allowed is True
    assert decision.normalized_question == "கேள்வி සේවාව"


def test_oversized_and_unsupported_control_input_are_rejected() -> None:
    assert inspect_ai_question("x" * 2001).reason is AIPrivacyReason.TOO_LONG
    assert inspect_ai_question("service\x00question").reason is AIPrivacyReason.CONTROL_CHARACTER
    assert inspect_ai_question("service\u202equestion").reason is AIPrivacyReason.CONTROL_CHARACTER


@pytest.mark.parametrize(
    ("language", "expected_script"),
    [
        (SupportedLanguage.SINHALA, "පුද්ගලික"),
        (SupportedLanguage.TAMIL, "தனிப்பட்ட"),
    ],
)
def test_privacy_rejection_message_uses_requested_language(language, expected_script):  # type: ignore[no-untyped-def]
    decision = inspect_ai_question(
        "My NIC is 199012345678",
        language=language,
    )

    assert decision.allowed is False
    assert expected_script in (decision.safe_message or "")
