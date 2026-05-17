from __future__ import annotations

import asyncio
import os
from pathlib import Path

from aksis.tools.runtime import ToolRuntime


def test_tool_runtime_write_and_read(tmp_path: Path) -> None:
    tools = ToolRuntime(workspace_root=str(tmp_path))
    write_result = asyncio.run(
        tools.execute("write_file", {"path": "notes/a.txt", "content": "hello"})
    )
    assert write_result["success"] is True

    read_result = asyncio.run(tools.execute("read_file", {"path": "notes/a.txt"}))
    assert read_result["success"] is True
    assert read_result["content"] == "hello"


def test_tool_runtime_blocks_escape_path(tmp_path: Path) -> None:
    tools = ToolRuntime(workspace_root=str(tmp_path))
    result = asyncio.run(tools.execute("read_file", {"path": "../secret.txt"}))
    assert result["success"] is False
    assert "escapes workspace root" in result["error"]


def test_tool_runtime_terminal(tmp_path: Path) -> None:
    tools = ToolRuntime(workspace_root=str(tmp_path))
    result = asyncio.run(tools.execute("terminal", {"cmd": "python -c \"print('ok')\""}))
    assert result["success"] is True
    assert "ok" in result["stdout"]


def test_tool_runtime_grep_supports_files_list(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("hello RuntimeEngine world", encoding="utf-8")
    (tmp_path / "b.txt").write_text("nothing here", encoding="utf-8")
    tools = ToolRuntime(workspace_root=str(tmp_path))
    result = asyncio.run(
        tools.execute("grep", {"pattern": "RuntimeEngine", "files": ["a.txt", "b.txt"]})
    )
    assert result["success"] is True
    assert "a.txt:1:hello RuntimeEngine world" in result["content"]


def test_tool_runtime_read_file_accepts_file_path_alias(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir(parents=True, exist_ok=True)
    (tmp_path / "docs" / "LLD.md").write_text("lld content", encoding="utf-8")
    tools = ToolRuntime(workspace_root=str(tmp_path))
    result = asyncio.run(tools.execute("read_file", {"file_path": "docs/LLD.md"}))
    assert result["success"] is True
    assert "lld content" in result["content"]


def test_tool_runtime_read_file_resolves_unique_basename(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir(parents=True, exist_ok=True)
    (tmp_path / "docs" / "LLD.md").write_text("lld content", encoding="utf-8")
    tools = ToolRuntime(workspace_root=str(tmp_path))
    result = asyncio.run(tools.execute("read_file", {"path": "LLD.md"}))
    assert result["success"] is True
    assert "lld content" in result["content"]


def test_tool_runtime_terminal_accepts_command_alias(tmp_path: Path) -> None:
    tools = ToolRuntime(workspace_root=str(tmp_path))
    result = asyncio.run(tools.execute("terminal", {"command": "python -c \"print('ok')\""}))
    assert result["success"] is True
    assert "ok" in result["stdout"]


def test_tool_runtime_terminal_normalizes_common_commands(tmp_path: Path) -> None:
    tools = ToolRuntime(workspace_root=str(tmp_path))
    if os.name == "nt":
        result = asyncio.run(tools.execute("terminal", {"cmd": "ls -l"}))
        assert result["success"] is True
        assert result["command"] == "Get-ChildItem -Force"
    else:
        result = asyncio.run(tools.execute("terminal", {"cmd": "dir"}))
        assert result["success"] is True
        assert result["command"] == "ls -la"


def test_tool_runtime_terminal_accepts_commands_list_alias(tmp_path: Path) -> None:
    tools = ToolRuntime(workspace_root=str(tmp_path))
    result = asyncio.run(
        tools.execute("terminal", {"commands": ["python -c \"print('ok')\""]})
    )
    assert result["success"] is True
    assert "ok" in result["stdout"]
