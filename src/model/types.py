"""
数据类型定义
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Any
import json


class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass
class ContentBlock:
    """消息内容块"""
    type: str
    text: Optional[str] = None
    id: Optional[str] = None
    name: Optional[str] = None
    input: Optional[str] = None
    tool_use_id: Optional[str] = None
    output: Optional[str] = None
    is_error: bool = False

    @classmethod
    def text(cls, text: str) -> "ContentBlock":
        return cls(type="text", text=text)

    @classmethod
    def tool_use(cls, id: str, name: str, input: str) -> "ContentBlock":
        return cls(type="tool_use", id=id, name=name, input=input)

    @classmethod
    def tool_result(cls, tool_use_id: str, output: str, is_error: bool = False) -> "ContentBlock":
        return cls(type="tool_result", tool_use_id=tool_use_id, output=output, is_error=is_error)

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class Message:
    """对话消息"""
    role: MessageRole
    content: list[ContentBlock]

    @classmethod
    def user(cls, text: str) -> "Message":
        return cls(role=MessageRole.USER, content=[ContentBlock.text(text)])

    @classmethod
    def assistant(cls, text: str) -> "Message":
        return cls(role=MessageRole.ASSISTANT, content=[ContentBlock.text(text)])

    @classmethod
    def system(cls, text: str) -> "Message":
        return cls(role=MessageRole.SYSTEM, content=[ContentBlock.text(text)])

    def to_dict(self) -> dict:
        return {
            "role": self.role.value,
            "content": [c.to_dict() for c in self.content]
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        role = MessageRole(data["role"])
        content = [ContentBlock(**c) for c in data.get("content", [])]
        return cls(role=role, content=content)


@dataclass
class ToolUse:
    """工具调用"""
    id: str
    name: str
    input: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "input": self.input
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ToolUse":
        return cls(
            id=data["id"],
            name=data["name"],
            input=json.dumps(data.get("input", {}))
        )


@dataclass
class ToolResult:
    """工具执行结果"""
    tool_use_id: str
    output: str
    is_error: bool = False


@dataclass
class TokenUsage:
    """Token 使用量"""
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    @classmethod
    def from_response(cls, data: dict) -> "TokenUsage":
        return cls(
            input_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
            total_tokens=data.get("prompt_eval_count", 0) + data.get("eval_count", 0)
        )


@dataclass
class ApiRequest:
    """API 请求"""
    model: str
    messages: list[Message]
    system: Optional[str] = None
    temperature: float = 0.7
    stream: bool = False

    def to_ollama(self) -> dict:
        """转换为 Ollama API 格式"""
        ollama_messages = []

        # 添加系统消息
        if self.system:
            ollama_messages.append({
                "role": "system",
                "content": self.system
            })

        # 转换消息
        for msg in self.messages:
            if msg.role == MessageRole.SYSTEM:
                continue

            content_parts = []
            for block in msg.content:
                if block.type == "text":
                    content_parts.append(block.text)
                elif block.type == "tool_use":
                    content_parts.append(f"[TOOL_CALL: {block.name}]\n{block.input}[/TOOL_CALL]")
                elif block.type == "tool_result":
                    content_parts.append(block.output)

            ollama_messages.append({
                "role": msg.role.value,
                "content": "\n".join(filter(None, content_parts))
            })

        return {
            "model": self.model,
            "messages": ollama_messages,
            "stream": self.stream,
            "options": {
                "temperature": self.temperature
            }
        }
