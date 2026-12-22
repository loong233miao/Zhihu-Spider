# 核心源码包（`zhihutext/`）

- `cli.py`：子命令解析、`doctor` 自检、`--dry-run` 预览与交互菜单
- `zhihu.py`：采集调度、筛选规则、JSONL 导入与多格式导出编排
- `core.py`：配置校验、本地存储、链接 ID/正文去重与 ZIP 备份
- `edge.ps1`：PowerShell 7 联动 Edge 读取可见文字（遇验证暂停人工接管）
- `reader.html`：纯静态离线检索与阅读页模板
