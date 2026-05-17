from __future__ import annotations

import ast
from pathlib import Path

from aksis.retrieval.models import Symbol


class SymbolIndexer:
    """MVP symbol indexer: Python AST first, text fallback handled by retrieval engine."""

    def index_python_file(self, file_path: Path, root: Path) -> list[Symbol]:
        try:
            source = file_path.read_text(encoding="utf-8")
        except Exception:  # noqa: BLE001
            return []
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return []

        symbols: list[Symbol] = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbols.append(
                    Symbol(
                        name=node.name,
                        type="function",
                        file_path=str(file_path.relative_to(root)),
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno),
                    )
                )
            elif isinstance(node, ast.ClassDef):
                symbols.append(
                    Symbol(
                        name=node.name,
                        type="class",
                        file_path=str(file_path.relative_to(root)),
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno),
                    )
                )
        return symbols
