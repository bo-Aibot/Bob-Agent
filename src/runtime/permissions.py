"""
权限控制系统
"""

import re
from enum import Enum
from dataclasses import dataclass


class PermissionMode(str, Enum):
    """权限模式"""
    ALLOW = "allow"   # 白名单，全部允许
    DENY = "deny"     # 黑名单，全部拒绝
    PROMPT = "prompt" # 交互确认


class PermissionOutcome(str, Enum):
    """权限结果"""
    ALLOW = "allow"
    DENY = "deny"


@dataclass
class PermissionRequest:
    """权限请求"""
    tool_name: str
    input: str
    description: str = ""


@dataclass
class PermissionPolicy:
    """权限策略"""
    default_mode: PermissionMode = PermissionMode.PROMPT
    tool_modes: dict[str, PermissionMode] = None
    deny_patterns: list[str] = None

    def __post_init__(self):
        if self.tool_modes is None:
            self.tool_modes = {}
        if self.deny_patterns is None:
            self.deny_patterns = []

    @classmethod
    def strict(cls) -> "PermissionPolicy":
        """创建严格策略"""
        policy = cls(default_mode=PermissionMode.PROMPT)

        # 安全的只读操作默认 Allow
        policy.tool_modes["glob"] = PermissionMode.ALLOW
        policy.tool_modes["grep"] = PermissionMode.ALLOW
        policy.tool_modes["read"] = PermissionMode.ALLOW

        # 危险操作保持 Prompt
        policy.tool_modes["bash"] = PermissionMode.PROMPT
        policy.tool_modes["write"] = PermissionMode.PROMPT
        policy.tool_modes["edit"] = PermissionMode.PROMPT
        policy.tool_modes["delete"] = PermissionMode.PROMPT

        # 添加危险命令模式
        policy.add_deny_pattern(r"(?i)(rm\s+-rf\s+/|mkfs|dd\s+if=)")
        policy.add_deny_pattern(r"(?i)(curl\s+.*\|\s*sh|wget.*\|\s*sh)")
        policy.add_deny_pattern(r"(?i)(chmod\s+777|ssh\s+.*@|nc\s+.*-e)")
        policy.add_deny_pattern(r"(?i):\(\)\{:\|:&\};:")

        return policy

    @classmethod
    def lax(cls) -> "PermissionPolicy":
        """创建宽松策略"""
        return cls(default_mode=PermissionMode.ALLOW)

    def mode_for(self, tool_name: str) -> PermissionMode:
        """获取工具的权限模式"""
        return self.tool_modes.get(tool_name.lower(), self.default_mode)

    def add_deny_pattern(self, pattern: str) -> None:
        """添加拒绝模式（正则表达式）"""
        self.deny_patterns.append(pattern)

    def matches_deny_pattern(self, input_str: str) -> bool:
        """检查输入是否匹配拒绝模式"""
        for pattern in self.deny_patterns:
            try:
                if re.search(pattern, input_str, re.IGNORECASE):
                    return True
            except re.error:
                continue
        return False

    def authorize(self, request: PermissionRequest) -> PermissionOutcome:
        """授权决策"""
        mode = self.mode_for(request.tool_name)

        if mode == PermissionMode.ALLOW:
            if self.matches_deny_pattern(request.input):
                return PermissionOutcome.DENY
            return PermissionOutcome.ALLOW

        elif mode == PermissionMode.DENY:
            return PermissionOutcome.DENY

        else:  # PROMPT
            if self.matches_deny_pattern(request.input):
                return PermissionOutcome.DENY
            # PROMPT 模式下默认询问，这里简化为直接拒绝
            # 实际实现需要交互式确认
            return PermissionOutcome.DENY

    def needs_prompt(self, tool_name: str) -> bool:
        """检查是否需要交互确认"""
        return self.mode_for(tool_name) == PermissionMode.PROMPT
