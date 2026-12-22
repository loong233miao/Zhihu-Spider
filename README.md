<h1 align="center">Zhihu-Spider — Agent 友好型知乎内容采集与离线归档工具</h1>

<p align="center">
  <strong>贴上作者主页、关键词或问题链接，先预览筛选条件，再把高赞优质内容沉淀为可离线检索、可二次导出的个人文库。</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Version-v1.1.0-0F766E?style=flat-square" alt="Version" />
  <img src="https://img.shields.io/badge/Platform-Windows_%2B_Edge_%2B_PS7-0078D4?style=flat-square" alt="Platform" />
  <img src="https://img.shields.io/badge/Tests-17%2F17_Passing-16a34a?style=flat-square" alt="Tests" />
  <img src="https://img.shields.io/badge/Design-Local--First_%26_Agent--Friendly-134E4A?style=flat-square" alt="Agent Friendly" />
</p>

> **项目定位**：独立开发的个人开源效率工具 ｜ **当前版本**：`1.1.0` ｜ **仓库**：`github.com/loong233miao/Zhihu-Spider`

---

## 🎯 30 秒速览（给面试官）

- **痛点**：知乎优质长文与高赞回答分散在主页和问题流里，人工收藏难以跨任务去重、按字数/赞数二次筛选或脱离网络做全文检索。
- **工程设计亮点**：
  - **Agent 友好型 CLI 接口**：统一子命令（`doctor` / `init` / `demo` / `articles` / `author-answers` / `answers` / `questions` / `import` / `export` / `stats`），搭配 **`--dry-run` 安全预览**，方便本人或本地 AI Agent 先核对参数再执行。
  - **合规且克制的人机协同**：只读取 Edge 页面实际可见的文字，遇到登录或验证时**自动暂停交由人工处理，绝不绕过反爬/验证**。
  - **结构化持久化 + 5 种离线导出**：以 `records.jsonl` 为核心数据层做链接 ID / 正文去重与跨目录迁移，一键生成纯静态 `reader.html`、`combined.md`、`index.md`、`text/` 单篇文本与 `ZIP` 备份。
  - **零第三方重依赖 & 完整自检**：纯标准库 Python + PowerShell 7 / Windows Batch 菜单封装，`python -m unittest discover -s tests -v` **17/17 用例在 `0.146s` 内全部通过**。

---

## 🔄 工作流水线

<p align="center">
  <img src="docs/images/pipeline.svg" alt="Zhihu-Spider 流水线架构图" width="100%" />
</p>

---

## 🖼️ 演示效果

> 以下截图均来自本地实际运行 `Zhihu-Spider v1.1.0` 离线演示命令（`--dry-run` 与 `demo` 虚构数据，零联网采集）的真实输出。

### 1. CLI 自检、参数预览、演示导出与单元测试

<p align="center">
  <img src="docs/images/cli-demo.png" alt="Zhihu-Spider CLI 实际输出" width="92%" />
</p>

### 2. 自动生成的纯静态离线检索阅读器（`reader.html`）

<p align="center">
  <img src="docs/images/reader-demo.png" alt="Zhihu-Spider 离线阅读器界面" width="92%" />
</p>

---

## 🧰 技术栈与模块划分

| 模块 / 文件 | 技术栈 | 职责 |
| --- | --- | --- |
| `zhihutext/cli.py` | Python 3.10+ (`argparse`) | 子命令解析、`doctor` 环境诊断、`--dry-run` 预览与交互式任务分发 |
| `zhihutext/zhihu.py` | Python 3.10+ | 采集任务调度、筛选规则（`min_votes` / `min_chars`）、JSONL 导入与导出编排 |
| `zhihutext/core.py` | Python 3.10+ (`json` / `zipfile`) | 配置校验、本地存储、跨任务 ID/正文去重与离线包构建 |
| `zhihutext/edge.ps1` | PowerShell 7 · Windows Edge | 浏览器页面联动与可见文字提取，遇登录/验证暂停等待人工接管 |
| `zhihutext/reader.html` | 原生 HTML / CSS / JS | 纯静态离线阅读器，支持关键词全文搜索、按作者/类型筛选与赞同排序 |
| `start.cmd` | Windows Batch | 双击即用的交互菜单，不强制手改配置文件 |
| `tests/` | `unittest` | `test_cli.py`、`test_library.py`、`test_zhihu.py` 共 **17 项离线单元测试** |

### 输出产物一览

| 文件 / 目录 | 说明 |
| --- | --- |
| `reader.html` | 纯静态离线阅读页（全文搜索、作者/类型筛选、按赞同/字数排序） |
| `combined.md` | 合并后的单个 Markdown 文档，便于导入笔记库或投喂给 AI 总结 |
| `index.md` / `text/` | 文库索引目录与单篇独立 Markdown 文件 |
| `records.jsonl` | 结构化核心记录（支持跨设备迁移、二次导入与去重） |
| `*.zip` | 一键打包的完整离线归档备份 |

---

## 🚀 快速开始

### 环境要求

- Windows + Microsoft Edge + Python 3.10+
- 在线采集需安装 PowerShell 7（离线 `demo` / `import` / `export` / 单元测试无需 PowerShell 7）

### 常用命令

```powershell
# 1. 环境自检（检查 Python、PowerShell 7、Edge 与配置格式）
py -3 -m zhihutext doctor

# 2. 先跑离线虚构演示，体验完整阅读器与导出包（零联网）
py -3 -m zhihutext demo

# 3. 预览关键词高赞回答采集条件（不联网、不落库）
py -3 -m zhihutext answers --target "读书笔记" --min-votes 1000 --min-chars 800 --limit 5 --dry-run

# 4. 确认无误后去掉 --dry-run 执行；也可直接双击 start.cmd 进入交互菜单
py -3 -m zhihutext answers --target "读书笔记" --min-votes 1000 --min-chars 800 --limit 5
```

> **交给本地 AI Agent 调用时的推荐提示词**：  
> 「先运行 `doctor` 检查环境，再用 `--dry-run` 预览『读书笔记』≥1000 赞、≥800 字的前 5 条回答条件，等我确认后再运行并告诉我生成的 `reader.html` 路径。」

### 运行测试

```powershell
py -3 -m unittest discover -s tests -v
# Ran 17 tests in 0.146s — OK
```

---

## 📜 更新记录（保留完整迭代过程）

完整细节见 [`CHANGELOG.md`](CHANGELOG.md)，以下为主要版本里程碑：

| 日期 / 版本 | 核心更新 | 验证情况 |
| --- | --- | --- |
| **2026-12-14 · v1.0.0** | 首次发布知乎文字工具，支持作者文章/回答、关键词回答、指定问题、去重、离线检索与多格式导出 | 离线单测、Edge 解析自检与历史样本解析 |
| **2026-12-14 · v1.1.0** | 菜单支持直接粘贴多位作者、关键词或问题，Agent 可先 `--dry-run` 预览再运行，无需手改 `config.json` | 17 项单测、Edge 离线自检与菜单取消流程通过 |
| **2026-12-14 · 体验与安全** | 增加根目录本地文库 `.gitignore` 保护，统一换行格式；按「自己用 / 让 AI 帮忙」重组引导 | 10 个本地数据路径均已忽略 |
| **2026-12-14 · 更名与精简** | 统一更名为 **Zhihu-Spider**，优化高赞筛选与 Agent 对话式示例，移除冗余独立打包脚本 | 17 项单测通过，合并 PR #1 保留各次提交 |
| **2026-12-22 · 展示升级** | 重构面试官可读版 `README.md`，补充流水线架构 SVG、真实 CLI 输出卡片与 `reader.html` 离线截图 | 本机复跑 `17/17` 单元测试与 `demo` 导出验证 |

---

## ⚠️ 使用边界与合规声明

- 工具仅处理 Edge 页面中用户有权访问且实际可见的文字，**不下载图片、不保证覆盖全部内容，也不绕过登录或人机验证**。
- 在线采集前请确认遵守知乎平台规则与内容版权要求，仅保存自己有权归档的内容。
- 本次升级前后的自动化测试均在离线环境执行，新版知乎线上页面结构变动时需按需回归调整解析器。

> 模块与测试目录导览见 [`zhihutext/README.md`](zhihutext/README.md)、[`tests/README.md`](tests/README.md) 与 [`docs/README.md`](docs/README.md)。
