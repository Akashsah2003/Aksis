from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Symbol:
    name: str
    type: str
    file_path: str
    start_line: int
    end_line: int
