"""Shared field types for response bodies."""

from datetime import datetime
from typing import Annotated

from pydantic import PlainSerializer

from app.core.dates import to_dhaka_iso

# A UTC time from the database, returned as ISO 8601 in Dhaka time (+06:00) (NFR-02).
DhakaDateTime = Annotated[datetime, PlainSerializer(to_dhaka_iso, return_type=str)]
