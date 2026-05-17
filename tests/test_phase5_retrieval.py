from __future__ import annotations

import asyncio
from pathlib import Path

from aksis.retrieval.engine import RetrievalEngine
from aksis.tools.runtime import ToolRuntime


def test_retrieval_engine_symbol_lookup_python_ast(tmp_path: Path) -> None:
    code = """class Workspace:\n    pass\n\ndef open_workspace():\n    return Workspace()\n"""
    (tmp_path / "mod.py").write_text(code, encoding="utf-8")
    engine = RetrievalEngine(tmp_path)
    symbols = engine.symbol_lookup("open_workspace")
    assert symbols
    assert symbols[0].name == "open_workspace"
    assert symbols[0].type == "function"


def test_tool_runtime_symbol_lookup(tmp_path: Path) -> None:
    code = """def RuntimeEngine():\n    return 1\n"""
    (tmp_path / "demo.py").write_text(code, encoding="utf-8")
    tools = ToolRuntime(workspace_root=str(tmp_path))
    result = asyncio.run(tools.execute("symbol_lookup", {"name": "RuntimeEngine"}))
    assert result["success"] is True
    assert result["symbols"]
    assert any(s["name"] == "RuntimeEngine" for s in result["symbols"])
