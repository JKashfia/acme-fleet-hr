"""English and Bangla text for every error code (SRS-MOB-04, NFR-14).

Mobile errors use the driver's language; back-office errors use English.
"""

SUPPORTED_LANGUAGES = ("en", "bn")

MESSAGES: dict[str, dict[str, str]] = {
    "AUTH_INVALID_CREDENTIALS": {
        "en": "Wrong username or password.",
        "bn": "ব্যবহারকারীর নাম বা পাসওয়ার্ড ভুল।",
    },
    "AUTH_REQUIRED": {
        "en": "Please log in again.",
        "bn": "অনুগ্রহ করে আবার লগ ইন করুন।",
    },
    "FORBIDDEN": {
        "en": "Your role is not allowed to do this.",
        "bn": "আপনার ভূমিকায় এই কাজের অনুমতি নেই।",
    },
    "NOT_FOUND": {
        "en": "The record was not found.",
        "bn": "রেকর্ডটি পাওয়া যায়নি।",
    },
    "TRIP_INVALID_STATE": {
        "en": "This trip cannot move from {status} to {target}.",
        "bn": "এই ট্রিপটি {status} অবস্থা থেকে {target} অবস্থায় নেওয়া যাবে না।",
    },
    "DRIVER_BUSY": {
        "en": "The driver already has a started trip.",
        "bn": "এই চালকের একটি ট্রিপ ইতিমধ্যে চলছে।",
    },
    "TRUCK_BUSY": {
        "en": "The truck already has a started trip.",
        "bn": "এই ট্রাকের একটি ট্রিপ ইতিমধ্যে চলছে।",
    },
    "IDEMPOTENCY_KEY_REUSED": {
        "en": "This Idempotency-Key was already used for a different request.",
        "bn": "এই Idempotency-Key আগে অন্য একটি অনুরোধে ব্যবহার করা হয়েছে।",
    },
    "IDEMPOTENCY_KEY_REQUIRED": {
        "en": "The Idempotency-Key header is required.",
        "bn": "Idempotency-Key হেডার দিতে হবে।",
    },
    "RULE_CONFLICT": {
        "en": "Another active rule already uses this template.",
        "bn": "এই টেমপ্লেটের জন্য আরেকটি সক্রিয় নিয়ম আছে।",
    },
    "DUPLICATE": {
        "en": "A record with this {field} already exists.",
        "bn": "এই {field} দিয়ে একটি রেকর্ড আগে থেকেই আছে।",
    },
    "VALIDATION_ERROR": {
        "en": "Some fields are not valid.",
        "bn": "কিছু তথ্য সঠিক নয়।",
    },
    "PLANNED_DATE_IN_PAST": {
        "en": "The planned date cannot be before today.",
        "bn": "পরিকল্পিত তারিখ আজকের আগে হতে পারে না।",
    },
    "TRIP_BLOCKED": {
        "en": "The trip cannot go ahead because a document is not valid.",
        "bn": "একটি কাগজপত্র বৈধ না থাকায় ট্রিপটি শুরু করা যাবে না।",
    },
    "TEMPLATE_INVALID": {
        "en": "The template text is not valid.",
        "bn": "টেমপ্লেটের লেখা সঠিক নয়।",
    },
    "INTERNAL_ERROR": {
        "en": "Something went wrong. Please try again.",
        "bn": "একটি সমস্যা হয়েছে। অনুগ্রহ করে আবার চেষ্টা করুন।",
    },
}


class _Blank(dict[str, object]):
    """Leaves an unknown placeholder empty instead of failing."""

    def __missing__(self, key: str) -> str:
        return ""


def message(code: str, language: str = "en", **values: object) -> str:
    """Text for an error code in the given language, falling back to English."""
    texts = MESSAGES.get(code, MESSAGES["INTERNAL_ERROR"])
    text = texts.get(language, texts["en"])
    return text.format_map(_Blank(values))
