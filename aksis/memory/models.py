from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import uuid


class MemoryType(Enum):
    WORKSPACE = "workspace"
    SESSION = "session"


@dataclass
class Memory:
    workspace_id: str
    content: str
    memory_type: MemoryType = MemoryType.WORKSPACE
    session_id: str | None = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
