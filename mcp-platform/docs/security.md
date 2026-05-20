# 安全配置说明

## Swagger

生产环境建议保持：

```yaml
global_settings:
  swagger_docs_enabled: false
  swagger_docs_environment_policy: production
```

Swagger Try it out 会代理到 `/mcp/tools/call`，仍然经过核心服务鉴权、权限、审计和 trace 逻辑。若必须在受控环境开启，应限制访问网络、禁用公开入口，并对写操作进行额外变更审批。

## CLI

CLI 会透传 `--api-key`、`--bearer-token` 和 `--trace-id`，并在 `config show` 与结果摘要中对 `secret`、`token`、`password`、`api_key` 等字段脱敏。不要将真实密钥写入命令历史；交互录入密钥时使用隐藏输入。

## 写操作风险

以下命令会产生真实平台副作用：

- `document create/edit/table/permission/move/export`
- `report generate`
- `robot send/broadcast`
- `service cleanup`
- `docs enable/disable/port/path`
- `config set`

执行前应确认目标平台、企业标识、文档 ID、群组 ID 和配置文件路径。CI 中建议使用 `--output json` 读取 `exit_code`，并保存 `trace_id` 供审计追踪。
