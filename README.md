# Bob Agent 🐉

> 基于 Claude Code 架构的**本地 AI 工作流助手** —— 让每个人都能拥有自己的智能代理

[🇨🇳 中文](./README.md) · [🇺🇸 English](./README_EN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![Ollama](https://img.shields.io/badge/ollama-Ready-green.svg)](https://ollama.com/)
[![OpenSource](https://img.shields.io/badge/OpenSource-❤️-red.svg)](https://github.com/bo-Aibot/Bob-Agent)

---

## 📖 项目介绍

**Bob Agent** 是一个轻量级的本地 Agent 框架，参考 [Claude Code](https://docs.anthropic.com/en/docs/claude-code) 的架构设计，基于 Ollama 实现。你可以用它来：

- 🤖 **自动化任务** - 让 AI 帮你执行复杂的命令行任务
- 📁 **文件处理** - 批量重命名、搜索、编辑文件
- 🔍 **代码助手** - 分析代码库、解释逻辑、查找 Bug
- 🛠️ **开发工作流** - 自动化编译、测试、部署流程
- 📊 **数据处理** - 处理日志、分析数据、生成报表

### 为什么选择 Bob Agent？

| 特性 | Bob Agent | 其他方案 |
|------|-----------|----------|
| 🔒 **隐私** | 数据完全本地处理，不上传任何内容 | 云端 API，数据离开你的机器 |
| 💰 **成本** | 完全免费，只需一台电脑 | 按调用次数计费 |
| ⚡ **速度** | 本地模型，延迟低 | 依赖网络和云端算力 |
| 🎛️ **可控性** | 三级权限控制，安全可靠 | 权限不可配置 |
| 🏗️ **扩展性** | 轻松添加自定义工具 | 扩展困难 |

---

## ✨ 核心特性

### 🛠️ 强大的内置工具

```
┌─────────────────────────────────────────────────────┐
│                    Bob Agent Tools                   │
├──────────┬───────────────────────────────────────────┤
│  bash    │ 执行系统命令，文件操作，进程管理           │
├──────────┼───────────────────────────────────────────┤
│  file    │ 读取、写入、编辑任意文件                  │
├──────────┼───────────────────────────────────────────┤
│  grep    │ 正则表达式全文搜索                        │
├──────────┼───────────────────────────────────────────┤
│  glob    │ 按模式匹配文件名                          │
└──────────┴───────────────────────────────────────────┘
```

### 🔒 三级安全权限模型

```
┌─────────────────────────────────────────────────────┐
│              PermissionPolicy 三级安全模型            │
├─────────────────────────────────────────────────────┤
│  🔵 ALLOW   │ 白名单模式 - 完全信任，放行所有操作    │
│  🟡 PROMPT  │ 询问模式 - 危险操作需确认（默认）       │
│  🔴 DENY    │ 黑名单模式 - 拒绝所有操作              │
└─────────────────────────────────────────────────────┘

危险命令自动拦截：
  ✗ rm -rf /           禁止删除系统根目录
  ✗ :(){:|:&};:        禁止 Fork 炸弹
  ✗ mkfs               禁止格式化磁盘
  ✗ curl | sh          禁止管道到 Shell
```

### 💾 会话管理

- 📝 **自动保存** - 对话历史自动持久化
- 🔄 **跨会话恢复** - 重启后继续之前的任务
- 📂 **多会话并行** - 同时处理多个项目
- 🏷️ **会话标签** - 方便分类和管理

### 🤖 模型支持

| 驱动方式 | 支持模型 | 说明 |
|----------|----------|------|
| **Ollama** | Llama3, Qwen, Mistral, Phi, Gemma... | 本地运行，完全免费 |
| **OpenAI** | GPT-4, GPT-3.5 | 云端 API，需密钥 |
| **Claude** | Claude 3, Claude 2 | 云端 API，需密钥 |

---

## 🚀 快速开始

### 环境要求

- **操作系统**: Windows / macOS / Linux
- **Python**: 3.10 或更高版本
- **内存**: 推荐 8GB+（运行大模型）

### 第一步：安装依赖

```bash
# 克隆项目
git clone https://github.com/bo-Aibot/Bob-Agent.git
cd Bob-Agent

# 安装 Python 依赖
pip install -r requirements.txt
```

### 第二步：安装 Ollama

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows: 直接下载 https://ollama.com/download

# 启动 Ollama
ollama serve

# 下载第一个模型（以 Llama3 为例）
ollama pull llama3
```

### 第三步：启动对话

```bash
# 交互式对话
python main.py chat

# 单次命令
python main.py run "帮我分析这个目录的代码结构"

# 查看帮助
python main.py --help
```

---

## 📚 命令参考

### 对话模式命令

| 命令 | 说明 | 示例 |
|------|------|------|
| `chat` | 启动交互式对话 | `python main.py chat` |
| `run` | 执行单次任务 | `python main.py run "列出所有 .py 文件"` |
| `sessions` | 列出所有会话 | `python main.py sessions` |
| `sessions <id>` | 查看指定会话 | `python main.py sessions abc123` |
| `tools` | 显示可用工具 | `python main.py tools` |
| `health` | 健康检查 | `python main.py health` |

### 命令行参数

```bash
# 指定模型
python main.py --model qwen2.5:14b chat

# 指定 Ollama 地址（支持远程）
python main.py --ollama-url http://192.168.1.100:11434 chat

# 指定会话目录
python main.py --session-dir ./my-sessions chat

# 显示详细日志
python main.py --verbose chat
```

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         Bob Agent 整体架构                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │                      CLI 交互层                          │   │
│   │           (Click 命令行 + Rich 彩色输出)                 │   │
│   └─────────────────────────────────────────────────────────┘   │
│                              ↓                                    │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │                    Conversation Loop                     │   │
│   │                  对话循环引擎                             │   │
│   │  ┌───────────┐  ┌───────────┐  ┌───────────────────┐    │   │
│   │  │ Session   │  │  Model    │  │    ToolPool      │    │   │
│   │  │ Manager   │  │  Client   │  │ Bash/File/Grep   │    │   │
│   │  └───────────┘  └───────────┘  └───────────────────┘    │   │
│   └─────────────────────────────────────────────────────────┘   │
│                              ↓                                    │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │                 Permission Policy                        │   │
│   │                    三级安全权限                           │   │
│   └─────────────────────────────────────────────────────────┘   │
│                              ↓                                    │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │              Ollama / OpenAI / Claude                    │   │
│   │                    模型驱动层                            │   │
│   └─────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 模块说明

| 模块 | 文件 | 职责 |
|------|------|------|
| **CLI** | `src/cli/main.py` | 命令行入口，解析用户输入 |
| **Model Client** | `src/model/client.py` | 与 Ollama API 通信 |
| **ToolPool** | `src/runtime/tools.py` | 工具注册与调度 |
| **Session** | `src/runtime/session.py` | 会话状态管理 |
| **Permissions** | `src/runtime/permissions.py` | 权限策略执行 |

---

## 📁 项目结构

```
bob-agent/
├── main.py                 # 🚀 程序入口
├── requirements.txt        # 📦 Python 依赖
├── README.md               # 📖 中文说明文档
├── README_EN.md            # 📖 English README
├── LICENSE                 # 📜 MIT 开源协议
│
├── src/                    # 📂 源代码目录
│   ├── __init__.py
│   ├── cli/                # 🖥️ 命令行接口
│   │   ├── __init__.py
│   │   └── main.py         # Click 命令定义
│   │
│   ├── model/              # 🤖 模型驱动
│   │   ├── __init__.py
│   │   ├── client.py       # Ollama API 客户端
│   │   ├── events.py       # 事件处理
│   │   └── types.py        # 类型定义
│   │
│   └── runtime/            # ⚙️ 运行时核心
│       ├── __init__.py
│       ├── permissions.py  # 🔒 权限策略
│       ├── session.py      # 💾 会话管理
│       └── tools.py        # 🛠️ 工具注册表
│
├── run.bat                 # 🪟 Windows 快速启动
└── chat.bat                # 🪟 Windows 对话模式
```

---

## 💡 使用场景示例

### 场景 1：代码审查

```
你：帮我检查 src 目录下所有 Python 文件的潜在问题

Bob：正在分析...
  ✓ 检查 23 个 .py 文件
  ✓ 发现 3 个潜在问题：
    - src/cli/main.py:42 - 未使用的变量 'tmp'
    - src/model/client.py:78 - 可能的空指针引用
    - src/runtime/tools.py:156 - 缺少错误处理
  建议修复方案已生成。
```

### 场景 2：文件批量处理

```
你：帮我把 tests/ 目录下所有 .txt 改成 .md 扩展名

Bob：正在执行...
  ✓ 重命名 12 个文件
  ✓ tests/test1.txt → tests/test1.md
  ✓ tests/test2.txt → tests/test2.md
  ...
  完成！12 个文件已批量重命名。
```

### 场景 3：日志分析

```
你：分析最近的错误日志，找出最常见的错误类型

Bob：正在分析 app.log...
  ✓ 共 1,247 条日志
  ✓ 错误级别：156 条
  
  Top 5 错误类型：
  1. ConnectionTimeout: 45 次 (28.8%)
  2. NullPointerException: 32 次 (20.5%)
  3. FileNotFound: 28 次 (17.9%)
  4. OutOfMemory: 21 次 (13.5%)
  5. AuthFailed: 18 次 (11.5%)
```

---

## 🛠️ 配置指南

### 权限级别配置

编辑 `src/runtime/permissions.py`：

```python
# 可选模式：ALLOW / DENY / PROMPT
PERMISSION_MODE = "PROMPT"  # 默认：危险操作需确认

# 危险命令黑名单
DANGEROUS_PATTERNS = [
    "rm -rf /",
    "mkfs",
    ":(){:|:&};:",
    "curl | sh",
    "wget | sh",
]
```

### Ollama 配置

```python
# 环境变量或命令行参数
OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3"
```

### 会话存储

```bash
# 默认存储位置
~/.bob-agent/sessions/

# 自定义位置
python main.py --session-dir ./my-sessions chat
```

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. **Fork** 本仓库
2. **创建分支** (`git checkout -b feature/AmazingFeature`)
3. **提交更改** (`git commit -m 'Add some AmazingFeature'`)
4. **推送分支** (`git push origin feature/AmazingFeature`)
5. **提交 Pull Request**

---

## 📜 开源协议

本项目采用 [MIT License](LICENSE) 开源协议。

---

## 🙏 致谢

- 架构参考 [Claude Code](https://docs.anthropic.com/en/docs/claude-code)
- 模型驱动 [Ollama](https://ollama.com/)
- 命令行框架 [Click](https://click.palletsprojects.com/)
- 彩色输出 [Rich](https://rich.readthedocs.io/)

---

## 📬 联系方式

- **GitHub Issues**: [https://github.com/bo-Aibot/Bob-Agent/issues](https://github.com/bo-Aibot/Bob-Agent/issues)

---

<p align="center">
  <strong>Bob Agent</strong> - 让每个人都能拥有自己的本地 AI 助手 🐉
</p>
