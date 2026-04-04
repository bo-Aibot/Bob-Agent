"""
Local Agent CLI
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich import print as rprint

console = Console()


async def cli():
    """主 CLI 入口"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Local Agent - 本地 Agent 工作流系统",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument("--model", "-m", default="llama3", help="Ollama 模型名称")
    parser.add_argument("--ollama-url", default="http://localhost:11434", help="Ollama 服务器地址")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")

    subparsers = parser.add_subparsers(dest="command", help="命令")

    # chat 命令
    chat_parser = subparsers.add_parser("chat", help="启动交互式对话")
    chat_parser.add_argument("prompt", nargs="?", help="初始提示")

    # run 命令
    run_parser = subparsers.add_parser("run", help="运行单次命令")
    run_parser.add_argument("prompt", help="要执行的指令")

    # sessions 命令
    sessions_parser = subparsers.add_parser("sessions", help="列出会话")
    sessions_parser.add_argument("session_id", nargs="?", help="会话 ID")

    # tools 命令
    tools_parser = subparsers.add_parser("tools", help="列出工具")

    # health 命令
    health_parser = subparsers.add_parser("health", help="健康检查")

    args = parser.parse_args(sys.argv[1:])

    if not args.command:
        parser.print_help()
        return

    # 延迟导入以加快启动速度
    from ..model.client import OllamaClient
    from ..runtime.session import Session
    from ..runtime.tools import ToolPool
    from ..runtime.permissions import PermissionPolicy
    from ..model.types import ApiRequest, Message

    client = OllamaClient(base_url=args.ollama_url)

    try:
        if args.command == "chat":
            await run_chat(client, args.model, args.prompt)
        elif args.command == "run":
            await run_once(client, args.model, args.prompt)
        elif args.command == "sessions":
            await list_sessions(args.session_id)
        elif args.command == "tools":
            await list_tools()
        elif args.command == "health":
            await health_check(client)
    finally:
        await client.close()


async def run_chat(client: OllamaClient, model: str, initial_prompt: Optional[str]):
    """运行交互式对话"""
    from ..runtime.tools import ToolPool
    from ..runtime.permissions import PermissionPolicy
    from ..model.types import ApiRequest, Message

    console.print(Panel.fit(
        "[bold cyan]Local Agent[/bold cyan] [dim]v0.1.0[/dim]\n"
        f"Model: {model} | Ollama: {client.base_url}\n\n"
        "Type [bold]exit[/bold] to quit, [bold]clear[/bold] to clear history",
        border_style="cyan"
    ))
    console.print()

    tool_pool = ToolPool.with_defaults()
    permission_policy = PermissionPolicy.strict()
    session = Session()
    session.metadata.model = model

    # 处理初始提示
    if initial_prompt:
        console.print(f"[dim]> {initial_prompt}[/dim]")
        await handle_turn(client, model, tool_pool, permission_policy, session, initial_prompt)

    # 交互循环
    while True:
        try:
            user_input = await asyncio.get_event_loop().run_in_executor(
                None, lambda: console.input("\n[bold green]>[/bold green] ")
            )
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]再见！[/dim]")
            break

        user_input = user_input.strip()
        if not user_input:
            continue

        cmd = user_input.lower()

        if cmd in ("exit", "quit", "q"):
            console.print("[dim]再见！[/dim]")
            break
        elif cmd == "clear":
            session.messages.clear()
            console.print("[dim]历史已清空[/dim]")
            continue
        elif cmd == "save":
            path = session.save()
            console.print(f"[green]✓[/green] 会话已保存: {path.name}")
            continue
        elif cmd == "tools":
            table = Table(title="可用工具")
            table.add_column("名称", style="cyan")
            table.add_column("描述")
            for tool in tool_pool.list():
                table.add_row(tool["name"], tool["description"])
            console.print(table)
            continue

        await handle_turn(client, model, tool_pool, permission_policy, session, user_input)


async def handle_turn(client, model, tool_pool, permission_policy, session, user_input: str):
    """处理单个对话回合"""
    from ..runtime.permissions import PermissionRequest
    from ..model.types import ContentBlock

    session.add_user_message(user_input)

    # 构建请求
    messages = []
    for msg in session.messages:
        role = msg["role"]
        content = msg["content"]
        messages.append(Message(role=role, content=[ContentBlock(**c) for c in content]))

    request = ApiRequest(model=model, messages=messages)

    # 调用模型
    console.print("[dim]🤔思考中...[/dim]", end="")

    try:
        response_text, tool_uses, usage = await client.chat(request)
    except Exception as e:
        console.print(f"\n[red]错误:[/red] {str(e)}")
        return
    finally:
        console.print("\r" + " " * 30 + "\r", end="")

    # 处理工具调用
    for tool_use in tool_uses:
        session.add_tool_call(tool_use.id, tool_use.name, tool_use.input)
        console.print(f"[yellow]🔧[/yellow] {tool_use.name}[{tool_use.id}]")

        # 检查权限
        perm_request = PermissionRequest(tool_name=tool_use.name, input=tool_use.input)
        outcome = permission_policy.authorize(perm_request)

        if outcome == "deny":
            result = "Permission denied"
            session.add_tool_result(tool_use.id, result, is_error=True)
            console.print(f"  [red]✗[/red] {result}")
        else:
            # 执行工具
            result = await tool_pool.execute(tool_use.name, tool_use.input)
            session.add_tool_result(tool_use.id, result.output, is_error=not result.success)
            console.print(f"  [green]✓[/green] {result.output[:200]}...")

    # 添加助手响应
    if response_text:
        session.add_assistant_message(response_text)
        console.print()
        console.print(Markdown(response_text))

    if usage:
        console.print(f"\n[dim]Tokens: ↓{usage.input_tokens} ↑{usage.output_tokens}[/dim]", justify="right")


async def run_once(client, model: str, prompt: str):
    """运行单次命令"""
    from ..runtime.tools import ToolPool
    from ..runtime.permissions import PermissionPolicy
    from ..runtime.session import Session

    console.print(f"[dim]> {prompt}[/dim]\n")

    tool_pool = ToolPool.with_defaults()
    permission_policy = PermissionPolicy.strict()
    session = Session()
    session.metadata.model = model

    await handle_turn(client, model, tool_pool, permission_policy, session, prompt)


async def list_sessions(session_id: Optional[str]):
    """列出或查看会话"""
    from ..runtime.session import Session

    if session_id:
        try:
            session = Session.load(session_id)
            console.print(f"\n[bold]会话 ID:[/bold] {session.session_id}")
            console.print(f"[bold]创建时间:[/bold] {session.created_at}")
            console.print(f"[bold]消息数:[/bold] {len(session.messages)}\n")

            for i, msg in enumerate(session.messages, 1):
                role = msg["role"].upper()
                content = msg["content"][0]
                if content["type"] == "text":
                    console.print(f"{i}. [{role}] {content['text'][:100]}")
                elif content["type"] == "tool_use":
                    console.print(f"{i}. [{role}] 🔧 {content['name']}: {content['input'][:50]}...")
                elif content["type"] == "tool_result":
                    console.print(f"{i}. [TOOL] {content['output'][:100]}...")

        except FileNotFoundError:
            console.print(f"[red]会话不存在:[/red] {session_id}")
    else:
        sessions = Session.list_sessions()

        if not sessions:
            console.print("[dim]暂无会话记录[/dim]")
            return

        table = Table(title="会话列表")
        table.add_column("ID", style="cyan")
        table.add_column("消息数", justify="right")
        table.add_column("更新时间", style="dim")
        table.add_column("模型")

        for s in sessions:
            table.add_row(
                s["session_id"][:8] + "...",
                str(s["message_count"]),
                s["updated_at"][:19],
                s.get("model", "-") or "-"
            )

        console.print(table)


async def list_tools():
    """列出可用工具"""
    from ..runtime.tools import ToolPool

    tool_pool = ToolPool.with_defaults()

    table = Table(title="可用工具")
    table.add_column("名称", style="cyan")
    table.add_column("描述")

    for tool in tool_pool.list():
        table.add_row(tool["name"], tool["description"])

    console.print(table)


async def health_check(client):
    """健康检查"""
    from ..model.client import OllamaClient

    console.print(Panel.fit("[bold]Local Agent 健康检查[/bold]", border_style="cyan"))
    console.print()

    console.print(f"[bold]Ollama:[/bold] {client.base_url}")

    if await client.health_check():
        console.print("[green]✓[/green] Ollama 服务正常")

        models = await client.list_models()
        if models:
            console.print(f"\n[bold]可用模型 ({len(models)}):[/bold]")
            for model in models[:10]:
                console.print(f"  • {model}")
            if len(models) > 10:
                console.print(f"  ... 还有 {len(models) - 10} 个模型")
        else:
            console.print("[yellow]⚠[/yellow] 未找到已下载的模型")
            console.print("  运行 [cyan]ollama pull llama3[/cyan] 下载模型")
    else:
        console.print("[red]✗[/red] Ollama 服务无响应")
        console.print()
        console.print("[bold]请确保 Ollama 正在运行:[/bold]")
        console.print("  1. 启动 Ollama: [cyan]ollama serve[/cyan]")
        console.print("  2. 下载模型: [cyan]ollama pull llama3[/cyan]")


# 如果直接运行此文件
if __name__ == "__main__":
    asyncio.run(cli())
