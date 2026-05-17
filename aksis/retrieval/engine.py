from __future__ import annotations

import re
from pathlib import Path

from aksis.retrieval.models import Symbol
from aksis.retrieval.symbol_indexer import SymbolIndexer


class RetrievalEngine:
    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root
        self.indexer = SymbolIndexer()

    def symbol_lookup(self, name: str, max_results: int = 20, path: str | None = None) -> list[Symbol]:
        if not name.strip():
            return []
        roots = self._resolve_roots(path)
        out: list[Symbol] = []

        for root in roots:
            for file_path in root.rglob("*.py"):
                out.extend(self.indexer.index_python_file(file_path, self.workspace_root))
                if len(out) >= max_results * 4:
                    break

        name_l = name.lower()
        exact = [s for s in out if s.name.lower() == name_l]
        partial = [s for s in out if name_l in s.name.lower() and s.name.lower() != name_l]
        ranked = exact + partial
        if ranked:
            return ranked[:max_results]

        return self._fallback_text_lookup(name, roots, max_results)

    def _resolve_roots(self, path: str | None) -> list[Path]:
        if not path:
            return [self.workspace_root]
        resolved = (self.workspace_root / path).resolve()
        if not str(resolved).startswith(str(self.workspace_root)):
            return [self.workspace_root]
        if resolved.is_file():
            return [resolved.parent]
        return [resolved]

    def _fallback_text_lookup(self, name: str, roots: list[Path], max_results: int) -> list[Symbol]:
        pattern = re.compile(rf"\b{re.escape(name)}\b")
        found: list[Symbol] = []
        for root in roots:
            for file_path in root.rglob("*"):
                if not file_path.is_file():
                    continue
                try:
                    text = file_path.read_text(encoding="utf-8")
                except Exception:  # noqa: BLE001
                    continue
                for idx, line in enumerate(text.splitlines(), start=1):
                    if pattern.search(line):
                        found.append(
                            Symbol(
                                name=name,
                                type="text_match",
                                file_path=str(file_path.relative_to(self.workspace_root)),
                                start_line=idx,
                                end_line=idx,
                            )
                        )
                        if len(found) >= max_results:
                            return found
        return found
