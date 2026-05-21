# Quickstart: CLI 命令行工具

## 1. 本地开发安装

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

本地调试可直接运行模块入口：

```powershell
..\.venv\Scripts\python.exe -m src.cli.main --help
```

打包入口生效后，也可使用快捷命令：

```powershell
mcp-platform --help
```

## 2. 服务运维命令

查看核心服务状态：

```powershell
mcp-platform service status --base-url http://127.0.0.1:3000
mcp-platform service health --base-url http://127.0.0.1:3000
mcp-platform service ready --base-url http://127.0.0.1:3000
```

本地启动主服务：

```powershell
mcp-platform service start --host 127.0.0.1 --port 3000 --config config\config.yaml
```

停止或重启服务时，CLI 必须明确展示目标进程、端口和结果：

```powershell
mcp-platform service stop --base-url http://127.0.0.1:3000
mcp-platform service restart --base-url http://127.0.0.1:3000
```

## 3. 平台配置命令

交互式初始化配置：

```powershell
mcp-platform config init --config config\config.yaml
```

直接参数配置钉钉：

```powershell
mcp-platform config set --platform dingtalk `
  --corp-id demo-corp `
  --app-key ${env:DINGTALK_APP_KEY} `
  --app-secret ${env:DINGTALK_APP_SECRET} `
  --agent-id demo-agent `
  --config config\config.yaml
```

直接参数配置飞书：

```powershell
mcp-platform config set --platform feishu `
  --app-id ${env:FEISHU_APP_ID} `
  --app-secret ${env:FEISHU_APP_SECRET} `
  --verification-token ${env:FEISHU_VERIFICATION_TOKEN} `
  --config config\config.yaml
```

校验配置与凭证状态：

```powershell
mcp-platform config validate --config config\config.yaml
mcp-platform config credential-status --platform dingtalk --corp-id demo-corp
```

## 4. 文档操作命令

创建文档：

```powershell
mcp-platform document create `
  --platform dingtalk `
  --corp-id demo-corp `
  --title "CLI 示例文档" `
  --dir-path "/mcp-archive" `
  --initial-content "由 CLI 创建" `
  --output json
```

写入内容：

```powershell
mcp-platform document edit `
  --platform dingtalk `
  --corp-id demo-corp `
  --doc-id doc-123 `
  --edits '[{"op":"append","text":"由 CLI 写入"}]'
```

导出文档：

```powershell
mcp-platform document export --platform dingtalk --corp-id demo-corp --doc-id doc-123 --format pdf
```

飞书单应用配置时可省略 `--corp-id`，CLI 会读取配置中的 `feishu_app_id`：

```powershell
mcp-platform document create --platform feishu --title "飞书 CLI 示例文档" --config config\config.yaml
```

如果同一配置文件中存在多个飞书应用，请显式传入 `--corp-id`。

## 5. 报告生成命令

```powershell
mcp-platform report generate `
  --platform dingtalk `
  --corp-id demo-corp `
  --template-id daily `
  --report-title "研发日报" `
  --data-source-type manual

mcp-platform report status --platform dingtalk --task-id report-task-123
```

## 6. 机器人消息命令

```powershell
mcp-platform robot send `
  --platform dingtalk `
  --corp-id demo-corp `
  --group-id group-001 `
  --content "部署完成"

mcp-platform robot history --platform dingtalk --corp-id demo-corp --group-id group-001 --limit 20
```

## 7. Swagger 文档服务管理命令

开启文档服务：

```powershell
mcp-platform docs enable --config config\config.yaml
mcp-platform docs port --config config\config.yaml --port 8080
mcp-platform docs path --config config\config.yaml --path /swagger
```

关闭文档服务：

```powershell
mcp-platform docs disable --config config\config.yaml
```

查看状态与 OpenAPI：

```powershell
mcp-platform docs status --docs-base-url http://127.0.0.1:8080
mcp-platform docs openapi --docs-base-url http://127.0.0.1:8080 --output json
```

生产策略为 `production` 时，CLI 不得强行打开 Swagger Try it out。

## 8. 输出与日志控制

人类可读输出：

```powershell
mcp-platform service status
```

结构化输出：

```powershell
mcp-platform service status --output json
```

静默模式：

```powershell
mcp-platform report status --platform dingtalk --task-id report-task-123 --quiet
```

调试日志：

```powershell
mcp-platform service status --log-level DEBUG
```

## 9. 独立分发调用

独立分发 CLI 脱离源码工程运行时，必须显式提供服务地址或配置路径：

```powershell
mcp-platform service status --base-url http://mcp.example.internal:3000
mcp-platform config validate --config D:\configs\mcp\config.yaml
```

## 10. 验证命令

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m pytest tests\unit\test_cli_parser.py tests\unit\test_cli_validators.py
..\.venv\Scripts\python.exe -m pytest tests\contract\test_cli_command_contract.py tests\contract\test_cli_mcp_alignment.py
..\.venv\Scripts\python.exe -m pytest tests\integration\test_cli_business_http.py tests\integration\test_cli_config_docs.py
..\.venv\Scripts\python.exe -m ruff check src tests
```

## 11. 常用命令速查

| 目标 | 命令 |
|---|---|
| 查看帮助 | `mcp-platform --help` |
| 查看服务状态 | `mcp-platform service status` |
| 校验配置 | `mcp-platform config validate --config config\config.yaml` |
| 查看凭证状态 | `mcp-platform config credential-status --platform dingtalk --corp-id demo-corp` |
| 创建文档 | `mcp-platform document create ...` |
| 生成报告 | `mcp-platform report generate ...` |
| 推送机器人消息 | `mcp-platform robot send ...` |
| 开启 Swagger | `mcp-platform docs enable` |
| 关闭 Swagger | `mcp-platform docs disable` |
