# AI 开发工具协议与交互特征归类

**Feature**: 005-ai-tool-mcp-adapter  
**Purpose**: 为通用 MCP 适配网关提供主流 AI 开发工具分类、协议类型和接入策略参考。

## 工具类别

| 客户端类型 | 典型工具 | 协议类型 | 交互特征 | 鉴权方式 | 数据格式 |
|---|---|---|---|---|---|
| IDE 编码助手 | GitHub Copilot、JetBrains AI、通义灵码、豆包编程 | 标准 MCP 或 IDE 扩展桥接 | 长驻 IDE 会话、频繁工具发现、短请求调用 | Bearer Token、IDE 插件配置 | JSON / JSON-RPC 风格 |
| 本地 CLI Agent | OpenAI Codex、Claude Code、OpenCode、DevChat | 标准 MCP、本地 HTTP 或 stdio bridge | 本地进程发起、任务式调用、需要明确 trace | Header Token、本地配置文件 | JSON / line-delimited JSON |
| 桌面 AI 客户端 | Cursor AI、AI Studio 桌面形态 | MCP over HTTP/SSE | 多会话并发、需要事件流回传 | Header Token、客户端声明 | JSON + SSE |
| 网页端 AI Agent | AI Studio Web、企业网页助手 | HTTP/SSE 网关 | 来源复杂、需要更强来源识别和限流 | Bearer Token、签名 Header | JSON |
| 自动化工程 Agent | CI Bot、企业自动化 Agent | HTTP API / MCP 兼容调用 | 批量任务、定时调用、并发高 | 服务账号 Token、签名 Header | JSON |
| 未知客户端 | 未声明或无法识别的客户端 | 未知或变体协议 | 风险高、能力最小化 | 默认拒绝或匿名受限 | JSON 尝试解析 |

## 适配原则

- 所有客户端最终归一为相同的内部 MCP 工具调用语义。
- 协议差异只在适配层处理，不进入文档、报告、机器人、测试等核心业务服务。
- 未知客户端默认绑定最小权限策略。
- 有副作用能力必须经过权限策略和限流策略校验。
- 新增同类工具优先通过 `client_profiles`、`adapter_rules`、`access_policies` 和 `version_policies` 配置接入。
