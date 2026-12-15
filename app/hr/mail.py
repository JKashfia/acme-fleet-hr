"""Sending letters (SRS-OUT-05). The default sender writes UTF-8 .eml files.

No real mail server is used. MAIL_FAIL_MODE=always makes every send fail, to
try the retry schedule by hand.
"""

import uuid
from email.message import EmailMessage
from email.policy import SMTPUTF8
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings

FROM_ADDRESS = "hr-letters@acme-logistics.example"


class MailError(Exception):
    """A letter could not be sent."""


class MailSender(Protocol):
    def send(self, to: str, subject: str, body: str) -> None:
        """Send one letter; raise on failure."""
        ...


class EmlFileMailSender:
    """Writes each letter as a UTF-8 .eml file in a folder."""

    def __init__(self, output_dir: str | Path, fail_mode: str = "") -> None:
        self.output_dir = Path(output_dir)
        self.fail_mode = fail_mode

    def send(self, to: str, subject: str, body: str) -> None:
        if self.fail_mode == "always":
            raise MailError("Mail sending is switched off (MAIL_FAIL_MODE=always)")
        message = EmailMessage(policy=SMTPUTF8)
        message["From"] = FROM_ADDRESS
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body, charset="utf-8", cte="8bit")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / f"{uuid.uuid4().hex}.eml"
        path.write_bytes(message.as_bytes())


def get_mail_sender() -> MailSender:
    """FastAPI dependency: the configured sender (tests replace it)."""
    settings = get_settings()
    return EmlFileMailSender(settings.mail_output_dir, settings.mail_fail_mode)
