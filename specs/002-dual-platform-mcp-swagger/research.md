# Research: 双平台办公 MCP 服务与 Swagger 在线文档

## Decision 1: 主体架构沿用现有五层分层，不做重构

**Decision**: 保持 MCP 协议接入层、业务调度层、平台抽象接口层、平台适配实现层、底层支撑层五层结构不变。

**Rationale**: 当前代码已经映射到该结构：`router/tools` 负责 MCP 和 HTTP 接入，`services` 负责业务调度，`ports` 定义平台抽象，`adapters/dingtalk` 与 `adapters/feishu` 隔离平台实现，`core/storage/models` 提供配置、鉴权、日志、数据库和调度支撑。新增 Swagger 文档只读取契约和代理调用，不需要改变业务分层。

**Alternatives considered**: 将 Swagger 与 MCP router 合并为同一个主 app。拒绝原因：无法满足独立端口、可关闭、端口冲突不影响主服务的澄清边界。

## Decision 2: Swagger 文档服务采用独立 FastAPI app + 独立 uvicorn server task

**Decision**: 新增 `src/docs/app.py` 创建轻量文档 app，由主服务启动流程在配置开启时拉起独立 uvicorn server task，监听 `swagger_docs_host` / `swagger_docs_port`。

**Rationale**: FastAPI 已在项目依赖中，天然支持 OpenAPI schema、Swagger UI 静态页面和 TestClient；使用同栈技术可减少依赖和部署复杂度。独立 uvicorn server 满足独立端口要求，启动失败可降级并不影响核心 MCP 主服务。

**Alternatives considered**: 单独引入 Flask/Starlette app、静态 Nginx 托管、或将 docs route 挂到主服务。拒绝原因：新增栈增加维护成本；静态托管难以自动同步运行时 Tool；主服务挂载不满足独立端口与解耦。

## Decision 3: OpenAPI 文档以运行时 MCP Tool 注册表为事实来源

**Decision**: `src.router.mcp_router.TOOLS` 是接口文档生成的主数据源；`src/docs/metadata.py` 仅补充分组、示例、响应说明和展示字段。

**Rationale**: 已有契约测试要求 runtime tools、Markdown 文档和类 Swagger JSON 对齐。以运行时 Tool 注册表为事实来源能最大限度避免文档与代码漂移，满足“代码修改自动同步文档内容”。

**Alternatives considered**: 维护单独 OpenAPI YAML/JSON 或从 Markdown 反向生成。拒绝原因：会形成第二套手写接口清单，违背新增需求 FR-028。

## Decision 4: Try it out 通过受控代理进入既有 MCP `/mcp/tools/call`

**Decision**: Swagger 页面在线调试请求调用 docs app 的 `/swagger/try-it-out`，该端点校验鉴权和请求形状后调用核心 MCP 主服务 `/mcp/tools/call`，透传标准响应。

**Rationale**: 这样能保证在线调试与普通 MCP 调用共享鉴权、权限、平台路由、业务校验、审计日志、错误映射和 trace_id，不会复制业务逻辑。

**Alternatives considered**: docs app 直接 import service/container 执行业务。拒绝原因：会形成第二条业务执行路径，容易绕过 MCP 契约和审计约束。

## Decision 5: Swagger 配置进入 GlobalSettings 并支持 YAML/env 覆盖

**Decision**: 在 `GlobalSettings` 增加 `swagger_docs_enabled`、`swagger_docs_host`、`swagger_docs_port`、`swagger_docs_paths`、`swagger_docs_openapi_path`、`swagger_docs_try_it_out_enabled`、`swagger_docs_environment_policy`。

**Rationale**: 当前配置系统已由 Pydantic + YAML + env 插值承担全局运行时配置，继续扩展该模型可保持配置驱动和启动校验一致性。

**Alternatives considered**: 独立 docs 配置文件。拒绝原因：部署者需要维护额外配置源，且不利于统一环境策略。

## Decision 6: 统一错误码表由 `src.core.errors` 导出并录入 OpenAPI components

**Decision**: 在错误模块建立可枚举的全局错误码描述表，OpenAPI builder、Markdown 文档和契约测试都引用该表。

**Rationale**: 当前错误类已经集中在 `src.core.errors`。补充元数据表可避免 Swagger 文档、运行时响应和测试之间不一致。

**Alternatives considered**: 在 OpenAPI builder 内硬编码错误码。拒绝原因：错误码演进时容易遗漏，违反全局统一错误说明。

## Decision 7: 机器人闲聊/指令分流在现有 parser/FSM 层完成

**Decision**: 保留现有机器人服务和 FSM 结构，在 `command_parser` / `command_registry` / `state_machine` 上补充意图优先级：可识别功能指令优先，普通闲聊走话术/对话路径。

**Rationale**: 机器人能力属于现有业务调度层和 FSM 层，Swagger 不应接触对话业务。该决策满足“互不冲突”和宪法话术分层要求。

**Alternatives considered**: 在 adapter 层按平台分别处理意图。拒绝原因：会造成双平台行为不对等，上层使用场景不一致。

## Decision 8: 报告生成不引入在线编辑接口

**Decision**: 保留模板渲染与写入文档链路，不新增报告在线编辑、富文本编辑、管理 UI 或草稿修改接口。

**Rationale**: 澄清明确报告只做自动渲染入库；项目宪法也要求以接口/指令调用为核心，不开发可视化富文本编辑界面。

**Alternatives considered**: 在 Swagger 中提供 report.update 或 report.edit 调试入口。拒绝原因：超出需求范围并会改变业务边界。
