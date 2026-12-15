"""Idempotent mobile actions (D-06)."""

import hashlib


def request_hash(method: str, path: str, body: bytes) -> str:
    """SHA-256 of the method, path and body; a reused key must match this hash."""
    digest = hashlib.sha256()
    for part in (method.upper().encode("utf-8"), path.encode("utf-8"), body):
        digest.update(len(part).to_bytes(8, "big"))
        digest.update(part)
    return digest.hexdigest()
