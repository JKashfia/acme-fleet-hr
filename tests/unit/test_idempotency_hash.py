"""Idempotency request hash (QA-90)."""

from app.idempotency.service import request_hash


def test_request_hash_differs_for_different_path_or_body():
    """QA-90: same request gives the same hash; different path or body differs."""
    base = request_hash("POST", "/mobile/v1/trips/1/start", b"")
    assert base == request_hash("POST", "/mobile/v1/trips/1/start", b"")
    assert base != request_hash("POST", "/mobile/v1/trips/2/start", b"")
    assert base != request_hash("POST", "/mobile/v1/trips/1/complete", b"")
    assert base != request_hash("POST", "/mobile/v1/trips/1/start", b'{"note":"x"}')
