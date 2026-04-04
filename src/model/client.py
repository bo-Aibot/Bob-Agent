"""
Ollama API 客户端
"""

import httpx
import json
from typing import Optional, Protocol, AsyncIterator
from dataclasses import dataclass

from .types import (
    ApiRequest, Message, TokenUsage,
    ToolUse, AssistantEvent
)


class ApiClient(Protocol):
    """API 客户端协议"""

    async def chat(self, request: ApiRequest) -> tuple[str, list[ToolUse], TokenUsage]:
        """发送聊天请求"""
        ...

    async def stream(self, request: ApiRequest):
        """流式聊天请求"""
        ...


@dataclass
class OllamaResponse:
    """Ollama API 响应"""
    message: dict
    done: bool
    prompt_eval_count: Optional[int] = None
    eval_count: Optional[int] = None


class OllamaClient:
    """Ollama API 客户端"""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        timeout: float = 120.0
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()

    async def health_check(self) -> bool:
        """检查 Ollama 服务是否可用"""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception:
            return False

    async def list_models(self) -> list[str]:
        """列出可用模型"""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            if response.status_code == 200:
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            pass
        return []

    async def chat(self, request: ApiRequest) -> tuple[str, list[ToolUse], TokenUsage]:
        """
        发送聊天请求

        Returns:
            (response_text, tool_uses, token_usage)
        """
        payload = request.to_ollama()
        payload["stream"] = False

        response = await self.client.post(
            f"{self.base_url}/api/chat",
            json=payload
        )

        if response.status_code != 200:
            raise Exception(f"Ollama API error: {response.status_code} - {response.text}")

        data = response.json()
        message = data.get("message", {})
        content = message.get("content", "")

        # 解析工具调用
        tool_uses = self._parse_tool_calls(content)

        # 更新 content，移除工具调用标记
        content = self._strip_tool_markers(content)

        usage = TokenUsage.from_response(data)

        return content, tool_uses, usage

    async def stream(self, request: ApiRequest) -> AsyncIterator[AssistantEvent]:
        """
        流式聊天请求

        Yields:
            AssistantEvent
        """
        payload = request.to_ollama()
        payload["stream"] = True

        async with self.client.stream(
            "POST",
            f"{self.base_url}/api/chat",
            json=payload
        ) as response:
            if response.status_code != 200:
                raise Exception(f"Ollama API error: {response.status_code}")

            async for line in response.aiter_lines():
                if not line.strip():
                    continue

                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue

                message = data.get("message", {})
                content = message.get("content", "")

                if content:
                    yield AssistantEvent.text_delta(content)

                if data.get("done"):
                    usage = TokenUsage.from_response(data)
                    yield AssistantEvent.usage(usage)
                    yield AssistantEvent.message_stop()
                    break

    def _parse_tool_calls(self, content: str) -> list[ToolUse]:
        """从内容中解析工具调用"""
        import re

        # 匹配 [TOOL_CALL: name]\n{input}[/TOOL_CALL]
        pattern = r"\[TOOL_CALL: (\w+)\]\n(.*?)\[/TOOL_CALL\]"
        matches = re.findall(pattern, content, re.DOTALL)

        tool_uses = []
        for i, (name, input_str) in enumerate(matches):
            tool_id = f"tool-{i+1}"
            tool_uses.append(ToolUse(
                id=tool_id,
                name=name.strip(),
                input=input_str.strip()
            ))

        return tool_uses

    def _strip_tool_markers(self, content: str) -> str:
        """移除工具调用标记"""
        import re
        # 移除 [TOOL_CALL: name]\n...\n[/TOOL_CALL]
        pattern = r"\[TOOL_CALL: \w+\]\n.*?\[/TOOL_CALL\]\n?"
        return re.sub(pattern, "", content, flags=re.DOTALL).strip()
