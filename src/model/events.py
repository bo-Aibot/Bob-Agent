"""
事件类型
"""

from dataclasses import dataclass
from typing import Optional

from .types import ToolUse, TokenUsage


@dataclass
class AssistantEvent:
    """Assistant 事件"""
    type: str
    text: Optional[str] = None
    tool_use: Optional[ToolUse] = None
    usage: Optional[TokenUsage] = None

    @classmethod
    def text_delta(cls, text: str) -> "AssistantEvent":
        return cls(type="text_delta", text=text)

    @classmethod
    def tool_use(cls, tool_use: ToolUse) -> "AssistantEvent":
        return cls(type="tool_use", tool_use=tool_use)

    @classmethod
    def usage(cls, usage: TokenUsage) -> "AssistantEvent":
        return cls(type="usage", usage=usage)

    @classmethod
    def message_stop(cls) -> "AssistantEvent":
        return cls(type="message_stop")
