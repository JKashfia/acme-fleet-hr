"""Password hashing (QA-91)."""

from app.core.security import hash_password, verify_password


def test_password_hash_verifies_and_is_salted():
    """QA-91: same password gives different hashes; both verify."""
    first = hash_password("correct horse")
    second = hash_password("correct horse")
    assert first != second
    assert "correct horse" not in first
    assert verify_password("correct horse", first)
    assert verify_password("correct horse", second)
    assert not verify_password("wrong horse", first)
    assert not verify_password("correct horse", "not-a-hash")
