# Feature Specification: 多平台MCP中控服务（钉钉 + 飞书）

**Feature Branch**: `001-mcp-core-modules`  
**Created**: 2026-05-19  
**Status**: Draft  
**Input**: 用户描述：基于项目宪法，编写完整多平台MCP服务需求规格说明书，涵盖文档操作、智能报告生成、机器人对话三大能力，双平台（钉钉 + 飞书）对等支持，单实例双活运行。

---

## Clarifications

### Session 2026-05-19

- Q: MCP 服务的传输层协议与调用方式（HTTP+SSE / stdio / REST / 多模式并存）→ A: **HTTP + SSE**（服务以 HTTP Server 常驻，调用方 HTTP POST 发起 Tool 调用，异步事件通过 SSE 推送）
- Q: 机器人对话实现层次（纯规则 FSM / 外部 LLM 接入 / 混合模式）→ A: **混合模式**（已定义指令走 FSM 参数收集路由，优先精确匹配；未命中指令可选转发给外部 LLM API；LLM 集成默认关闭，需显式配置启用）
- Q: 钉钉应用类型（企业内部自建应用 / 第三方 ISV 应用 / 两种均支持）→ A: **两种均支持，通过配置项 `app_type` 区分**（同一服务实例可按配置切换内部应用或 ISV 应用鉴权模式）
- Q: 报告生成是否需要内置定时调度能力（内置 cron / 外部调度触发 / Webhook 端点）→ A: **不内置调度器**（服务仅提供按需 MCP Tool 调用接口，定时触发由外部调度器发起 HTTP 请求实现；报告元数据中以 `triggered_by=scheduler` 标识调度来源）
- Q: 服务是否需要监听钉钉文档变更事件（协同编辑 Webhook 回调）→ A: **支持**（服务提供钉钉 Event 回调接收端点，订阅文档变更通知并触发审计记录；端点 MUST 通过钉钉官方 HMAC 签名校验，有效事件通过 SSE 推送至已订阅的 MCP 客户端）

### Session 2026-05-19（飞书接入扩展澄清）

- Q: 飞书接入的平台激活模型（单实例单平台切换 / 单实例双平台双活 / 多实例独立部署）→ A: **双活模式**（同一服务实例同时加载钉钉 + 飞书两套 SDK 配置，维护各自独立的 Token 池，每次 MCP Tool 调用通过 `platform` 参数指定目标平台；仅配置一个平台时自动退化为单平台模式）
- Q: 双平台代码组织架构模式（抽象接口+适配器 / 命名空间隔离 / 共享基类）→ A: **抽象接口 + 平台适配器**（定义 `DocumentPort`、`ReportPort`、`RobotPort` 三个平台无关接口，钉钉与飞书各自实现；业务层调用接口，路由层按 `platform` 参数分发至对应适配器）
- Q: 飞书应用类型（仅内部应用 / 仅 ISV / 两者均支持）→ A: **两者均支持**（通过 `feishu_app_type` 字段区分 `internal` 企业自建和 `isv` 应用商店套件模式，运行时按配置加载对应鉴权流程；与钉钉 `app_type` 策略完全对称）
- Q: MCP Tool 路由机制——`platform` 参数缺失时的默认行为（必填返回 400 / 默认首个已配置平台 / 单平台自动填充双活报错）→ A: **必填参数，缺失时返回 400**（`platform` 在所有 MCP Tool input schema 中标记为 required；缺失时返回 `{"error":"missing_required_field","field":"platform","allowed":["dingtalk","feishu"]}`；单平台模式下仰必填以保持接口契约一致性）
- Q: 跨平台机器人指令集策略（完全相同指令集 / 平台独立指令 / 共享基础+平台扩展）→ A: **完全相同指令集，适配器内部处理平台差异**（钉钉和飞书机器人共享同一份指令注册表和 FSM 状态机定义；`/新建文档`、`/生成报告` 等指令在两个平台均有效；消息卡片渲染、Webhook 解析由各自适配器实现，对业务层透明）

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — 文档操作员通过MCP指令全生命周期管控钉钉文档 (Priority: P1)

作为企业内部文档操作员（或上游 AI Agent），我需要通过标准化的 MCP Tool 调用，完成对钉钉文档的完整生命周期操作——包括创建文档/表格、编辑段落内容、插入结构化数据（表格/图片）、设置权限、移动到指定目录、以及批量导出为标准格式文件。所有操作都应有审计留痕，权限不足或文档不存在时有明确的结构化错误响应。

**Why this priority**: 文档操作是本服务最基础的能力，报告生成和机器人对话均依赖此模块完成最终写入，是所有功能的基石。

**Independent Test**: 可独立通过调用 `doc_create`、`doc_edit_paragraph`、`doc_insert_table`、`doc_set_permission`、`doc_move`、`doc_export` 等 MCP Tool，验证完整文档生命周期，无需报告模块或机器人模块参与。

**Acceptance Scenarios**:

1. **Given** 有效的企业钉钉应用凭证和目标知识库空间 ID，**When** 调用 `doc_create` 并传入文档名称、目标目录路径和内容模板 ID，**Then** 系统在指定目录下创建文档并返回文档 ID 和可访问的文档 URL。
2. **Given** 已存在的文档 ID 和有效内容，**When** 调用 `doc_edit_paragraph` 传入段落索引和新内容，**Then** 文档对应段落被更新，操作写入审计日志（包含操作时间、调用方、文档 URL、操作结果）。
3. **Given** 已存在的文档 ID，**When** 调用 `doc_insert_table` 传入表格行列数据，**Then** 表格被插入至指定段落位置，无内容错位。
4. **Given** 已存在的文档 ID，**When** 调用 `doc_set_permission` 传入目标人员/部门和权限级别（只读/编辑），**Then** 权限生效，被授权方可访问，未授权方收到拒绝响应。
5. **Given** 调用方 AppKey 没有目标文档的写权限，**When** 调用任何写操作，**Then** 系统返回标准 MCP `403` 错误响应，不执行任何写入，审计日志记录 `WARN` 级别事件。
6. **Given** 传入不存在的文档 ID，**When** 调用任何文档操作，**Then** 系统返回标准 MCP `404` 错误响应，消息中包含文档 ID。
7. **Given** 已存在的文档目录下有多个文档，**When** 调用 `doc_export_batch` 传入文档 ID 列表和目标格式（PDF/Word），**Then** 文件总大小在 `export_size_limit_mb` 阈值内时同步返回下载链接列表；超过阈值时立即返回异步 `task_id`，调用方通过 `doc_export_task_status` MCP Tool 轮询任务进度和最终下载链接（FR-A009）。

---

### User Story 2 — 运营人员一键触发标准化业务报告生成并直存钉钉 (Priority: P2)

作为运营人员（或定时调度任务），我需要通过单次 MCP Tool 调用，指定数据来源（本地数据集、外部接口、钉钉表单）和报告模板（工作日报/项目进度报告/数据统计报告），系统自动完成数据拉取、格式化排版，并将报告写入指定钉钉文档位置，无需手动拼接内容。

**Why this priority**: 报告生成是用户最高频使用的智能化场景，直接对应"减少重复手工操作"的核心业务价值。

**Independent Test**: 可独立通过调用 `report_generate` MCP Tool，传入数据源描述和模板 ID，验证报告内容正确填入指定钉钉文档，无需机器人模块。

**Acceptance Scenarios**:

1. **Given** 可访问的本地 JSON 数据集路径和报告模板 ID，**When** 调用 `report_generate`，**Then** 系统读取数据、套用模板排版，将报告写入配置指定的钉钉知识库目录，返回文档 URL 和报告元数据（生成时间、数据截止时间、数据来源、触发方）。
2. **Given** 外部 HTTP 接口地址（含认证信息），**When** 调用 `report_generate` 指定数据源类型为"接口数据"，**Then** 系统安全请求外部接口获取数据后执行报告生成，接口不可用时快速失败并返回结构化错误，禁止生成空白报告。
3. **Given** 钉钉表单 ID，**When** 调用 `report_generate` 指定数据源类型为"表单数据"，**Then** 系统通过官方 SDK 拉取表单提交记录并填充报告。
4. **Given** 内置"工作日报"模板，**When** 生成后的报告写入钉钉，**Then** 文档命名符合规范格式 `日报_YYYYMMDD_[触发方标识]`，且包含各工作项状态分段。
5. **Given** 内置"项目进度报告"模板，**When** 生成后写入钉钉，**Then** 文档包含里程碑状态、风险列表、下一步计划三个标准分段。
6. **Given** 内置"数据统计报告"模板，**When** 生成后写入钉钉，**Then** 文档包含数据汇总表格和趋势描述文本，数据行数超配置阈值时自动分页。
7. **Given** 报告数据中有空值字段，**When** 生成报告，**Then** 空值以占位符（配置可定义）展示，不抛出异常。
8. **Given** 报告生成耗时超过 60 秒，**When** 调用 `report_generate`，**Then** 系统立即返回异步任务 ID，任务完成后通过机器人推送或回调通知调用方。

---

### User Story 3 — 群成员通过@机器人执行文档操作和报告生成 (Priority: P3)

作为钉钉群成员，我需要通过@机器人发送自然语言或标准化指令，触发文档创建、报告生成等操作，机器人能在多轮对话中保持上下文，理解指令意图并返回执行结果。管理员可用更高权限指令，普通成员仅可使用受限指令集。

**Why this priority**: 机器人是本服务对最终用户最直观的交互入口，降低使用门槛；但其依赖文档模块和报告模块，需在前两者稳定后实现。

**Independent Test**: 可独立通过模拟群消息事件，验证机器人的关键词识别、权限校验、指令解析和最终文档操作结果，无需真实钉钉群环境（沙箱模式可用）。

**Acceptance Scenarios**:

1. **Given** 机器人已接入内部群，**When** 成员发送 `@机器人 /新建文档 [文档名]`，**Then** 机器人调用 `doc_create` 创建文档，在群内回复包含文档链接的确认消息（内部话术：展示文档 URL 和操作者信息）。
2. **Given** 机器人已接入外部群（含外部访客），**When** 外部访客触发任何操作，**Then** 机器人仅返回外部话术（公开信息），不输出任何内部链接、员工姓名或业务数据。
3. **Given** 成员有正在进行的多轮对话（最多 20 轮），**When** 续发相关消息，**Then** 机器人保持上下文（已收集的参数状态），逐步引导完成复杂操作（如：先问报告类型→再问数据源→确认后执行生成）。
4. **Given** 普通成员执行需要管理员权限的指令（如 `/批量导出` 或 `/删除文档`），**When** 机器人收到该指令，**Then** 机器人回复"权限不足，请联系管理员"（内部话术），不执行操作，`WARN` 级别日志记录该事件。
5. **Given** 管理员在群中执行 `/生成周报 [数据源]`，**When** 机器人收到该指令，**Then** 机器人触发 `report_generate`，执行完成后在群内回复报告文档链接。
6. **Given** 机器人收到未命中任何指令规则的消息，**When** 处理该消息，**Then** 机器人回复"未识别指令"提示并输出可用指令列表，同时写入 `INFO` 级别日志，可选转人工处理。
7. **Given** 单会话轮次达到上限（默认 20 轮），**When** 成员继续发送消息，**Then** 机器人提示"对话轮次已达上限，请重新开始"并清除当前上下文。

---

### Edge Cases

- 当钉钉开放平台 API 触发限流时，系统如何通知调用方并启用退避重试？
- 批量导出操作中部分文档失败时，是整批失败还是部分成功返回？
- 报告数据行数极大（如10万行）时，分页逻辑如何定义边界？
- 机器人在同一群同时收到多个成员的并发指令时，如何保证上下文隔离（按会话 session 隔离）？
- 企业 AppKey 更换后，历史审计日志的关联关系如何保持？
- 钉钉文档 Webhook 事件重复推送时（同一 `event_id` 多次到达），如何保证幂等处理不重复写入审计日志？
- 文档变更事件的 SSE 推送目标无任何已连接客户端时，事件是否需要持久化排队等待后续消费？

---

## Requirements *(mandatory)*

### 全局 MCP 服务层功能需求

- **FR-G001**: 系统 MUST 以 HTTP + SSE 模式运行 MCP 服务端；HTTP 端口 MUST 可通过配置指定（默认 3000），同一端口同时提供 POST 接口（Tool 调用入口）和 SSE 端点（事件推送）。
- **FR-G002**: MCP HTTP 端点 MUST 要求调用方携带认证凭证（API Key 或 Bearer Token），凭证缺失或无效时 MUST 返回标准 `401` 错误响应，不执行任何 Tool 逻辑。
- **FR-G003**: SSE 连接 MUST 支持多客户端并发订阅；服务端 MUST 在异步任务完成时向对应订阅客户端推送结构化事件（含 `task_id`、`status`、`result`）；同时连接的 SSE 客户端数量受全局配置项 `sse_max_connections`（默认 50）约束，超出上限时 MUST 拒绝新连接并返回 HTTP 503 + `{"error":"sse_capacity_exceeded","limit":50}` + `Retry-After: 30` 响应头。
- **FR-G004**: MCP 服务 MUST 在响应头中声明所支持的 MCP 协议版本（`X-MCP-Version`），调用方可据此做版本兼容性判断。
- **FR-G005**: 系统 MUST 根据配置项 `app_type` 自动选择钉钉鉴权流程：`internal` 模式使用 corp_id + app_key/secret 换取 access_token；`isv` 模式使用 Suite Key/Secret + Suite Ticket 换取授权企业 Token，Token 刷新逻辑 MUST 自动处理（过期前主动续期），鉴权失败 MUST 返回标准 `401` 错误，不得将鉴权细节暴露至上层模块。
- **FR-G006**: 系统 MUST 支持**钉钉与飞书双平台同时激活**（双活模式）；每个平台的 SDK 连接、Token 池、Webhook 端点 MUST 相互隔离，互不影响；当配置中仅声明一个平台时，系统 MUST 自动以单平台模式启动（另一平台的模块不加载），无需代码修改；平台级别的健康状态 MUST 独立上报；健康检查端点 MUST 遵循以下响应规范：
  - `GET /health` — 整体状态，响应体 `{"status":"ok"|"degraded"|"down","platforms":{"dingtalk":"ok"|"degraded"|"down"|"disabled","feishu":"ok"|"degraded"|"down"|"disabled"},"uptime_seconds":<int>}`；HTTP `200`（ok/degraded）/ `503`（down）。
  - `GET /health/dingtalk` 和 `GET /health/feishu` — 单平台状态，响应体 `{"status":"ok"|"degraded"|"down","token_valid":<bool>,"last_token_refresh":"<ISO8601>"}`；未激活的平台端点返回 `{"status":"disabled"}`（HTTP 200）。
  - `GET /ready` — 就绪探针，所有已激活平台 Token 有效且数据库连接正常时返回 HTTP 200 `{"ready":true}`，否则返回 HTTP 503 `{"ready":false,"reason":"<description>"}`。
- **FR-G007**: 服务内部 MUST 采用**抽象接口 + 平台适配器模式**：定义 `DocumentPort`、`ReportPort`、`RobotPort` 三个平台无关接口，`DingTalkDocAdapter`、`FeishuDocAdapter` 等适配器各自实现对应接口；业务层仅使接口不指定平台，MCP Tool 路由层按 `platform` 参数将调用分发至对应平台适配器；适配器层 MUST 可被 Mock 适配器替换，以支持没有真实平台连接的单元测试和沙箱模式。
- **FR-G008**: 所有 MCP Tool 的 input schema 中 `platform` 字段 MUST 标记为 **required**；调用方未传入 `platform` 时，服务 MUST 返回 HTTP 400 并附带结构化错误体 `{"error":"missing_required_field","field":"platform","allowed":["dingtalk","feishu"]}`；`platform` 传入不在已激活平台列表内时，返回 HTTP 400 并列出当前已激活的平台列表；单平台模式下亦 MUST 传入对应平台名（接口契约在单/双平台模式间保持一致性）。
- **FR-G009**: 服务启动时 MUST 对所有必填配置项进行完整性校验，任何必填项缺失 MUST 立即以非零退出码退出，并输出结构化启动错误（`{"startup_error":"missing_config","missing_fields":["DINGTALK_APP_KEY",...]}`），禁止以"降级"方式绕过必填校验静默启动；ISV 条件必填项（`suite_key`/`suite_secret`）仅在 `app_type=isv` 时参与校验；密钥类字段（`*_secret`、`*_token`）MUST 通过 pydantic `SecretStr` 接收，若检测到字段值未从环境变量正确解析（即原样输入了环境变量名字符串），MUST 输出 `WARN` 日志并继续启动。
- **FR-G010**: 服务 MUST 支持 SIGTERM/SIGINT 信号触发优雅停机：收到信号后停止接受新 HTTP 请求；等待进行中的请求处理完毕，等待超时阈值为全局配置项 `graceful_shutdown_timeout_sec`（默认 30 秒），超时后强制中止；SSE 客户端连接 MUST 在关机前收到 `event: server_shutdown` 事件以便客户端主动重连；APScheduler Token 刷新 Job MUST 在优雅停机阶段停止调度；关机完成后记录 `INFO` 日志（含关机时间、正常完成的请求数、强制中止的连接数）。
- **FR-G011**: 审计日志和对话记录的定期清理 MUST 支持两种触发方式：(1) **外部触发**（默认）：外部 crontab 或调度器通过 `POST /internal/cleanup`（需 API Key 认证，请求体含 `{"target":"audit_log"|"conversation"|"all"}`）发起；(2) **内置定时清理**（可选）：配置项 `data_cleanup_enabled=true` 时，APScheduler 在每日 `data_cleanup_cron`（默认 `"0 2 * * *"`）触发；清理任务 MUST 按 `audit_log_retention_days` / `conversation_retention_days` 删除超期记录，并记录清理统计日志（`{deleted_count} rows cleaned from {table}`）；清理任务执行失败 MUST 记录 `ERROR` 级别日志，不影响主服务正常运行。

---

### 模块 A：钉钉文档操作模块

#### 功能需求

- **FR-A001**: 系统 MUST 支持在指定知识库空间和目录下创建在线文档或在线表格，接受文档名称、目标目录路径、内容模板 ID 作为入参，返回文档 ID 和文档 URL。
- **FR-A002**: 系统 MUST 支持按段落索引编辑已存在文档的内容，支持富文本段落和结构化内容（标题、正文、引用块）。
- **FR-A003**: 系统 MUST 支持向文档指定位置插入表格（含行列数据）和图片（含图片来源 URL 或 Base64）。
- **FR-A004**: 系统 MUST 支持为文档设置分级权限（只读/编辑/管理），可针对指定人员或部门生效。
- **FR-A005**: 系统 MUST 支持将文档从当前目录移动至目标目录，目标目录不存在时 MUST 快速失败并返回结构化错误。
- **FR-A006**: 系统 MUST 支持单文档及批量文档导出为 PDF 或 Word 格式；单文件超配置大小阈值时 MUST 切换为异步任务模式，返回任务 ID 并在完成后通知调用方。
- **FR-A007**: 系统 MUST 对所有文档写操作生成审计日志，包含：操作时间、调用方 AppKey/corp_id、文档 ID、文档 URL、操作类型、操作结果（成功/失败）。
- **FR-A008**: 系统 MUST 在文档不存在时返回标准 `404` 错误响应；调用方权限不足时返回标准 `403` 错误响应；不得静默降级或局部执行。
- **FR-A009**: 系统 MUST 记录批量导出任务的进度状态（待处理/处理中/已完成/失败），调用方可通过任务 ID 查询进度。
- **FR-A010**: 系统 MUST 提供钉钉 Event 回调接收端点（`/webhook/dingtalk/events`），接收钉钉开放平台推送的文档变更事件；端点 MUST 使用钉钉官方 HMAC-SHA256 算法验证请求签名，签名校验失败时 MUST 返回 `400` 并停止处理；有效事件 MUST 触发审计日志写入并通过 SSE 推送结构化变更通知至已订阅的 MCP 客户端（含 `event_id`、`doc_id`、`change_type`、`timestamp`）；相同 `event_id` 的重复推送 MUST 幂等处理，不重复触发审计写入。
- **FR-A011**: 飞书文档操作 MUST 与钉钉文档操作在业务功能上完全对等（对应 FR-A001~FR-A010 的飞书镜像实现），通过 `FeishuDocAdapter` 实现；平台差异点 MUST 由适配器层封装，对业务层透明：(1) 飞书 Webhook 端点为 `/webhook/feishu/events`，签名校验使用飞书 `verification_token`，若配置了 `feishu_encrypt_key` 则需额外解密 AES-CBC 加密的事件体；(2) 飞书知识库操作使用 `feishu_default_space_id` 作为默认空间；(3) 飞书 Open API 错误码（如 `99991663`、`1254200`）MUST 在适配器内映射至统一语义错误码（`resource_not_found` / `permission_denied` 等），禁止将平台原始错误码直接暴露给调用方；(4) 飞书文档变更 Webhook 事件体结构与钉钉不同，适配器负责标准化为统一内部格式 `{event_id, doc_id, change_type, timestamp}`。

#### 核心字段定义

| 字段名 | 说明 | 必填 | 约束 |
|---|---|---|---|
| `doc_id` | 文档唯一标识符 | 写操作必填 | 钉钉平台分配，不可修改 |
| `space_id` | 知识库空间 ID | 创建时必填 | 由企业配置项提供 |
| `dir_path` | 目录路径（相对于空间根目录） | 创建/移动必填 | 斜线分隔，如 `/团队文档/周报` |
| `template_id` | 内容模板 ID | 可选 | 为空时创建空白文档 |
| `export_format` | 导出格式 | 导出时必填 | 枚举：`pdf` / `docx` |
| `export_size_limit_mb` | 导出文件大小阈值（MB） | 系统配置 | 默认 50MB，超出转异步 |
| `permission_level` | 权限级别 | 设权时必填 | 枚举：`read` / `edit` / `manage` |
| `target_members` | 授权人员列表 | 设权时至少一项 | 支持 userId 或 deptId |

---

### 模块 B：智能报告生成模块

#### 功能需求

- **FR-B001**: 系统 MUST 支持三类数据源接入：本地文件（JSON/CSV）、外部 HTTP 接口（含 Basic Auth/Token 鉴权）、钉钉表单（通过官方 SDK 拉取提交记录）。v1 数据源类型枚举为 `local_file` / `http_api` / `dingtalk_form`；飞书表单数据源（`feishu_form`）不在 v1 范围内，可在 v2 按需扩展。
- **FR-B002**: 系统 MUST 内置三套标准报告模板：工作日报、项目进度报告、数据统计报告；各模板定义固定分段结构，字段映射规则可配置。
- **FR-B003**: 系统 MUST 自动将数据源数据填充至报告模板对应字段，空值字段以配置定义的占位符展示，不得因空值字段抛出异常。
- **FR-B004**: 系统 MUST 将生成的报告写入配置指定的钉钉知识库归档目录，写入位置不得偏离配置路径。
- **FR-B005**: 报告文档 MUST 包含完整元数据：生成时间、报告类型、数据截止时间戳、数据来源标识、触发方（用户 ID/Agent 名称/定时任务标识）。
- **FR-B006**: 数据统计报告中，当数据行数超过配置阈值时，系统 MUST 自动分页写入钉钉文档，不得截断数据。
- **FR-B007**: 报告生成过程中数据源不可达时，系统 MUST 立即返回快速失败响应，禁止生成空白报告或部分内容报告。
- **FR-B008**: 报告生成耗时超过 60 秒时，系统 MUST 立即返回异步任务 ID，任务完成后通过机器人消息或回调 URL 通知调用方。
- **FR-B009**: 系统 MUST 记录每次报告生成的全流程日志：数据拉取开始/完成、排版开始/完成、文档写入开始/完成，以及最终报告 URL。

#### 内置报告模板结构

| 模板 ID | 模板名称 | 固定分段 | 文档命名规范 |
|---|---|---|---|
| `tpl_daily` | 工作日报 | 今日完成事项、进行中事项、明日计划、风险提示 | `日报_YYYYMMDD_[触发方]` |
| `tpl_project` | 项目进度报告 | 里程碑状态、本期完成、风险与阻塞、下一步计划 | `项目报告_YYYYMMDD_[项目名]` |
| `tpl_stats` | 数据统计报告 | 数据概览（汇总表格）、趋势描述、详细明细（分页） | `统计报告_YYYYMMDD_[数据源标识]` |

#### 核心字段定义

| 字段名 | 说明 | 必填 | 约束 |
|---|---|---|---|
| `template_id` | 报告模板 ID | 必填 | 枚举：`tpl_daily` / `tpl_project` / `tpl_stats` |
| `data_source_type` | 数据源类型 | 必填 | 枚举：`local_file` / `http_api` / `dingtalk_form` |
| `data_source_config` | 数据源连接配置 | 必填 | 根据 `data_source_type` 不同，结构不同 |
| `target_dir_path` | 报告存档目录路径 | 可选 | 为空时使用全局归档目录配置 |
| `report_title` | 报告标题（覆盖模板默认命名） | 可选 | 为空时按命名规范自动生成 |
| `null_placeholder` | 空值占位符 | 系统配置 | 默认 `"—"` |
| `pagination_row_limit` | 分页行数阈值 | 系统配置 | 默认 500 行/页 |
| `async_timeout_sec` | 转异步阈值（秒） | 系统配置 | 默认 60 秒 |

---

### 模块 C：钉钉机器人对话模块

#### 功能需求

- **FR-C001**: 系统 MUST 支持监听钉钉群消息事件，识别@触发消息，并根据**共享指令注册表**（钉钉和飞书机器人共用）进行路由；消息卡片渲染和 Webhook 事件解析由钉钉 RobotAdapter 处理，对指令路由层透明。
- **FR-C002**: 系统 MUST 内置可配置的指令规则集，规则支持关键词精确匹配和前缀匹配，规则更新 MUST 支持热加载（无需重启服务）；消息路由优先级：精确匹配指令 → 前缀匹配指令 → 可选外部 LLM 兜底 → 回复"未识别指令"。
- **FR-C003**: 系统 MUST 支持单用户多轮连续对话，多轮对话实现为**参数收集状态机（FSM）**：机器人按步骤引导用户提供缺失参数（如报告类型→数据源→确认），在单会话内维护已收集参数和当前操作状态，单会话最大轮次上限 MUST 可配置（默认 20 轮）；FSM 状态集合与转移规则如下：
  - **`idle`（空闲）**：收到可识别指令且参数不完整 → `collecting_params`；收到参数完整的指令 → `executing`；收到不可识别消息 → 保持 `idle` 并触发 FR-C008 逻辑。
  - **`collecting_params`（参数收集中）**：收到用户补充输入 → 合并至 `collected_params`，参数完整时进入 `confirming`，不完整则继续提问留 `collecting_params`；收到 `/取消` 指令 → `idle`（清除已收集参数）。
  - **`confirming`（等待确认）**：用户回复"确认"/"是"/"好" → `executing`；用户回复"取消"/"否" → `idle`；无响应超时（180 秒）→ `idle`（机器人发送"对话已超时"提示）。
  - **`executing`（执行中）**：MCP Tool 调用完成（成功或失败）→ `idle`（结果推送至群，失败时附带错误提示）。
  - **`session_id` 派生公式**：`{platform}:{group_id}:{user_id}`；同一用户在不同群的会话相互独立；跨平台同一用户的会话也相互独立，不跨平台共享 FSM 状态。
  - **轮次上限处理**：当轮消息 MUST 仍正常处理并响应；状态清除（`collected_params` 置空、`current_intent` 置 `null`、`current_turns` 重置为 0）MUST 在响应发出后执行；机器人 MUST 在回复中提示"对话轮次已达上限，本次会话已重置"。
- **FR-C004**: 系统 MUST 通过对话指令支持以下文档操作触发：新建文档（`/新建文档`）、生成报告（`/生成报告` / `/生成周报` / `/生成日报`）。
- **FR-C005**: 系统 MUST 区分管理员与普通成员可用指令集；管理员专属指令包括但不限于：`/批量导出`、`/删除文档`、`/设置权限`；普通成员仅可使用只读查询和生成类指令；管理员身份识别 MUST 支持以下两种方式（可同时配置，取并集）：(1) **配置白名单**：服务配置文件声明 `admin_user_ids` 数组，每次消息事件对发送者 `userId` 做 O(1) 查找；(2) **平台群角色**：通过调用钉钉 `GET /v1.0/im/groups/{openConversationId}/members`（或飞书 `GET /im/v1/chats/{chat_id}/members`）接口查询发送者群角色（`owner`/`admin`），角色匹配时视为管理员；两种方式均无法查询时 MUST 降级为白名单方式兜底（白名单为空则所有用户均无管理员权限）；鉴权失败时 MUST 回复"权限不足，该操作需管理员授权"（内部话术），不执行操作，记录 `WARN` 日志（含 `user_id` + `attempted_command`）。
- **FR-C006**: 系统 MUST 根据群聊属性（内部群/外部群）或显式配置参数，自动选择内部话术或外部话术响应，两套话术 MUST 可独立配置。
- **FR-C007**: 外部话术响应 MUST 仅包含公开信息，严禁输出内部文档 URL、员工姓名、部门信息或任何业务数据。
- **FR-C008**: 未命中任何指令规则的消息 MUST 写入 `INFO` 级别日志；若外部 LLM 兜底已启用，MUST 将消息转发至配置 LLM 服务并将响应回复用户；若 LLM 未启用，机器人回复"未识别指令"提示及可用指令简介；任何情况下不得静默丢弃消息。
- **FR-C009**: 系统 MUST 保存全部机器人对话记录（含消息内容、发送者 ID、群 ID、时间戳、命中指令、执行结果），保留周期由部署配置决定（默认 90 天）。
- **FR-C010**: 机器人消息推送操作 MUST 在 P95 ≤ 2 秒内完成响应；超时 MUST 记录 `WARN` 级别日志。
- **FR-C011**: 系统 SHOULD 支持可选外部 LLM 兜底配置（`llm_fallback_enabled`，默认 `false`）；启用时，未命中指令的消息 MUST 通过配置指定的 LLM API（`llm_api_url` + `llm_api_token`，两者 MUST 通过环境变量注入）转发处理；LLM API 不可用时 MUST 降级为"未识别指令"响应，不得抛出未捕获异常；外部话术渠道（外部群）MUST 禁止启用 LLM 兜底，以防止业务数据泄露。
- **FR-C012**: 服务重启后，所有状态为 `processing` 的 `ReportTask` MUST 在启动初始化阶段被扫描并批量标记为 `failed`（`failure_reason: "service_restart"`），防止状态永久停留在 `processing`；状态为 `pending` 的任务 MUST 保留原状态，由任务执行器在启动后自动捡起重新执行；FSM 状态为 `executing` 的 `ConversationSession` MUST 重置为 `idle`，下次用户发消息时机器人回复"服务已重启，请重新发送指令"；服务启动完成后 MUST 通过日志输出重置统计（`{n} ReportTask(s) reset to failed, {m} ConversationSession(s) reset to idle`）。

#### 指令定义（钉钉与飞书平台共享，适配器处理平台差异）

| 指令 | 权限级别 | 触发方式 | 执行动作 |
|---|---|---|---|
| `/新建文档 [文档名]` | 普通成员 | 精确前缀匹配 | 调用 `doc_create` |
| `/生成日报` | 普通成员 | 精确匹配 | 调用 `report_generate`（`tpl_daily`） |
| `/生成周报` | 普通成员 | 精确匹配 | 调用 `report_generate`（`tpl_project`） |
| `/生成报告 [模板] [数据源]` | 管理员 | 精确前缀匹配 | 调用 `report_generate`（指定模板） |
| `/批量导出 [格式]` | 管理员 | 精确前缀匹配 | 调用 `doc_export_batch` |
| `/设置权限 [文档ID] [权限]` | 管理员 | 精确前缀匹配 | 调用 `doc_set_permission` |
| `/状态 [任务ID]` | 普通成员 | 精确前缀匹配 | 查询异步任务进度 |
| `/帮助` | 普通成员 | 精确匹配 | 返回可用指令列表 |

---

### 全局配置项与环境变量

#### 钉钉应用必填配置项

每个接入企业 MUST 在配置文件中声明以下配置节（支持多企业配置数组）：

| 配置项 | 环境变量 | 说明 | 必填 |
|---|---|---|---|
| `app_type` | `DINGTALK_APP_TYPE` | 应用类型：`internal`（企业内部自建）或 `isv`（第三方 ISV）| 必填 |
| `corp_id` | `DINGTALK_CORP_ID` | 企业唯一标识 | 必填 |
| `app_key` | `DINGTALK_APP_KEY` | 应用 Key | 必填 |
| `app_secret` | `DINGTALK_APP_SECRET` | 应用 Secret（MUST 通过环境变量注入，禁止写入代码） | 必填 |
| `suite_key` | `DINGTALK_SUITE_KEY` | ISV Suite Key（`app_type=isv` 时必填） | ISV 必填 |
| `suite_secret` | `DINGTALK_SUITE_SECRET` | ISV Suite Secret（MUST 通过环境变量注入） | ISV 必填 |
| `agent_id` | `DINGTALK_AGENT_ID` | 应用 Agent ID（机器人关联） | 机器人模块必填 |
| `default_space_id` | `DINGTALK_DEFAULT_SPACE_ID` | 默认知识库空间 ID | 文档模块必填 |
| `archive_dir_path` | `DINGTALK_ARCHIVE_DIR` | 文档归档根目录路径 | 文档/报告模块必填 |
| `robot_webhook_token` | `DINGTALK_ROBOT_TOKEN` | 机器人 Webhook 签名 Token | 机器人模块必填 |

#### 飞书应用必填配置项

每个接入企业 MUST 在配置文件中声明以下飞书配置节（与钉钉配置节并列，支持多企业数组）：

| 配置项 | 环境变量 | 说明 | 必填 |
|---|---|---|----|  
| `feishu_app_type` | `FEISHU_APP_TYPE` | 应用类型：`internal`（企业自建）或 `isv`（应用商店套件）| 必填 |
| `feishu_app_id` | `FEISHU_APP_ID` | 飞书应用 App ID | 必填 |
| `feishu_app_secret` | `FEISHU_APP_SECRET` | 飞书应用 App Secret（MUST 通过环境变量注入，禁止写入代码） | 必填 |
| `feishu_suite_key` | `FEISHU_SUITE_KEY` | ISV Suite Key（`feishu_app_type=isv` 时必填） | ISV 必填 |
| `feishu_suite_secret` | `FEISHU_SUITE_SECRET` | ISV Suite Secret（MUST 通过环境变量注入） | ISV 必填 |
| `feishu_verification_token` | `FEISHU_VERIFICATION_TOKEN` | 事件订阅签名校验 Token | Webhook 必填 |
| `feishu_encrypt_key` | `FEISHU_ENCRYPT_KEY` | 事件加密密钥（启用加密时必填） | 可选 |
| `feishu_default_space_id` | `FEISHU_DEFAULT_SPACE_ID` | 默认知识库空间 ID（知识库文档模块必填） | 文档模块必填 |
| `feishu_archive_dir_path` | `FEISHU_ARCHIVE_DIR` | 文档归档根目录路径 | 文档/报告模块必填 |
| `feishu_bot_app_id` | `FEISHU_BOT_APP_ID` | 机器人关联 App ID | 机器人模块必填 |

#### 全局运行时配置项

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `log_level` | `INFO` | 应用日志级别（DEBUG/INFO/WARN/ERROR） |
| `audit_log_retention_days` | `365` | 审计日志保留天数 |
| `conversation_retention_days` | `90` | 对话记录保留天数 |
| `max_conversation_turns` | `20` | 单会话最大轮次 |
| `report_async_timeout_sec` | `60` | 报告生成转异步的超时阈值（秒） |
| `export_size_limit_mb` | `50` | 文档导出转异步的文件大小阈值（MB） |
| `pagination_row_limit` | `500` | 报告数据分页行数阈值 |
| `null_placeholder` | `—` | 报告空值占位符 |
| `api_retry_max` | `3` | 钉钉 API 限流退避重试最大次数 |
| `api_retry_base_delay_ms` | `500` | 退避重试初始延迟（毫秒，指数退避） |
| `sse_max_connections` | `50` | SSE 最大并发客户端连接数，超出时返回 HTTP 503（CHK009）|
| `graceful_shutdown_timeout_sec` | `30` | 优雅停机最长等待时间（秒），超时后强制中止（CHK059）|
| `data_cleanup_enabled` | `false` | 是否启用内置数据清理定时任务（CHK060）|
| `data_cleanup_cron` | `"0 2 * * *"` | 内置数据清理任务 Cron 表达式（仅 `data_cleanup_enabled=true` 时生效）|
| `admin_user_ids` | `[]` | 管理员白名单 userId 列表（补充平台群角色识别，CHK031）|
| `confirming_timeout_sec` | `180` | FSM `confirming` 状态无响应超时秒数，超时自动回退至 `idle`（FR-C003）|

#### 权限分级配置

| 权限级别 | 可用 MCP Tool 范围 |
|---|---|
| `admin` | 全部 Tool（文档读写、报告生成、批量导出、权限管理、删除操作） |
| `operator` | 文档创建/编辑、报告生成、单文档导出、机器人推送 |
| `reader` | 文档只读查询、报告任务状态查询、机器人只读指令 |

---

## Success Criteria *(mandatory)*

### 可度量结果

- **SC-001**: 文档操作类 MCP Tool 调用 P95 响应时间 ≤ 5 秒（含钉钉 API 调用），文档操作成功率 ≥ 99%（非权限类错误）。
- **SC-002**: 报告生成（同步路径）P95 完成时间 ≤ 60 秒；60秒后 100% 转为异步任务并返回任务 ID。
- **SC-003**: 机器人消息推送 P95 响应时间 ≤ 2 秒；指令识别准确率（命中已配置规则）≥ 95%。
- **SC-004**: 所有文档写入操作和机器人对话记录 100% 生成结构化审计/对话日志，无漏记情况。
- **SC-005**: 多企业配置切换（轮换 AppKey）无需发布代码变更，仅需修改配置文件或环境变量后**重启服务**生效（v1 不内置主配置热加载机制；`robot_commands.yaml` 指令规则热加载由 FR-C002 单独覆盖；后续版本可按需引入 SIGHUP 信号触发 `config.yaml` 重载）。
- **SC-006**: 所有文档归档 100% 写入配置指定路径，0 个游离文档存在于指定路径外。
- **SC-007**: 外部话术渠道 0 次出现内部数据（文档 URL、员工信息、业务数据）泄露事件。
- **SC-008**: 服务支持本地调试、容器化部署、服务常驻三种模式，各模式健康检查接口 `/health` 可正常响应。

---

## Key Entities

- **DingTalkDoc（钉钉文档）**: 代表一个在线文档或表格，关键属性：`doc_id`（不可变，平台分配）、`space_id`、`dir_path`、`title`、`doc_type`（doc/sheet）、`created_at`、`last_modified_at`、`created_by`。与 AuditLog 通过 `doc_id` 关联。
- **DingTalkSpace（知识库空间）**: 代表一个钉钉知识库，包含多个目录树和文档。关键属性：`space_id`、`corp_id`、`root_path`。
- **ReportTask（报告生成任务）**: 代表一次报告生成执行实例。关键属性：`task_id`、`template_id`、`data_source_config`、`status`（pending/processing/completed/failed）、`output_doc_id`、`created_at`、`completed_at`、`triggered_by`。
- **ConversationSession（对话会话）**: 代表一个机器人与用户的连续对话上下文。关键属性：`session_id`（由 `group_id + user_id` 组合派生）、`current_turns`、`collected_params`（已收集的操作参数）、`current_intent`、`started_at`、`last_active_at`。
- **RobotMessage（机器人消息记录）**: 代表一条机器人收到或发出的消息。关键属性：`message_id`、`group_id`、`sender_id`、`content`、`direction`（inbound/outbound）、`matched_command`、`execution_result`、`timestamp`。与 ConversationSession 通过 `session_id` 关联。
- **AuditLog（审计日志）**: 代表一条操作留痕记录。关键属性：`log_id`、`timestamp`、`level`、`module`（doc/report/robot）、`corp_id`、`app_key`、`trace_id`、`operation_type`、`target_id`（doc_id / task_id / message_id）、`result`（success/failure）、`payload`（结构化 JSON）。
- **EnterpriseConfig（企业配置）**: 代表一个接入企业的钉钉应用配置。关键属性：`corp_id`、`app_type`（internal/isv）、`app_key`、`agent_id`、`default_space_id`、`archive_dir_path`、`scope`（admin/operator/reader）；ISV 模式下额外含 `suite_key`。支持多企业配置数组。

---

## Assumptions

- **MCP 传输层**：本服务以 HTTP + SSE 为唯一主传输协议对外提供 MCP 接口；调用方通过 HTTP POST 提交 Tool 调用请求，服务器通过 SSE 事件流推送异步任务进度与结果；本地调试模式亦使用 HTTP（localhost），不使用 stdio。
- **双平台双活模型**：同一服务实例同时运行钉钉和飞书两套平台适配器；各平台 SDK 连接、Token 刷新、Webhook 端点相互隔离；调用方在每次 MCP Tool 调用时通过 `platform` 参数指定目标平台（`dingtalk` / `feishu`）；仅配置一个平台时自动退化为单平台模式，另一平台模块不加载。
- **抽象接口 + 适配器模式**：服务内部采用 `DocumentPort`、`ReportPort`、`RobotPort` 三个平台无关接口，钉钉和飞书各自实现一套适配器；业务层统一调用抽象接口，MCP Tool 路由层按 `platform` 参数分发至对应适配器； Mock 适配器支持单元测试和沙箱模式。
- 所有接入企业均为钉钉或飞书应用，支持两种平台（通过顶层配置区分）；钉钉支持两种应用类型（通过配置项 `app_type` 区分）：**企业内部自建应用**（使用 corp_id + app_key/secret 换取 access_token）和**第三方 ISV 应用**（使用 Suite Key/Secret 及 Suite Ticket 定时刷新换取授权企业 Token）；飞书同样支持两种应用类型（通过 `feishu_app_type` 字段区分）：`internal`（企业自建，App ID + App Secret 换取 tenant_access_token）和 `isv`（应用商店套件，Suite Key/Secret 换取授权企业 Token）；与钉钉 `app_type` 策略完全对称；两种平台鉴权流程在服务内部封装，模块层无感知。
- 外部 HTTP 数据源接口由调用方负责保证可访问性，本服务不承担数据源稳定性保障。
- 钉钉表单数据拉取基于官方 SDK 表单 API，表单 ID 由调用方提供，本服务不管理表单结构定义。
- 机器人沙箱模式支持（无真实群环境下的指令测试）属于开发调试功能，不计入生产可用性指标。
- 报告生成定时触发由外部调度器（crontab、xxl-job 等）负责，本服务不内置 cron 调度引擎；外部调度器通过 HTTP POST 发起 MCP Tool 调用，报告元数据中 `triggered_by` 字段记录触发来源标识（如 `scheduler:daily-job`）。
- 报告模板的业务字段映射关系由运营人员通过配置文件维护，不提供 UI 配置界面（v1）。
- 对话会话上下文采用双层存储策略：运行时 FSM 状态存于服务内存（加速多轮对话状态读写），同步持久化至 `ConversationSession` 数据库表（支持 FR-C012 要求的重启后 `executing` 会话扫描与批量重置，由 `ConversationRepository.reset_executing_to_idle()` 在启动阶段执行）；`RobotMessage` 对话历史记录始终持久化至数据库，不受重启影响；v1 不支持多实例水平扩展（后续可引入 Redis 共享 FSM 状态）。
- 服务监听钉钉文档变更事件所需的 Webhook 回调 URL 由运维人员在钉钉开放平台后台手动注册；本服务仅负责接收并处理入站事件，不主动发起订阅注册 API 调用。
- 审计日志和对话记录的存储介质（本地文件/数据库）由部署配置决定，本规格不指定具体存储实现。

## Out of Scope

- 本服务不提供最终用户 Web 管理界面（配置管理、日志查看等）；所有配置通过配置文件或环境变量管理。
- 本服务不内置 cron 定时调度引擎；报告定时生成由外部调度器触发，本服务仅提供按需 MCP Tool 调用接口。
- 本服务不内置 AI 大语言模型推理能力；机器人对话默认基于指令 FSM 路由（规则匹配 + 参数收集状态机）；如需自然语言兜底，可配置接入外部 LLM 服务（`llm_api_url` + `llm_api_token` 通过环境变量提供），该功能默认关闭；外部群渠道中 LLM 兜底功能始终禁用。
- 钉钉文档版本历史管理和文档回滚功能不在 v1 范围内。
- 报告模板的可视化编辑器不在 v1 范围内。
