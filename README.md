<div align="center">

# 🔍 FindFlow

### 轻量级终端智能模糊查找引擎

**Lightweight Terminal Intelligent Fuzzy Finder Engine**

[简体中文](#-简体中文) · [繁體中文](#-繁體中文) · [English](#english)

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Zero Deps](https://img.shields.io/badge/Dependencies-Zero-brightgreen.svg)](pyproject.toml)
[![Tests](https://img.shields.io/badge/Tests-50%20Passed-success.svg)](tests/)

<p>
  <b>零依赖</b> · <b>12+ 内置频道</b> · <b>4种匹配模式</b> · <b>CJK完美支持</b> · <b>可编程频道系统</b>
</p>

</div>

---

## 🎉 简体中文

### 项目介绍

**FindFlow** 是一款轻量级终端智能模糊查找引擎，灵感来源于终端模糊查找工具的核心理念，但采用 **Python 原生实现**，**零外部依赖**，一行命令即可安装使用。

它解决的核心痛点是：开发者在终端中频繁需要搜索文件、进程、环境变量、Git 仓库、Docker 容器等各种数据源，但缺乏一个**统一的、可扩展的、智能的**查找工具。FindFlow 通过**频道系统（Channel）**将不同数据源统一抽象，配合**智能模糊匹配算法**，让一切查找变得简单高效。

### ✨ 核心特性

- 🚀 **零依赖安装** — 纯 Python 标准库实现，`pip install` 即可使用，无需任何外部依赖
- 📺 **12+ 内置频道** — 文件、目录、Git 仓库、Docker 容器、进程、环境变量、命令历史、端口、网络连接、系统服务、已安装包、Shell 别名
- 🧠 **4 种匹配模式** — 模糊匹配（Fuzzy）、正则匹配（Regex）、精确匹配（Exact）、智能匹配（Smart）
- 🇨🇳 **CJK 完美支持** — 中日韩字符 Unicode NFKC 标准化，搜索中文文件名毫无压力
- 🔌 **可编程频道系统** — 通过 YAML 配置文件自定义数据源，支持命令、文件、Glob 等多种输入方式
- 📊 **智能评分排序** — 基于动态规划的模糊匹配算法，连续匹配、词边界、起始位置等多维度加权评分
- 🎨 **彩色高亮输出** — 匹配字符实时高亮，分数可视化进度条，终端体验极佳
- 📤 **多种输出格式** — 支持文本、JSON、纯路径、计数等输出格式，方便管道组合
- ⚡ **高性能** — 贪心匹配算法处理超长文本，DP 算法处理常规文本，兼顾速度与精度

### 🚀 快速开始

#### 环境要求

- Python 3.8 或更高版本
- 无其他外部依赖

#### 安装

```bash
# 从 PyPI 安装（推荐）
pip install findflow

# 或从源码安装
git clone https://github.com/gitstq/FindFlow.git
cd FindFlow
pip install .
```

#### 基本使用

```bash
# 搜索当前目录下的文件
findflow files "config"

# 递归搜索所有 Python 文件
findflow files "model" -r -t py

# 搜索 Git 仓库
findflow git "" -r

# 搜索 Docker 容器
findflow docker "nginx"

# 搜索运行中的进程
findflow proc "python"

# 搜索环境变量
findflow env "PATH"

# 搜索命令历史
findflow history "git push"

# 搜索监听端口
findflow ports ""

# 使用正则模式搜索
findflow files ".*\.json$" -m regex

# JSON 格式输出
findflow env "HOME" -o json

# 从 stdin 读取数据搜索
cat /etc/hosts | findflow --stdin "localhost"
```

### 📖 详细使用指南

#### 匹配模式说明

| 模式 | 说明 | 示例 |
|------|------|------|
| `fuzzy` | 模糊匹配（默认），字符按顺序匹配 | `findflow files "cfg"` → 匹配 `config.json` |
| `regex` | 正则表达式匹配，支持完整正则语法 | `findflow files ".*\.py$"` → 匹配所有 `.py` 文件 |
| `exact` | 精确子串匹配 | `findflow files "config"` → 精确匹配含 `config` 的文件 |
| `smart` | 智能模式，自动选择最佳匹配策略 | `findflow files "cfg json"` → 多词组合匹配 |

#### 常用参数

```bash
# 限制结果数量
findflow proc "python" -n 50

# 指定排序方式（score/name/date/size）
findflow files "" -s name

# 递归搜索并限制深度
findflow files "test" -r -d 5

# 按文件类型过滤
findflow files "" -t py    # Python 文件
findflow files "" -t js    # JavaScript 文件
findflow files "" -t json  # JSON 文件

# 大小写敏感搜索
findflow files "Config" --case-sensitive

# 禁用颜色输出（适合管道）
findflow files "config" --no-color

# 纯路径输出（方便管道组合）
findflow files "config" -o paths | xargs vim
```

#### 自定义频道

创建 YAML 配置文件定义自定义数据源：

```yaml
# my_channel.yaml
name: my_search
description: 我的自定义搜索频道
source:
  type: command
  value: "ls -la /tmp"
transform:
  - type: strip
  - type: unique
```

使用自定义频道：

```bash
findflow custom -c my_channel.yaml "query"
```

支持的 `source.type`：
- `command` — 执行 Shell 命令获取数据
- `file` — 从文件读取数据
- `glob` — 使用 Glob 模式匹配文件
- `stdin` — 从标准输入读取数据

### 💡 设计思路与迭代规划

#### 设计理念

FindFlow 的核心理念是**「万物皆可搜索」**。通过频道（Channel）抽象层，任何数据源都可以被统一搜索。这种设计让 FindFlow 不仅是一个文件查找工具，更是一个**终端搜索框架**。

#### 技术选型

- **Python 标准库**：零依赖策略确保最大兼容性，任何有 Python 的环境都能运行
- **动态规划模糊匹配**：在匹配精度和性能之间取得最佳平衡
- **YAML 配置驱动**：自定义频道无需编写代码，配置即服务

#### 后续迭代计划

- [ ] 🔄 交互式选择模式（TUI 界面）
- [ ] 📋 剪贴板集成
- [ ] 🔗 Shell 自动补全（Bash/Zsh/Fish）
- [ ] 📊 搜索结果预览面板
- [ ] 🌐 更多内置频道（K8s、Terraform 等）
- [ ] ⚡ 多线程并行搜索

### 📦 安装与部署

```bash
# pip 安装
pip install findflow

# 从源码安装
git clone https://github.com/gitstq/FindFlow.git
cd FindFlow
pip install .

# 验证安装
findflow --version

# 运行测试
cd FindFlow
python -m pytest tests/ -v
```

### 🤝 贡献指南

欢迎贡献代码、报告 Bug 或提出功能建议！请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详情。

### 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

## 🎉 繁體中文

### 專案介紹

**FindFlow** 是一款輕量級終端智慧模糊搜尋引擎，靈感來源於終端模糊搜尋工具的核心理念，但採用 **Python 原生實現**，**零外部依賴**，一行命令即可安裝使用。

它解決的核心痛點是：開發者在終端中頻繁需要搜尋檔案、程序、環境變數、Git 倉庫、Docker 容器等各種資料來源，但缺乏一個**統一的、可擴展的、智慧的**搜尋工具。FindFlow 透過**頻道系統（Channel）**將不同資料來源統一抽象，配合**智慧模糊匹配演算法**，讓一切搜尋變得簡單高效。

### ✨ 核心特性

- 🚀 **零依賴安裝** — 純 Python 標準函式庫實現，`pip install` 即可使用，無需任何外部依賴
- 📺 **12+ 內建頻道** — 檔案、目錄、Git 倉庫、Docker 容器、程序、環境變數、命令歷史、連接埠、網路連線、系統服務、已安裝套件、Shell 別名
- 🧠 **4 種匹配模式** — 模糊匹配（Fuzzy）、正則匹配（Regex）、精確匹配（Exact）、智慧匹配（Smart）
- 🇨🇳 **CJK 完美支援** — 中日韓字元 Unicode NFKC 標準化，搜尋中文檔名毫無壓力
- 🔌 **可程式化頻道系統** — 透過 YAML 設定檔自訂資料來源，支援命令、檔案、Glob 等多種輸入方式
- 📊 **智慧評分排序** — 基於動態規劃的模糊匹配演算法，連續匹配、詞邊界、起始位置等多維度加權評分
- 🎨 **彩色高亮輸出** — 匹配字元即時高亮，分數視覺化進度條，終端體驗極佳
- 📤 **多種輸出格式** — 支援文字、JSON、純路徑、計數等輸出格式，方便管道組合
- ⚡ **高效能** — 貪心匹配演算法處理超長文字，DP 演算法處理常規文字，兼顧速度與精度

### 🚀 快速開始

#### 環境要求

- Python 3.8 或更高版本
- 無其他外部依賴

#### 安裝

```bash
# 從 PyPI 安裝（推薦）
pip install findflow

# 或從原始碼安裝
git clone https://github.com/gitstq/FindFlow.git
cd FindFlow
pip install .
```

#### 基本使用

```bash
# 搜尋當前目錄下的檔案
findflow files "config"

# 遞迴搜尋所有 Python 檔案
findflow files "model" -r -t py

# 搜尋 Git 倉庫
findflow git "" -r

# 搜尋 Docker 容器
findflow docker "nginx"

# 搜尋環境變數
findflow env "PATH"

# 使用正則模式搜尋
findflow files ".*\.json$" -m regex

# JSON 格式輸出
findflow env "HOME" -o json
```

### 📖 詳細使用指南

#### 匹配模式說明

| 模式 | 說明 | 範例 |
|------|------|------|
| `fuzzy` | 模糊匹配（預設），字元按順序匹配 | `findflow files "cfg"` → 匹配 `config.json` |
| `regex` | 正則表達式匹配，支援完整正則語法 | `findflow files ".*\.py$"` → 匹配所有 `.py` 檔案 |
| `exact` | 精確子字串匹配 | `findflow files "config"` → 精確匹配含 `config` 的檔案 |
| `smart` | 智慧模式，自動選擇最佳匹配策略 | `findflow files "cfg json"` → 多詞組合匹配 |

#### 自訂頻道

建立 YAML 設定檔定義自訂資料來源：

```yaml
# my_channel.yaml
name: my_search
description: 我的自訂搜尋頻道
source:
  type: command
  value: "ls -la /tmp"
transform:
  - type: strip
  - type: unique
```

使用自訂頻道：

```bash
findflow custom -c my_channel.yaml "query"
```

### 💡 設計思路與迭代規劃

#### 設計理念

FindFlow 的核心理念是**「萬物皆可搜尋」**。透過頻道（Channel）抽象層，任何資料來源都可以被統一搜尋。這種設計讓 FindFlow 不僅是一個檔案搜尋工具，更是一個**終端搜尋框架**。

#### 後續迭代計畫

- [ ] 🔄 互動式選擇模式（TUI 介面）
- [ ] 📋 剪貼簿整合
- [ ] 🔗 Shell 自動補全（Bash/Zsh/Fish）
- [ ] 📊 搜尋結果預覽面板
- [ ] 🌐 更多內建頻道（K8s、Terraform 等）

### 📦 安裝與部署

```bash
# pip 安裝
pip install findflow

# 從原始碼安裝
git clone https://github.com/gitstq/FindFlow.git
cd FindFlow
pip install .

# 驗證安裝
findflow --version

# 執行測試
cd FindFlow
python -m pytest tests/ -v
```

### 🤝 貢獻指南

歡迎貢獻程式碼、回報 Bug 或提出功能建議！請閱讀 [CONTRIBUTING.md](CONTRIBUTING.md) 了解詳情。

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

## English

### 🎉 Introduction

**FindFlow** is a lightweight terminal intelligent fuzzy finder engine. Inspired by the core concept of terminal fuzzy finders, it is built with **pure Python** and **zero external dependencies** — install and run with a single command.

It solves a fundamental pain point: developers constantly need to search across files, processes, environment variables, Git repos, Docker containers, and more in the terminal, but lack a **unified, extensible, and intelligent** search tool. FindFlow abstracts all data sources through its **Channel System**, paired with an **intelligent fuzzy matching algorithm**, making every search simple and efficient.

### ✨ Core Features

- 🚀 **Zero Dependencies** — Pure Python standard library, `pip install` and go
- 📺 **12+ Built-in Channels** — Files, directories, Git repos, Docker containers, processes, environment variables, command history, ports, network connections, system services, installed packages, shell aliases
- 🧠 **4 Match Modes** — Fuzzy, Regex, Exact, and Smart auto-select
- 🇨🇳 **CJK Perfect Support** — Unicode NFKC normalization for Chinese, Japanese, and Korean characters
- 🔌 **Programmable Channel System** — Define custom data sources via YAML configs (command, file, glob, stdin)
- 📊 **Intelligent Scoring** — DP-based fuzzy matching with multi-dimensional scoring (consecutive matches, word boundaries, position bonuses)
- 🎨 **Color Highlighted Output** — Real-time match highlighting with visual score bars
- 📤 **Multiple Output Formats** — Text, JSON, paths-only, count — perfect for pipe composition
- ⚡ **High Performance** — Greedy algorithm for ultra-long texts, DP for normal texts

### 🚀 Quick Start

#### Requirements

- Python 3.8+
- No other dependencies

#### Installation

```bash
# Install from PyPI (recommended)
pip install findflow

# Or install from source
git clone https://github.com/gitstq/FindFlow.git
cd FindFlow
pip install .
```

#### Basic Usage

```bash
# Search files in current directory
findflow files "config"

# Recursively search Python files
findflow files "model" -r -t py

# Search Git repositories
findflow git "" -r

# Search Docker containers
findflow docker "nginx"

# Search running processes
findflow proc "python"

# Search environment variables
findflow env "PATH"

# Search command history
findflow history "git push"

# Search listening ports
findflow ports ""

# Use regex mode
findflow files ".*\.json$" -m regex

# JSON output
findflow env "HOME" -o json

# Search from stdin
cat /etc/hosts | findflow --stdin "localhost"
```

### 📖 Detailed Usage Guide

#### Match Modes

| Mode | Description | Example |
|------|-------------|---------|
| `fuzzy` | Fuzzy match (default), characters matched in order | `findflow files "cfg"` → matches `config.json` |
| `regex` | Full regex syntax support | `findflow files ".*\.py$"` → matches all `.py` files |
| `exact` | Exact substring match | `findflow files "config"` → exact match |
| `smart` | Auto-selects best strategy | `findflow files "cfg json"` → multi-word combo |

#### Common Options

```bash
# Limit results
findflow proc "python" -n 50

# Sort by name/date/size/score
findflow files "" -s name

# Recursive with depth limit
findflow files "test" -r -d 5

# Filter by file type
findflow files "" -t py    # Python files
findflow files "" -t js    # JavaScript files
findflow files "" -t json  # JSON files

# Case sensitive search
findflow files "Config" --case-sensitive

# Disable colors (for piping)
findflow files "config" --no-color

# Paths-only output (for pipe composition)
findflow files "config" -o paths | xargs vim
```

#### Custom Channels

Create a YAML config file to define custom data sources:

```yaml
# my_channel.yaml
name: my_search
description: My custom search channel
source:
  type: command
  value: "ls -la /tmp"
transform:
  - type: strip
  - type: unique
```

Use custom channel:

```bash
findflow custom -c my_channel.yaml "query"
```

Supported `source.type` values:
- `command` — Execute a shell command to get data
- `file` — Read data from a file
- `glob` — Use glob patterns to match files
- `stdin` — Read data from standard input

### 💡 Design Philosophy & Roadmap

#### Design Philosophy

FindFlow's core philosophy is **"Everything is Searchable"**. Through the Channel abstraction layer, any data source can be uniformly searched. This makes FindFlow not just a file finder, but a **terminal search framework**.

#### Technical Choices

- **Python Standard Library** — Zero-dependency strategy ensures maximum compatibility
- **DP-based Fuzzy Matching** — Optimal balance between matching precision and performance
- **YAML-driven Configuration** — Custom channels without writing code

#### Roadmap

- [ ] 🔄 Interactive selection mode (TUI interface)
- [ ] 📋 Clipboard integration
- [ ] 🔗 Shell auto-completion (Bash/Zsh/Fish)
- [ ] 📊 Search result preview panel
- [ ] 🌐 More built-in channels (K8s, Terraform, etc.)
- [ ] ⚡ Multi-threaded parallel search

### 📦 Installation & Deployment

```bash
# pip install
pip install findflow

# Install from source
git clone https://github.com/gitstq/FindFlow.git
cd FindFlow
pip install .

# Verify installation
findflow --version

# Run tests
cd FindFlow
python -m pytest tests/ -v
```

### 🤝 Contributing

Contributions, bug reports, and feature suggestions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details.

### 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<div align="center">

**Made with ❤️ by [gitstq](https://github.com/gitstq)**

**⭐ If you find FindFlow useful, please give it a star! ⭐**

</div>
