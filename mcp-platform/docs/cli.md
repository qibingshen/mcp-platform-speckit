# CLI 命令行工具

`mcp-platform` 是双平台 MCP 服务的辅助命令行入口。它不实现第二套业务逻辑；文档、报告、机器人等业务命令统一调用核心服务的 `/mcp/tools/call`，服务状态、就绪状态和内部清理调用既有 HTTP 端点，Swagger 管理命令只修改同一份 YAML 配置。

## 安装与调用

本地开发调用：

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m src.cli.main --help
```

可编辑安装后调用：

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m pip install -e .
mcp-platform --help
```

常用全局参数：

| 参数 | 说明 |
|---|---|
| `--base-url` | 核心 MCP 服务地址，默认 `http://127.0.0.1:3000` |
| `--docs-base-url` | Swagger 文档服务地址，默认 `http://127.0.0.1:8080` |
| `--config` | YAML 配置文件路径，默认 `config/config.yaml` |
| `--output` | 输出模式：`human`、`json`、`quiet` |
| `--api-key` | 透传到内部接口的 `X-API-Key` |
| `--bearer-token` | 透传到服务端的 `Authorization: Bearer ...` |
| `--trace-id` | 指定调用链追踪标识 |

## 命令分组

| 分组 | 说明 |
|---|---|
| `service` | `status`、`health`、`ready`、`start`、`stop`、`restart`、`cleanup` |
| `config` | `init`、`set`、`show`、`validate`、`credential-status` |
| `document` | `create`、`edit`、`table`、`permission`、`move`、`export`、`export-status` |
| `report` | `generate`、`status` |
| `robot` | `send`、`broadcast`、`history` |
| `docs` | `status`、`enable`、`disable`、`port`、`path`、`openapi` |
| `diagnostics` | `logs`、`connectivity`、`permission`、`recent-failures` |

## 示例

```powershell
mcp-platform service status --output json
mcp-platform docs enable --config config/config.yaml
mcp-platform docs port --config config/config.yaml --port 8080
mcp-platform document create --platform dingtalk --corp-id corpDemo --title 示例文档
mcp-platform report generate --platform dingtalk --corp-id corpDemo --template-id daily --report-title 研发日报
mcp-platform robot send --platform dingtalk --corp-id corpDemo --group-id group-001 --content 部署完成
mcp-platform diagnostics connectivity --output json
```

飞书业务命令如果配置文件中只有一个 `feishu_app_id`，可以省略 `--corp-id`，CLI 会自动使用该 `feishu_app_id` 作为统一业务参数中的 `corp_id`：

```powershell
mcp-platform document create --platform feishu --title 飞书示例文档 --config config/config.yaml
```

如果配置了多个飞书应用，请显式传入 `--corp-id`，避免写入错误租户。

## 输出约定

`json` 模式输出统一对象：`ok`、`command`、`operation_type`、`trace_id`、`data` 或 `error`、`warnings`、`next_steps`、`exit_code`。`quiet` 模式在成功时不输出正文，失败时仍输出结构化错误，便于 CI 判断。

## 配置写入语义

`config init`、`config set`、`docs enable`、`docs disable`、`docs port`、`docs path` 写入同一份 YAML 配置。写入后 CLI 会返回 `effect` 或 `next` 字段说明是否需要重启服务或重新检查状态。当前 Swagger 附属服务的端口、路径和开关配置属于启动期配置，修改后建议重启服务后执行 `mcp-platform docs status` 验证。
