"""Independent preflight tests; every sensitive-looking example is synthetic."""

import pytest

from app.modules.privacy.life_event_input import safe_life_event_query
from app.shared.schemas.domain import SupportedLanguage

PRIVATE_EXAMPLES = (
    "birth NIC 199012345678",
    "birth NIC 901234567V",
    "birth NIC 1990 1234 5678",
    "birth citizen@example.invalid",
    "birth +94 77 123 4567",
    "birth 011 234 5678",
    "birth password=synthetic-value",
    "birth OTP 123456",
    "birth PIN: 1234",
    "birth bank account: 123456",
    "birth bank account number is 123456",
    "birth passport N1234567",
    "birth identity document says synthetic-value",
    "birth Bearer synthetic-access-token-value",
    "birth access_token=synthetic-value",
    "උප්පැන්න OTP 123456",
    "பிறப்பு citizen@example.invalid",
    "birth මුරපදය: synthetic-value",
    "birth கடவுச்சொல்: synthetic-value",
    "birth\u202e private",
)


@pytest.mark.parametrize("value", PRIVATE_EXAMPLES)
@pytest.mark.parametrize("language", list(SupportedLanguage))
def test_private_values_are_not_returned(value, language):
    assert safe_life_event_query(value, language) is None


@pytest.mark.parametrize(
    "value",
    [
        "birth certificate copy",
        "උප්පැන්න",
        "கடவுச்சீட்டு",
        "passport ගැන",
        "Divisional Secretariat birth certificate",
        "How can I reset my password?",
        "OTP help for a government service",
        "bank account opening requirements",
        "civil service retirement pension",
        "  birth   certificate  ",
    ],
)
def test_general_service_questions_remain_usable(value):
    assert safe_life_event_query(value) == " ".join(value.split())


@pytest.mark.parametrize("value", ["", "  ", " x ", "x" * 101])
def test_invalid_query_is_not_returned(value):
    assert safe_life_event_query(value) is None
