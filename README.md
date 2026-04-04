# Bob Agent 🐉

> 基于 Claude Code 架构的本地 Agent 工作流系统

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![Ollama](https://img.shields.io/badge/ollama-Ready-green.svg)](https://ollama.com/)

**Bob Agent** 是一个轻量级的本地 Agent 框架，让你可以基于 Ollama 快速构建自己的 AI 工作流助手。

## 特性

- 🔧 **本地模型支持** - 通过 Ollama 使用 Llama3、Qwen、Mistral 等开源模型
- 🛠️ **内置工具集** - Bash、File、Grep、Glob 等核心工具，开箱即用
- 🔒 **权限控制** - 三级安全模型 (Allow/Deny/Prompt)，保护系统安全
- 💾 **会话管理** - 自动保存和恢复对话历史，支持多会话并行
- 🎯 **跨平台** - Windows/macOS/Linux 纯 Python 实现，无需编译

## 快速开始

### 1. 安装 Python

```bash
# Windows: https://www.python.org/downloads/
# macOS: brew install python3
# Linux: sudo apt install python3

python --version  # 确认 Python 3.10+
```

### 2. 安装 Ollama

```bash
# 下载地址: https://ollama.com/download

# 启动 Ollama 服务
ollama serve

# 下载模型（首次使用）
ollama pull llama3
# 或其他模型
ollama pull qwen2.5:14b
```

### 3. 运行 Bob Agent

```bash
# 克隆项目
git clone https://github.com/your-username/bob-agent.git
cd bob-agent

# 安装依赖
pip install -r requirements.txt

# 交互式对话
python main.py chat

# 单次命令执行
python main.py run "列出当前目录的 .py 文件"

# 健康检查
python main.py health
```

## 命令

```bash
# 交互式对话
python main.py chat

# 单次命令
python main.py run "列出当前目录的 Rust 文件"

# 会话管理
python main.py sessions              # 列出所有会话
python main.py sessions <id>        # 查看会话详情

# 工具列表
python main.py tools

# 健康检查
python main.py health
```

## 交互式对话命令

| 命令 | 说明 |
|------|------|
| `exit`, `quit`, `q` | 退出对话 |
| `clear` | 清空历史 |
| `save` | 保存当前会话 |
| `tools` | 显示可用工具列表 |

## 工具

Bob Agent 内置以下工具，可直接在对话中调用：

| 工具 | 说明 |
|------|------|
| `bash` | 执行系统命令（受权限策略控制） |
| `file` | 读取、写入、编辑文件 |
| `grep` | 正则表达式搜索文件内容 |
| `glob` | 文件名模式匹配 |

## 配置

### 命令行参数

```bash
# 使用不同的模型
python main.py --model qwen2.5:14b chat

# 使用远程 Ollama
python main.py --ollama-url http://192.168.1.100:11434 chat

# 指定会话目录
python main.py --session-dir ./my-sessions chat
```

### 权限级别

在 `src/runtime/permissions.py` 中配置：

- `ALLOW` - 允许执行，不提示
- `DENY` - 拒绝执行
- `PROMPT` - 执行前询问（默认）

## 架构

```
┌─────────────────────────────────────────────────────┐
│                     CLI (Click + Rich)               │
├─────────────────────────────────────────────────────┤
│                  Conversation Loop                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│  │ Session  │  │  Ollama  │  │    ToolPool     │  │
│  │  管理    │  │  Client  │  │ Bash/File/Grep  │  │
│  └──────────┘  └──────────┘  └──────────────────┘  │
├─────────────────────────────────────────────────────┤
│              PermissionPolicy                        │
└─────────────────────────────────────────────────────┘
```

- **CLI** - 命令行界面，基于 Click 和 Rich
- **Conversation Loop** - 对话循环，处理用户输入并调用工具
- **Ollama Client** - 与本地 Ollama 服务通信
- **ToolPool** - 工具池，管理所有可用工具
- **PermissionPolicy** - 权限策略，确保操作安全

## 项目结构

```
bob-agent/
├── main.py                 # 入口文件
├── requirements.txt        # 依赖列表
├── README.md               # 本文件
├── LICENSE                # MIT 许可证
├── src/
│   ├── cli/               # 命令行入口
│   │   └── main.py
│   ├── model/             # 模型客户端
│   │   ├── client.py      # Ollama 通信
│   │   ├── events.py      # 事件处理
│   │   └── types.py       # 类型定义
│   └── runtime/           # 运行时
│       ├── permissions.py # 权限控制
│       ├── session.py     # 会话管理
│       └── tools.py       # 工具注册
└── run.bat / chat.bat     # Windows 快捷脚本
```

## License

MIT License - 详见 [LICENSE](LICENSE) 文件

---

**Bob Agent** - 让每个人都能拥有自己的本地 AI 助手 🐉
