# 离线单元测试（`tests/`）

共 `17` 项纯离线 `unittest` 用例（实测耗时 `0.146s`），运行 `py -3 -m unittest discover -s tests -v`：

- `test_cli.py`：参数解析、菜单交互取消、`--dry-run` 预览边界测试
- `test_library.py`：配置校验、搜索、跨任务去重、赞数单位换算与导出测试
- `test_zhihu.py`：导入校验、筛选规则与异常 ID 防护测试
