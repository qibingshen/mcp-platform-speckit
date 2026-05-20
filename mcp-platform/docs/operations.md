# 运维说明

## 本地服务

开发环境推荐在 `mcp-platform` 目录安装依赖后启动：

```powershell
..\.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 3000
```

CLI 可用于基础检查：

```powershell
mcp-platform service health
mcp-platform service ready
mcp-platform service status --output json
```

## Mock 与沙箱回退

没有真实钉钉或飞书凭证时，可使用现有 Mock adapter 与测试夹具完成文档、报告、机器人基础验收。真实联调前应确认：

- 钉钉企业 `corp_id`、`app_key`、`app_secret` 已配置。
- 飞书应用 `feishu_app_id`、`feishu_app_secret`、`feishu_verification_token` 已配置。
- Webhook 地址可被对应平台访问。
- 写操作目标目录具备创建、移动、导出和权限调整能力。

## 诊断路径

1. 先执行 `mcp-platform diagnostics connectivity --output json` 检查核心服务与 Swagger 文档服务。
2. 再执行 `mcp-platform config credential-status --platform dingtalk` 或 `--platform feishu` 检查本地配置是否存在。
3. 对业务失败，优先保留 CLI 输出中的 `trace_id`，再查询服务日志和审计日志。
4. 对权限失败，复查平台应用授权范围、企业 ID、用户或群组标识。
