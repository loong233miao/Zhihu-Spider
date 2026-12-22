# Zhihu-Spider

> 把知乎上可读取的文章和回答整理成可搜索、可离线查看的个人文库。

[Python 3.10+](https://www.python.org/) · 版本 1.1.0

## 项目简介

输入作者主页、关键词或问题链接，先预览采集条件，再筛选内容并保存到本机。结果支持去重、全文搜索、按作者筛选和重新导出，也可以用离线演示查看完整流程。

## 重点实现

- 用命令行统一处理作者文章、作者回答、关键词回答、指定问题、演示和导出任务。
- 通过 dry-run 预览目标、赞数、字数和数量上限，再由用户确认联网任务。
- 保存标题、作者、来源链接、赞数和正文，以 JSONL 记录支持去重及数据迁移。
- 生成离线阅读页、合并 Markdown、目录、单篇文本和 ZIP 备份。

## 快速开始

Windows 需要 Edge、Python 3.10+ 和 PowerShell 7。可双击 start.cmd，或运行：

    py -3 -m zhihutext doctor
    py -3 -m zhihutext answers --target "读书笔记" --min-votes 1000 --min-chars 800 --limit 5 --dry-run

检查预览后，去掉 --dry-run 再运行。遇到登录或验证时，由用户自行处理。

## 输出与代码导航

| 文件 | 内容 |
| --- | --- |
| reader.html | 离线阅读、全文搜索和筛选排序 |
| combined.md | 合并后的 Markdown |
| index.md、text/ | 文库目录和单篇文本 |
| records.jsonl | 可导入导出的结构化记录 |

zhihutext/cli.py 负责参数解析和任务分发，zhihutext/zhihu.py 负责采集、导入及导出，zhihutext/core.py 管理本地存储和阅读页生成。

## 使用边界

工具只处理 Edge 页面上实际可读到的文字，不下载图片，也不保证覆盖知乎全部内容。请遵守知乎使用规则，只保存自己有权保存的内容。
