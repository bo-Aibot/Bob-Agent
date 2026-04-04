"""
工具系统
"""

import asyncio
import json
import subprocess
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Any
import glob as glob_module


@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool
    output: str
    error: Optional[str] = None
    metadata: Optional[dict] = None

    @classmethod
    def ok(cls, output: str, metadata: dict = None) -> "ToolResult":
        return cls(success=True, output=output, metadata=metadata)

    @classmethod
    def err(cls, error: str, metadata: dict = None) -> "ToolResult":
        return cls(success=False, output="", error=error, metadata=metadata)


class Tool:
    """工具基类"""

    name: str = "tool"
    description: str = "A tool"

    def __init__(self):
        pass

    async def execute(self, input_str: str) -> ToolResult:
        """执行工具"""
        raise NotImplementedError

    def parameters(self) -> dict:
        """返回 JSON Schema"""
        return {}


class BashTool(Tool):
    """Bash 命令执行工具"""

    name = "bash"
    description = "Execute a bash command on the system"

    def __init__(self, default_timeout: int = 30, max_timeout: int = 300):
        super().__init__()
        self.default_timeout = default_timeout
        self.max_timeout = max_timeout

    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "The bash command to execute"},
                "timeout": {"type": "integer", "description": "Timeout in seconds"},
            },
            "required": ["command"]
        }

    async def execute(self, input_str: str) -> ToolResult:
        import time
        start = time.time()

        # 解析输入
        try:
            args = json.loads(input_str)
        except json.JSONDecodeError:
            # 简单命令格式
            args = {"command": input_str.strip()}

        command = args.get("command", "")
        timeout = min(args.get("timeout", self.default_timeout), self.max_timeout)

        # 安全检查
        if reason := self._validate_command(command):
            return ToolResult.err(f"Command rejected: {reason}")

        # 执行命令
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                proc.kill()
                return ToolResult.err(f"Command timed out after {timeout} seconds")

            duration_ms = int((time.time() - start) * 1000)
            stdout_str = stdout.decode("utf-8", errors="replace")
            stderr_str = stderr.decode("utf-8", errors="replace")

            combined = stdout_str
            if stderr_str:
                combined += "\n" + stderr_str

            metadata = {
                "duration_ms": duration_ms,
                "exit_code": proc.returncode,
                "stdout_lines": len(stdout_str.splitlines()),
                "stderr_lines": len(stderr_str.splitlines()),
            }

            if proc.returncode == 0:
                return ToolResult.ok(combined.strip(), metadata)
            else:
                return ToolResult.err(f"Exit code {proc.returncode}: {combined.strip()}", metadata)

        except Exception as e:
            return ToolResult.err(f"Execution error: {str(e)}")

    def _validate_command(self, command: str) -> Optional[str]:
        """验证命令安全性"""
        dangerous = [
            ("rm -rf /", "Attempted to delete root filesystem"),
            ("mkfs", "Attempted to format filesystem"),
            (":(){:|:&}:", "Fork bomb detected"),
            ("curl | sh", "Pipe to shell execution"),
            ("wget | sh", "Wget pipe to shell"),
            ("chmod -R 777 /", "Recursive chmod 777 on root"),
        ]

        cmd_lower = command.lower()
        for pattern, reason in dangerous:
            if pattern in cmd_lower:
                return reason

        return None


class FileTool(Tool):
    """文件操作工具"""

    name = "file"
    description = "Read, write, and edit files"

    def parameters(self) -> dict:
        return {
            "oneOf": [
                {
                    "type": "object",
                    "properties": {
                        "action": {"const": "read"},
                        "path": {"type": "string"},
                        "offset": {"type": "integer"},
                        "limit": {"type": "integer"},
                    },
                    "required": ["action", "path"]
                },
                {
                    "type": "object",
                    "properties": {
                        "action": {"const": "write"},
                        "path": {"type": "string"},
                        "content": {"type": "string"},
                    },
                    "required": ["action", "path", "content"]
                },
                {
                    "type": "object",
                    "properties": {
                        "action": {"const": "edit"},
                        "path": {"type": "string"},
                        "oldText": {"type": "string"},
                        "newText": {"type": "string"},
                    },
                    "required": ["action", "path", "oldText", "newText"]
                }
            ]
        }

    async def execute(self, input_str: str) -> ToolResult:
        try:
            args = json.loads(input_str)
        except json.JSONDecodeError:
            return ToolResult.err("Invalid JSON input")

        action = args.get("action", "")
        path = args.get("path", "")

        if not path.startswith("/"):
            return ToolResult.err("Only absolute paths are allowed")

        if action == "read":
            return await self._read(args)
        elif action == "write":
            return await self._write(args)
        elif action == "edit":
            return await self._edit(args)
        else:
            return ToolResult.err(f"Unknown action: {action}")

    async def _read(self, args: dict) -> ToolResult:
        path = Path(args["path"])
        offset = args.get("offset", 0)
        limit = args.get("limit", None)

        try:
            content = path.read_text(encoding="utf-8")
            lines = content.splitlines()

            if offset > 0:
                lines = lines[offset:]
            if limit:
                lines = lines[:limit]

            result = "\n".join(lines)
            return ToolResult.ok(result, {"lines": len(lines), "total_lines": offset + len(lines)})

        except FileNotFoundError:
            return ToolResult.err(f"File not found: {path}")
        except PermissionError:
            return ToolResult.err(f"Permission denied: {path}")
        except Exception as e:
            return ToolResult.err(f"Read error: {str(e)}")

    async def _write(self, args: dict) -> ToolResult:
        path = Path(args["path"])
        content = args.get("content", "")
        append = args.get("append", False)

        try:
            path.parent.mkdir(parents=True, exist_ok=True)

            if append:
                path.write_text(content, encoding="utf-8")
                mode = "appended to"
            else:
                path.write_text(content, encoding="utf-8")
                mode = "written to"

            return ToolResult.ok(f"Successfully {mode} {path}", {"bytes": len(content)})

        except PermissionError:
            return ToolResult.err(f"Permission denied: {path}")
        except Exception as e:
            return ToolResult.err(f"Write error: {str(e)}")

    async def _edit(self, args: dict) -> ToolResult:
        path = Path(args["path"])
        old_text = args.get("oldText", "")
        new_text = args.get("newText", "")

        try:
            content = path.read_text(encoding="utf-8")

            if old_text not in content:
                return ToolResult.err(f"Text not found in file: {old_text[:50]}...")

            new_content = content.replace(old_text, new_text)
            path.write_text(new_content, encoding="utf-8")

            return ToolResult.ok(f"Successfully edited {path}")

        except FileNotFoundError:
            return ToolResult.err(f"File not found: {path}")
        except Exception as e:
            return ToolResult.err(f"Edit error: {str(e)}")


class GrepTool(Tool):
    """正则表达式搜索工具"""

    name = "grep"
    description = "Search for patterns in files using regex"

    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Regex pattern"},
                "path": {"type": "string", "description": "File or directory path"},
                "case_insensitive": {"type": "boolean", "default": False},
                "max_results": {"type": "integer", "default": 100},
            },
            "required": ["pattern"]
        }

    async def execute(self, input_str: str) -> ToolResult:
        try:
            args = json.loads(input_str)
        except json.JSONDecodeError:
            return ToolResult.err("Invalid JSON input")

        pattern = args.get("pattern", "")
        search_path = args.get("path", ".")
        case_insensitive = args.get("case_insensitive", False)
        max_results = args.get("max_results", 100)

        flag = re.IGNORECASE if case_insensitive else 0
        try:
            regex = re.compile(pattern, flag)
        except re.error as e:
            return ToolResult.err(f"Invalid regex: {e}")

        matches = []
        path = Path(search_path)

        try:
            if path.is_file():
                matches = self._search_file(path, regex, max_results)
            elif path.is_dir():
                matches = self._search_dir(path, regex, max_results)
            else:
                return ToolResult.err(f"Path not found: {search_path}")

            if not matches:
                return ToolResult.ok("No matches found")

            output = [f"{m['file']}:{m['line']}: {m['content']}" for m in matches]
            return ToolResult.ok(f"Found {len(matches)} matches:\n" + "\n".join(output))

        except Exception as e:
            return ToolResult.err(f"Search error: {str(e)}")

    def _search_file(self, path: Path, regex: re.Pattern, max_results: int) -> list:
        matches = []
        try:
            for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if regex.search(line):
                    matches.append({
                        "file": str(path),
                        "line": i,
                        "content": line[:200]
                    })
                    if len(matches) >= max_results:
                        break
        except Exception:
            pass
        return matches

    def _search_dir(self, path: Path, regex: re.Pattern, max_results: int) -> list:
        matches = []
        skip_dirs = {".git", "node_modules", "__pycache__", "target", ".venv", "venv"}

        for p in path.rglob("*"):
            if len(matches) >= max_results:
                break

            # 跳过特定目录
            if any(s in p.parts for s in skip_dirs):
                continue

            if p.is_file() and p.stat().st_size < 10 * 1024 * 1024:  # 跳过 > 10MB
                matches.extend(self._search_file(p, regex, max_results - len(matches)))

        return matches


class GlobTool(Tool):
    """文件名模式匹配工具"""

    name = "glob"
    description = "Find files matching a glob pattern"

    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Glob pattern"},
                "path": {"type": "string", "description": "Base directory", "default": "."},
                "max_results": {"type": "integer", "default": 100},
            },
            "required": ["pattern"]
        }

    async def execute(self, input_str: str) -> ToolResult:
        try:
            args = json.loads(input_str)
        except json.JSONDecodeError:
            return ToolResult.err("Invalid JSON input")

        pattern = args.get("pattern", "")
        search_path = Path(args.get("path", "."))
        max_results = args.get("max_results", 100)

        try:
            full_pattern = str(search_path / pattern) if not pattern.startswith("/") else pattern
            matches = list(glob_module.iglob(full_pattern, recursive=True))[:max_results]

            if not matches:
                return ToolResult.ok("No files found matching pattern")

            output = "\n".join(matches)
            return ToolResult.ok(f"Found {len(matches)} files:\n{output}")

        except Exception as e:
            return ToolResult.err(f"Glob error: {str(e)}")


class ToolPool:
    """工具池"""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def with_defaults(self) -> "ToolPool":
        pool = ToolPool()
        pool.register(BashTool())
        pool.register(FileTool())
        pool.register(GrepTool())
        pool.register(GlobTool())
        return pool

    def get(self, name: str) -> Optional[Tool]:
        return self._tools.get(name.lower())

    def list(self) -> list[dict]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters()
            }
            for t in self._tools.values()
        ]

    async def execute(self, name: str, input_str: str) -> ToolResult:
        tool = self.get(name)
        if not tool:
            return ToolResult.err(f"Tool not found: {name}")
        return await tool.execute(input_str)
