from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from aksis.shared.types import new_id, utc_now


@dataclass
class Workspace:
    name: str
    root_path: str
    id: str = field(default_factory=new_id)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
