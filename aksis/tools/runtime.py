from __future__ import annotations

import asyncio
from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess
from typing import Any, Awaitable, Callable


ToolHandler = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


@dataclass
class ToolSpec:
    name: str
    handler: ToolHandler


class ToolRuntime:
    def __init__(self, workspace_root: str, command_timeout_s: int = 20) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.command_timeout_s = command_timeout_s
        self._tools: dict[str, ToolSpec] = {}
        self._register_defaults()

    def available_tools(self) -> list[str]:
        return sorted(self._tools.keys())

    async def execute(self, tool_name: str, args: dict[str, Any] | None) -> dict[str, Any]:
        spec = self._tools.get(tool_name)
        if spec is None:
            return {"success": False, "error": f"Unknown tool '{tool_name}'."}
        try:
            return await spec.handler(args or {})
        except Exception as exc:  # noqa: BLE001
            return {"success": False, "error": str(exc)}

    def _register(self, name: str, handler: ToolHandler) -> None:
        self._tools[name] = ToolSpec(name=name, handler=handler)

    def _register_defaults(self) -> None:
        self._register("read_file", self._read_file)
        self._register("write_file", self._write_file)
        self._register("grep", self._grep)
        self._register("terminal", self._terminal)
        self._register("git_status", self._git_status)
        self._register("git_diff", self._git_diff)

    def _resolve_workspace_path(self, raw_path: str) -> Path:
        target = (self.workspace_root / raw_path).resolve()
        if not str(target).startswith(str(self.workspace_root)):
            raise ValueError("Path escapes workspace root.")
        return target

    async def _read_file(self, args: dict[str, Any]) -> dict[str, Any]:
        path = args.get("path") or args.get("file_path")
        if not path:
            return {"success": False, "error": "Missing required arg: path"}
        target = self._resolve_workspace_path(path)
        if (not target.exists() or not target.is_file()) and "/" not in str(path) and "\\" not in str(path):
            matched = self._find_file_by_basename(str(path))
            if matched is not None:
                target = matched
        if not target.exists() or not target.is_file():
            return {"success": False, "error": f"File not found: {path}"}
        content = target.read_text(encoding="utf-8")
        return {"success": True, "content": content}

    async def _write_file(self, args: dict[str, Any]) -> dict[str, Any]:
        path = args.get("path") or args.get("file_path")
        content = args.get("content")
        if not path:
            return {"success": False, "error": "Missing required arg: path"}
        if content is None:
            return {"success": False, "error": "Missing required arg: content"}
        target = self._resolve_workspace_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(content), encoding="utf-8")
        return {"success": True, "content": f"Wrote {path}"}

    async def _grep(self, args: dict[str, Any]) -> dict[str, Any]:
        pattern = args.get("pattern")
        path = args.get("path", ".")
        files = args.get("files")
        if not pattern:
            return {"success": False, "error": "Missing required arg: pattern"}
        search_targets: list[Path] = []
        if isinstance(files, list) and files:
            for item in files:
                if isinstance(item, str):
                    search_targets.append(self._resolve_workspace_path(item))
        else:
            search_targets.append(self._resolve_workspace_path(path))

        cmd = ["rg", "-n", "--no-heading", str(pattern), *[str(t) for t in search_targets]]
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=str(self.workspace_root),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()
            if proc.returncode not in (0, 1):
                return {"success": False, "error": stderr.decode("utf-8", errors="replace")}
            return {"success": True, "content": stdout.decode("utf-8", errors="replace")}
        except FileNotFoundError:
            return await self._python_grep(pattern, search_targets)

    async def _python_grep(self, pattern: str, targets: list[Path]) -> dict[str, Any]:
        regex = re.compile(pattern)
        matches: list[str] = []
        for target in targets:
            if target.is_file():
                self._scan_file_for_pattern(target, regex, matches)
                continue
            if target.is_dir():
                for file_path in target.rglob("*"):
                    if not file_path.is_file():
                        continue
                    self._scan_file_for_pattern(file_path, regex, matches)
        return {"success": True, "content": "\n".join(matches)}

    def _scan_file_for_pattern(self, file_path: Path, regex: re.Pattern[str], matches: list[str]) -> None:
        try:
            text = file_path.read_text(encoding="utf-8")
        except Exception:  # noqa: BLE001
            return
        rel = file_path.relative_to(self.workspace_root)
        for idx, line in enumerate(text.splitlines(), start=1):
            if regex.search(line):
                matches.append(f"{rel}:{idx}:{line}")

    async def _terminal(self, args: dict[str, Any]) -> dict[str, Any]:
        cmd = args.get("cmd") or args.get("command")
        if cmd is None and "commands" in args:
            commands = args.get("commands")
            if isinstance(commands, list):
                command_parts = [str(part).strip() for part in commands if str(part).strip()]
                if command_parts:
                    separator = "; " if os.name == "nt" else " && "
                    cmd = separator.join(command_parts)
            elif isinstance(commands, str):
                cmd = commands
        if not cmd:
            return {"success": False, "error": "Missing required arg: cmd"}
        normalized_cmd = self._normalize_command_for_platform(cmd)
        shell_cmd = self._shell_command(normalized_cmd)
        try:
            result = await asyncio.to_thread(
                subprocess.run,
                shell_cmd,
                cwd=str(self.workspace_root),
                text=True,
                capture_output=True,
                timeout=self.command_timeout_s,
            )
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Command timed out."}
        return {
            "success": result.returncode == 0,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "command": normalized_cmd,
        }

    def _find_file_by_basename(self, basename: str) -> Path | None:
        candidates = [p for p in self.workspace_root.rglob(basename) if p.is_file()]
        if len(candidates) == 1:
            return candidates[0]
        return None

    def _normalize_command_for_platform(self, cmd: str) -> str:
        stripped = cmd.strip()
        lowered = stripped.lower()
        if os.name == "nt":
            if lowered in {"ls", "ls -l", "ls -la", "ls -lah"}:
                return "Get-ChildItem -Force"
            if lowered == "pwd":
                return "Get-Location"
            if lowered.startswith("cat "):
                path_part = stripped[4:].strip()
                return f"Get-Content {path_part}"
        else:
            if lowered == "dir":
                return "ls -la"
            if lowered.startswith("type "):
                path_part = stripped[5:].strip()
                return f"cat {path_part}"
        return cmd

    def _shell_command(self, cmd: str) -> list[str]:
        if os.name == "nt":
            return ["powershell", "-NoProfile", "-Command", cmd]
        return ["/bin/bash", "-lc", cmd]

    async def _git_status(self, args: dict[str, Any]) -> dict[str, Any]:
        del args
        return await self._terminal({"cmd": "git status --short --branch"})

    async def _git_diff(self, args: dict[str, Any]) -> dict[str, Any]:
        ref = args.get("ref")
        cmd = "git diff" if not ref else f"git diff {ref}"
        return await self._terminal({"cmd": cmd})
