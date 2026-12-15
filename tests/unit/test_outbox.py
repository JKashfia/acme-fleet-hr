"""Retry schedule (SRS-OUT-03) and the .eml mail sender (SRS-OUT-05)."""

from datetime import timedelta

import pytest

from app.hr.letters_service import next_attempt_delay
from app.hr.mail import EmlFileMailSender, MailError


def test_backoff_schedule_and_max_attempts():
    """QA-89: 1, 5, 15, 60 minutes, then failed after 5."""
    assert [next_attempt_delay(n) for n in (1, 2, 3, 4)] == [
        timedelta(minutes=1), timedelta(minutes=5), timedelta(minutes=15), timedelta(minutes=60)]
    assert next_attempt_delay(5) is None


def test_mail_fail_mode_always_makes_every_send_fail(tmp_path):
    """SRS-OUT-05: MAIL_FAIL_MODE=always makes the default sender fail."""
    with pytest.raises(MailError):
        EmlFileMailSender(tmp_path, fail_mode="always").send("a@example.com", "s", "b")
    assert list(tmp_path.iterdir()) == []
