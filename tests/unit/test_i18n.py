"""English and Bangla messages for every error code (SRS-MOB-04, NFR-14)."""

from app.core.i18n import MESSAGES, SUPPORTED_LANGUAGES, message

ERROR_CODES = {
    "AUTH_INVALID_CREDENTIALS", "AUTH_REQUIRED", "FORBIDDEN", "NOT_FOUND",
    "TRIP_INVALID_STATE", "DRIVER_BUSY", "TRUCK_BUSY", "IDEMPOTENCY_KEY_REUSED",
    "IDEMPOTENCY_KEY_REQUIRED", "RULE_CONFLICT", "DUPLICATE", "VALIDATION_ERROR",
    "PLANNED_DATE_IN_PAST", "TRIP_BLOCKED", "TEMPLATE_INVALID", "INTERNAL_ERROR",
}


def _has_bangla(text: str) -> bool:
    return any("ঀ" <= char <= "৿" for char in text)


def test_every_error_code_has_english_and_bangla_message():
    assert set(MESSAGES) == ERROR_CODES
    for code, texts in MESSAGES.items():
        for language in SUPPORTED_LANGUAGES:
            assert texts.get(language), f"{code} has no {language} message"
        assert _has_bangla(texts["bn"]), f"{code} Bangla message has no Bangla text"
    assert message("NOT_FOUND", "bn") == MESSAGES["NOT_FOUND"]["bn"]
    assert message("NOT_FOUND", "fr") == MESSAGES["NOT_FOUND"]["en"]
