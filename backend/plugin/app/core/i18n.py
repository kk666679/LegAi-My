"""Lightweight backend internationalization helpers.

The frontend owns the authoritative translation bundles; the backend only needs
to (a) resolve the active locale per request, (b) echo it back for clients, and
(c) expose machine-readable error codes alongside human-readable messages.
"""

from __future__ import annotations

SUPPORTED_LOCALES = {
    "en",
    "ms",
    "zh-CN",
    "zh-TW",
    "ar",
    "id",
    "th",
    "vi",
    "ja",
    "ko",
    "fr",
    "es",
    "tl",
    "km",
    "lo",
    "my",
    "bn",
    "jv",
}

DEFAULT_LOCALE = "en"

# Map common Accept-Language bases to a supported locale.
_BASE_MAP = {
    "en": "en",
    "ms": "ms",
    "zh": "zh-CN",
    "ar": "ar",
    "id": "id",
    "th": "th",
    "vi": "vi",
    "ja": "ja",
    "ko": "ko",
    "fr": "fr",
    "es": "es",
    "fil": "tl",
}


def normalize_locale(value: str | None) -> str | None:
    if not value:
        return None
    v = value.strip()
    if not v:
        return None
    if v in SUPPORTED_LOCALES:
        return v
    low = v.lower()
    # exact case-insensitive
    for loc in SUPPORTED_LOCALES:
        if loc.lower() == low:
            return loc
    # chinese variants
    if low in ("zh", "zh-hans", "zh-sg", "zh-my", "zh-cn"):
        return "zh-CN"
    if low in ("zh-hant", "zh-hk", "zh-tw", "zh-mo"):
        return "zh-TW"
    base = low.split("-")[0]
    if base in _BASE_MAP:
        mapped = _BASE_MAP[base]
        if mapped in SUPPORTED_LOCALES:
            return mapped
    if base in SUPPORTED_LOCALES:
        return base
    return None


def detect_from_header(header: str | None) -> str:
    if not header:
        return DEFAULT_LOCALE
    parts: list[tuple[str, float]] = []
    for chunk in header.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if ";" in chunk:
            lang, qpart = chunk.split(";", 1)
            qstr = qpart.strip()
            try:
                q = float(qstr[2:]) if qstr.startswith("q=") else 1.0
            except ValueError:
                q = 1.0
        else:
            lang, q = chunk, 1.0
        parts.append((lang.strip(), q))
    parts.sort(key=lambda x: x[1], reverse=True)
    for lang, _ in parts:
        loc = normalize_locale(lang)
        if loc:
            return loc
    return DEFAULT_LOCALE


def resolve_locale(
    *,
    user_locale: str | None = None,
    org_locale: str | None = None,
    accept_language: str | None = None,
    cookie_locale: str | None = None,
) -> str:
    for candidate in (cookie_locale, user_locale, org_locale):
        loc = normalize_locale(candidate)
        if loc:
            return loc
    loc = detect_from_header(accept_language)
    return loc or DEFAULT_LOCALE


def locale_direction(locale: str) -> str:
    return "rtl" if locale.startswith("ar") else "ltr"


# Machine-readable error codes (never translated).
class ErrorCode:
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    UPSTREAM_UNAVAILABLE = "UPSTREAM_UNAVAILABLE"
    INTERNAL_ERROR = "INTERNAL_ERROR"
