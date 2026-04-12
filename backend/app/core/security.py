"""PII handling helpers.

Only a stub today so the import path is stable. Real HMAC-based hashing
using `settings.pii_hash_salt` lands with the first endpoint that
accepts user data.
"""

from __future__ import annotations


def redact(value: str | None, *, keep: int = 0) -> str | None:
    """Return a redacted form of `value`, preserving the last `keep` chars.

    Empty / None inputs pass through unchanged so callers do not need to
    null-check before logging.
    """
    if value is None or value == "":
        return value
    if keep <= 0 or keep >= len(value):
        return "***"
    return f"***{value[-keep:]}"
