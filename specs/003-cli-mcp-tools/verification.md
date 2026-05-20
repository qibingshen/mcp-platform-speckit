# 验证记录：双平台 MCP、Swagger 与 CLI

## 本轮验证

执行目录：`mcp-platform`

```powershell
..\.venv\Scripts\python.exe -m pytest tests
..\.venv\Scripts\python.exe -m ruff check src tests
```

结果：

- `pytest tests`：133 passed。
- `ruff check src tests`：All checks passed。

## 覆盖范围

- MCP：工具发现、工具调用、SSE、文档/报告/机器人集成测试。
- Swagger：配置、OpenAPI builder、契约对齐、Swagger UI 与 Try it out 代理。
- CLI：parser、参数校验、输出格式、命令契约、MCP 对齐、HTTP 调用、配置写入、docs 管理、全命令解析 smoke、性能基线。

## 注意事项

真实钉钉和飞书沙箱调用需要在目标企业补充有效凭证后执行；当前自动化测试使用 Mock、HTTP Mock 和本地配置样例验证闭环。
