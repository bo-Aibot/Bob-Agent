#!/usr/bin/env python3
"""
Local Agent - 本地 Agent 工作流系统
基于 Claude Code 架构，使用 Ollama 本地模型

用法:
    python main.py --help
    python main.py chat
    python main.py run "列出当前目录的 .py 文件"
    python main.py health
"""

import asyncio
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from cli import cli

if __name__ == "__main__":
    asyncio.run(cli())
