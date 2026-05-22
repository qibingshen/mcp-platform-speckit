# AI 客户端快速接入指南

本文说明如何把新的同类 AI 开发工具接入现有 MCP 网关，不需要改动文档、报告、机器人、自动化测试等业务服务。

## 接入原则

- 新工具优先复用同类 `adapter_rule_id` 和 `default_policy_id`。
- 仅当协议载荷结构不同，才新增 `adapter_rules`。
- 仅当权限边界不同，才新增 `access_policies`。
- 所有业务调用仍通过 `/mcp/tools/call` 进入既有 `_dispatch` 分发链路。

## 最小配置

在 `config/ai-clients.example.yaml` 或运行时配置文件中新增 `client_profiles` 条目：

```yaml
client_profiles:
  - client_id: new_ide_tool
    display_name: 新 IDE 工具
    client_type: ide_assistant
    tool_family: generic_mcp
    vendor: new-vendor
    enabled: true
    connection_modes: [http, sse]
    protocol_versions: ["1.0.0"]
    default_policy_id: ide_standard
    adapter_rule_id: mcp_standard_json
```

若工具属于本地 CLI、桌面客户端、网页 Agent 或自动化 Agent，可分别复用 `token_header_json`、`signed_header_json`、`web_agent_json`、`automation_agent_json`。

## 验证步骤

1. 设置运行时配置路径：`AI_GATEWAY_CONFIG_PATH=config/ai-clients.example.yaml`。
2. 调用 `POST /mcp/initialize`，确认返回 `session.clientId` 与新增 `client_id` 一致。
3. 调用 `POST /mcp/tools/list`，确认可见能力符合策略。
4. 调用 `POST /mcp/tools/call`，确认返回包含 `traceId` 和 `client`。
5. 调用 `/internal/ai-clients/invocations` 查询调用记录。

## 配置校验

代码侧可使用 `validate_same_category_onboarding(config, client_id="new_ide_tool")` 校验 profile、adapter rule、access policy、协议版本和连接模式是否齐备。返回空列表表示配置满足快速接入要求。
