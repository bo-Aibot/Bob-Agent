"""
会话管理
"""

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..model.types import Message, MessageRole, ContentBlock


@dataclass
class SessionMetadata:
    """会话元数据"""
    model: Optional[str] = None
    working_directory: Optional[str] = None
    user_id: Optional[str] = None


@dataclass
class Session:
    """对话会话"""
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    version: int = 1
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    messages: list[dict] = field(default_factory=list)
    metadata: SessionMetadata = field(default_factory=SessionMetadata)

    def add_user_message(self, text: str) -> None:
        """添加用户消息"""
        self.messages.append({
            "role": "user",
            "content": [{"type": "text", "text": text}]
        })
        self.updated_at = datetime.utcnow()

    def add_assistant_message(self, text: str) -> None:
        """添加助手消息"""
        self.messages.append({
            "role": "assistant",
            "content": [{"type": "text", "text": text}]
        })
        self.updated_at = datetime.utcnow()

    def add_tool_call(self, id: str, name: str, input: str) -> None:
        """添加工具调用"""
        self.messages.append({
            "role": "assistant",
            "content": [{
                "type": "tool_use",
                "id": id,
                "name": name,
                "input": input
            }]
        })
        self.updated_at = datetime.utcnow()

    def add_tool_result(self, tool_use_id: str, output: str, is_error: bool = False) -> None:
        """添加工具结果"""
        self.messages.append({
            "role": "tool",
            "content": [{
                "type": "tool_result",
                "tool_use_id": tool_use_id,
                "output": output,
                "is_error": is_error
            }]
        })
        self.updated_at = datetime.utcnow()

    @classmethod
    def session_dir(cls) -> Path:
        """获取会话存储目录"""
        import os
        base = Path(os.environ.get("LOCAL_AGENT_DATA", str(Path.home() / ".local-agent")))
        return base / "sessions"

    def save(self) -> Path:
        """保存会话到文件"""
        session_dir = self.session_dir()
        session_dir.mkdir(parents=True, exist_ok=True)

        path = session_dir / f"{self.session_id}.json"
        data = {
            "session_id": self.session_id,
            "version": self.version,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "messages": self.messages,
            "metadata": asdict(self.metadata)
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        return path

    @classmethod
    def load(cls, session_id: str) -> "Session":
        """从文件加载会话"""
        path = cls.session_dir() / f"{session_id}.json"

        if not path.exists():
            raise FileNotFoundError(f"Session not found: {session_id}")

        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        return cls(
            session_id=data["session_id"],
            version=data.get("version", 1),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            messages=data.get("messages", []),
            metadata=SessionMetadata(**data.get("metadata", {}))
        )

    @classmethod
    def list_sessions(cls) -> list[dict]:
        """列出所有会话"""
        session_dir = cls.session_dir()

        if not session_dir.exists():
            return []

        sessions = []
        for path in session_dir.glob("*.json"):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                sessions.append({
                    "session_id": data["session_id"],
                    "created_at": data["created_at"],
                    "updated_at": data["updated_at"],
                    "message_count": len(data.get("messages", [])),
                    "model": data.get("metadata", {}).get("model")
                })
            except Exception:
                continue

        sessions.sort(key=lambda s: s["updated_at"], reverse=True)
        return sessions

    @classmethod
    def delete(cls, session_id: str) -> bool:
        """删除会话"""
        path = cls.session_dir() / f"{session_id}.json"
        if path.exists():
            path.unlink()
            return True
        return False
