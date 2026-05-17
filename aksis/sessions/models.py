from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from aksis.shared.types import new_id, utc_now


class SessionStatus(str, Enum):
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"
    COMPLETED = "COMPLETED"


@dataclass
class Session:
    workspace_id: str
    title: str
    status: SessionStatus = SessionStatus.ACTIVE
    compact_summary: str | None = None
    id: str = field(default_factory=new_id)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
