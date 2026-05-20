# 全维度开发+测试+上线验收清单

**Feature**: `001-mcp-core-modules` — 钉钉+飞书双平台MCP中控服务  
**Purpose**: Unit Tests for English — 验证需求规格的完整性、清晰度、一致性与可测量性  
**Created**: 2026-05-19  
**Audience**: 全阶段通用（`Dev` 开发自检 / `Review` PR评审 / `Release` 上线验收）  
**Depth**: Comprehensive — 覆盖 10 个验收维度，60 项质量检查  
**Traceability**: 每项引用 Spec 小节、contracts 文件或 data-model.md

---

> **阅读指南**
> 每个清单项测试的是**需求文档本身的质量**，而非实现行为：
> - `[Completeness]` — 需求是否完整覆盖此场景
> - `[Clarity]` — 需求是否足够清晰可量化
> - `[Consistency]` — 需求间是否无矛盾
> - `[Gap]` — 需求中存在未定义的盲区
> - `[Measurability]` — 验收条件是否可客观度量

---

## 1. 环境配置需求完整性

- [ ] CHK001 - 钉钉 10 项必填配置项（`app_type` / `corp_id` / `app_key` / `app_secret` / `suite_key` / `suite_secret` / `agent_id` / `default_space_id` / `archive_dir_path` / `robot_webhook_token`）是否全部定义了对应环境变量名、数据类型、模块级必填条件（如 `agent_id` 仅机器人模块必填）和取值约束？ `[Completeness, Spec §钉钉应用必填配置项]` `Release`
- [ ] CHK002 - 飞书 11 项必填配置项是否与钉钉配置项对称定义？ISV 条件字段（`feishu_suite_key` / `feishu_suite_secret`）的条件必填逻辑是否与钉钉 ISV 字段完全对称？ `[Completeness, Spec §飞书应用必填配置项]` `Release`
- [ ] CHK003 - 密钥类字段（所有 `*_secret`、`*_token` 字段）是否明确规定"MUST 通过环境变量注入、禁止写入代码或配置文件"？是否定义了启动时的违规检测机制（自动扫描配置值是否为环境变量引用）？ `[Clarity, Spec §FR-G005]` `Review`
- [ ] CHK004 - 10 项全局运行时配置项（`log_level` / `audit_log_retention_days` 等）是否全部定义了默认值、取值范围和越界时的降级行为（使用默认值 vs 启动失败）？ `[Completeness, Spec §全局运行时配置项]` `Dev`
- [ ] CHK005 - 服务启动时必填配置缺失的行为是否明确定义（快速失败 + 结构化启动错误输出，还是降级为单平台模式）？错误信息是否规定了必须包含缺失字段名？ `[Gap, Edge Case]` `Release`
- [ ] CHK006 - 多企业配置数组中重复 `corp_id` 的冲突检测规则（拒绝启动 vs 覆盖后者 vs 取先者）是否在需求或配置规范中定义？ `[Gap, Edge Case]` `Dev`

---

## 2. 通用基础能力需求

- [ ] CHK007 - MCP HTTP 服务端口的配置项名称（环境变量名）、默认值（3000）和端口冲突时的启动行为是否完整定义？同一端口同时提供 POST 调用接口与 SSE 端点的路由规则是否有规范？ `[Completeness, Spec §FR-G001]` `Dev`
- [ ] CHK008 - MCP HTTP 认证方式（API Key 或 Bearer Token）是否明确指定了 header 名称、凭证格式规范？认证失败时的精确响应格式（HTTP 401 + 响应体 JSON 结构）是否与 standard_error_response 对齐？ `[Clarity, Spec §FR-G002, contracts/robot_tools.json §standard_error_response]` `Review`
- [ ] CHK009 - SSE 多客户端并发上限（research.md 记录为 50）是否已写入 spec 配置项或全局运行时配置表？超出上限时的处理策略（返回 503 / 队列等待）是否有需求定义？ `[Gap, Spec §FR-G003]` `Review`
- [ ] CHK010 - `X-MCP-Version` 响应头的格式规范（semver 字符串？枚举版本号？）和客户端版本不兼容时的处理方式是否明确定义？ `[Clarity, Spec §FR-G004]` `Dev`
- [ ] CHK011 - 配置热加载的范围是否清晰区分三类：可热加载（speech 模板 / 指令规则集）/ 需重启（密钥 / corp_id / SDK 参数）/ 未明确（全局运行时配置项）？ `[Clarity, Spec §FR-C002, Spec §SC-005]` `Review`
- [ ] CHK012 - `/health`、`/health/dingtalk`、`/health/feishu`、`/ready` 四个健康检查端点的响应体 JSON Schema（状态枚举值、必含字段、状态 `degraded` 的触发条件）是否有完整定义？ `[Gap, Spec §FR-G006]` `Release`

---

## 3. 文档功能需求完整性（双平台）

- [ ] CHK013 - `doc_create` 的 `dir_path` 参数格式规范（斜线分隔、根路径表示、最大深度限制、特殊字符转义规则）是否完整定义？不存在目录时的行为（自动创建 vs 快速失败）是否有需求说明？ `[Clarity, Spec §FR-A001]` `Dev`
- [ ] CHK014 - `doc_edit_paragraph` 的段落索引格式（0-based 还是 1-based？）及支持的富文本元素类型（标题层级 H1-H6 / 正文 / 引用块 / 有序无序列表）是否完整枚举？不支持的元素类型如何处理？ `[Clarity, Spec §FR-A002]` `Dev`
- [ ] CHK015 - `doc_insert_table` 的表格数据结构（行列二维数组格式、Cell 支持的内容类型、合并单元格是否支持）是否有 JSON Schema 定义？ `[Completeness, Spec §FR-A003, contracts/doc_tools.json]` `Dev`
- [ ] CHK016 - `doc_set_permission` 的 `target_members` 字段是否规定了 `userId` 和 `deptId` 的格式差异、混合传入时的处理顺序，以及授权人员上限？ `[Clarity, Spec §FR-A004]` `Dev`
- [ ] CHK017 - `doc_move` 的目标目录不存在时的"快速失败"是否量化为具体错误码（`resource_not_found` vs 专有错误码）和精确响应体格式？ `[Clarity, Spec §FR-A005]` `Review`
- [ ] CHK018 - 批量导出（`doc_export_batch`）的"部分文档失败"处理策略（全批失败 vs 返回已成功文档+失败清单）是否在需求或 Edge Case 中明确定义？ `[Gap, Spec §Edge Cases]` `Review`
- [ ] CHK019 - 审计日志的 7 个必填字段是否对"批量操作"场景明确规定记录粒度（每个文档独立一条 vs 批次聚合一条）？ `[Clarity, Spec §FR-A007]` `Review`
- [ ] CHK020 - 飞书文档操作（相当于 FR-A001~FR-A010 的飞书对等需求）是否有独立规格声明，或明确说明"与钉钉完全对等，适配器处理平台差异"？双平台行为差异点（如目录结构差异）是否已枚举？ `[Gap, Consistency]` `Release`

---

## 4. 报告生成需求完整性

- [ ] CHK021 - 三种数据源配置（`local_file` / `http_api` / `dingtalk_form`）的 `oneOf` Schema 是否分别完整定义了所有必填字段、字段类型和约束（如 `timeout_sec` ≤ 55 秒以避免超过同步阈值）？ `[Completeness, Spec §FR-B001, contracts/report_tools.json]` `Dev`
- [ ] CHK022 - 三套报告模板的字段映射规则（数据源字段名 → 模板占位符名）是否有配置规范定义？运营人员如何修改字段映射（配置文件格式）是否在需求中说明？ `[Gap, Spec §FR-B002]` `Review`
- [ ] CHK023 - 空值占位符（`null_placeholder`）的适用范围（仅文本字段 vs 表格 Cell vs 全部字段）是否明确？表格 Cell 空值与文本段落空值是否有独立占位符配置？ `[Clarity, Spec §FR-B003]` `Dev`
- [ ] CHK024 - 报告归档路径"不得偏离配置路径"的校验机制（运行时路径校验 vs 仅配置阶段静态检查）和违规时行为（报告生成失败 vs 告警写入）是否明确定义？ `[Clarity, Spec §FR-B004]` `Review`
- [ ] CHK025 - 异步任务（>60s）的 `task_id` 格式规范、后续通知渠道（机器人消息 / 回调 URL / SSE 事件）的触发条件与选择优先级是否完整规定？ `[Completeness, Spec §FR-B008]` `Dev`
- [ ] CHK026 - 数据源不可达时"禁止生成空白报告"的触发条件是否量化（HTTP 超时阈值 / DNS 失败 / 返回 200 但数据为空数组时是否判为可达）？ `[Clarity, Spec §FR-B007]` `Review`
- [ ] CHK027 - 分页写入钉钉/飞书文档时，多页文档的命名规则（如 `统计报告_20260519_第1页`）和页间导航（目录文档？首页汇总？）是否有需求定义？ `[Gap, Spec §FR-B006]` `Dev`

---

## 5. 机器人对话需求完整性

- [ ] CHK028 - 指令注册表（钉钉+飞书共用）的配置文件格式（YAML Schema）是否有规范定义，以支持热加载、版本控制和 Mock 测试？ `[Completeness, Spec §FR-C002]` `Dev`
- [ ] CHK029 - FSM 状态机的状态集合（idle / collecting_params / confirming / executing）和状态转移条件（用户输入 / 超时 / 参数完整判定）是否已在设计产物中正式定义（状态转移图或转移条件表）？ `[Gap, Spec §FR-C003]` `Review`
- [ ] CHK030 - `session_id` 派生公式（`{platform}:{group_id}:{user_id}`）中，同一用户在不同群的会话隔离是否通过 `group_id` 保证？跨平台同一用户的会话是否明确规定为独立 session（无跨平台共享）？ `[Clarity, Spec §FR-C003, data-model.md]` `Dev`
- [ ] CHK031 - 管理员身份识别机制（钉钉/飞书群成员 Role API 查询 vs 服务配置白名单 vs 应用权限配置）是否有明确的需求定义？鉴权失败时的响应内容（是否告知权限不足原因）是否规定？ `[Gap, Spec §FR-C005]` `Review`
- [ ] CHK032 - 外部话术的"禁止输出清单"（内部文档 URL 的格式特征、员工姓名字段、部门信息字段、业务数据范围）是否明确枚举？过滤机制（内容扫描 vs 响应模板限制）是否有需求定义？ `[Completeness, Spec §FR-C007]` `Release`
- [ ] CHK033 - 单会话轮次达上限（默认 20 轮）后的处理是否完整规定：当轮消息是否仍处理 / 内存状态清除时机 / DB 快照如何标记 / 后续新消息是否自动开启新 session？ `[Clarity, Spec §FR-C003]` `Dev`
- [ ] CHK034 - 飞书机器人 Webhook 事件格式与钉钉的差异点（事件体 JSON 结构差异、签名算法差异）是否在 spec 或 research.md 中明确列出，以便验证"对业务层透明"的适配器封装是否完整？ `[Gap, Spec §FR-C001]` `Review`

---

## 6. 平台兼容性需求

- [ ] CHK035 - 单平台模式下，调用未激活平台的 MCP Tool 时返回的错误码（`platform_unavailable`）和响应体（含已激活平台列表）是否有完整规范？ `[Completeness, Spec §FR-G006, contracts/robot_tools.json §error_codes]` `Release`
- [ ] CHK036 - 双平台 Token 池隔离的技术边界（独立的 `asyncio.Lock` 实例、独立的内存 dict）是否在 research.md 或 data-model.md 中明确说明？是否覆盖了一个平台 Token 刷新失败不影响另一平台的故障隔离需求？ `[Clarity, Spec §FR-G006, research.md §R7]` `Review`
- [ ] CHK037 - 双平台并行调用（同一进程同时处理来自钉钉和飞书的 MCP Tool 请求）时的并发安全需求（Token 池写入加锁、SSE 广播队列线程安全）是否在需求或设计产物中有明确说明？ `[Gap, Consistency]` `Review`
- [ ] CHK038 - 钉钉 Webhook 签名（HMAC-SHA256 + 时间戳防重放）和飞书 Webhook 签名（verification_token + encrypt_key）的校验规范是否分别完整定义，且覆盖了签名校验失败的 HTTP 400 响应要求？ `[Completeness, Spec §FR-A010]` `Release`

---

## 7. 异常场景需求完整性

- [ ] CHK039 - `contracts/robot_tools.json` 定义的 10 种统一错误码是否覆盖全部 12 个 MCP Tool 的所有可能失败路径？是否有未映射的平台原始错误场景（如钉钉特有的企业状态异常）？ `[Completeness, contracts/robot_tools.json §standard_error_response]` `Review`
- [ ] CHK040 - 钉钉/飞书 API 限流退避重试（最多 3 次，500ms 初始延迟，指数退避）策略：超出最大重试次数后是否规定了最终错误码（`rate_limit_exceeded`）和响应体格式？调用方是否有指引说明是否可安全重试？ `[Clarity, Spec §config §api_retry_max, research.md §R5]` `Review`
- [ ] CHK041 - 网络中断期间进行中的报告生成异步任务（`ReportTask.status=processing`）的状态保持与服务重启后的恢复机制是否有需求定义（任务继续 vs 标记为 failed vs 人工干预）？ `[Gap, Edge Case]` `Release`
- [ ] CHK042 - 文档不存在（`404`）和权限不足（`403`）的错误响应是否规定为双平台统一格式（不透传平台原始错误字段给调用方）？平台原始错误码仅通过 `code` 字段前缀（`DINGTALK_`/`FEISHU_`）透出的规范是否有文档说明？ `[Consistency, Spec §FR-A008, contracts/robot_tools.json §standard_error_response]` `Review`
- [ ] CHK043 - JSON Schema 参数校验失败（输入参数类型错误、枚举值不合法）的详细错误响应（含违规字段路径 + 违规原因 + allowed 值）格式是否在需求或 contracts 中定义？ `[Gap, Spec §FR-G008]` `Dev`
- [ ] CHK044 - 批量导出（`doc_export_batch`）中部分文档超大小限转异步时，"混合结果"响应格式（同步完成文档 + 异步任务 ID 列表并存）是否有规范定义？ `[Gap, Edge Case]` `Dev`

---

## 8. 接口标准化需求

- [ ] CHK045 - 全部 12 个 MCP Tool（`doc_create` / `doc_edit_paragraph` / `doc_insert_table` / `doc_set_permission` / `doc_move` / `doc_export` / `doc_export_batch` / `report_generate` / `report_task_status` / `robot_send_message` / `robot_query_session` / `robot_reset_session`）是否均在 `contracts/` 目录下有完整的 `inputSchema` + `outputSchema` JSON Schema 定义？ `[Completeness, contracts/]` `Release`
- [ ] CHK046 - 所有 12 个 Tool 的 `outputSchema` 是否均将 `trace_id` 定义为 `required` 字段？错误响应路径（non-2xx）的 `trace_id` 保证是否有统一说明？ `[Consistency, contracts/]` `Review`
- [ ] CHK047 - MCP Tool 命名约定（`snake_case`、模块前缀 `doc_` / `report_` / `robot_`）是否有规范文档？是否存在不符合此约定的 Tool 名称？ `[Clarity, Spec §FR-G007]` `Dev`
- [ ] CHK048 - 所有 Tool 的成功响应 HTTP 状态码是否统一定义（同步成功 `200` / 创建成功 `201` / 异步接受 `202`）？当前 contracts 中的 outputSchema 是否与此规范对齐？ `[Consistency, Gap]` `Review`
- [ ] CHK049 - `platform` 字段的 enum 值（`["dingtalk", "feishu"]`）是否在全部 12 个 Tool 的 `inputSchema` 中使用完全一致的定义？是否存在大小写不一致或枚举值缺失的情况？ `[Consistency, Spec §FR-G008, contracts/]` `Dev`

---

## 9. 性能需求可测量性

- [ ] CHK050 - 文档操作类 Tool P95 ≤ 5 秒的测量基准是否明确定义计时起止点（从 HTTP 请求到达服务 → 到响应发出？还是端到端含网络传输？）？P99 是否有定义？ `[Clarity, Spec §SC-001]` `Release`
- [ ] CHK051 - 机器人消息推送 P95 ≤ 2 秒的计时基准（从收到钉钉/飞书 Webhook 事件到机器人发出回复的时间？还是从 MCP Tool 调用到响应？）是否有明确说明？ `[Clarity, Spec §SC-003, Spec §FR-C010]` `Release`
- [ ] CHK052 - 报告生成同步/异步切换的 60 秒阈值计时范围（是否含外部 HTTP 数据拉取时间？是否含文档写入时间？）是否明确定义，以保证阈值判断的可测量性？ `[Clarity, Spec §FR-B008, Spec §SC-002]` `Dev`
- [ ] CHK053 - 批量操作（`doc_export_batch` 批量导出 N 个文档）的性能需求（如 100 篇文档的端到端最大耗时预期）是否在 spec 或 research.md 中有规范？ `[Gap, Edge Case]` `Review`
- [ ] CHK054 - 文档操作成功率 ≥ 99%（SC-001）的统计分母计算规则（全部调用 vs 排除权限错误/参数校验错误后的有效调用）是否明确定义？ `[Clarity, Spec §SC-001]` `Release`

---

## 10. 上线运维需求

- [ ] CHK055 - 审计日志的 24 种操作类型枚举（data-model.md 定义）是否完整覆盖所有 12 个 MCP Tool 的操作场景？飞书平台操作是否与钉钉平台操作使用相同枚举值还是独立枚举？ `[Completeness, data-model.md §AuditLog]` `Release`
- [ ] CHK056 - 审计日志追加写入（append-only）的 PostgreSQL `INSERT-only` 权限配置和 ORM `before_flush` 拦截器的规范是否在 data-model.md 中完整定义？SQLite 开发环境下仅 ORM 层拦截的降级是否有文档说明？ `[Completeness, data-model.md §AuditLog]` `Release`
- [ ] CHK057 - 三种部署模式（本地调试 `uvicorn` / Docker Compose / systemd `gunicorn`）的健康检查命令和预期响应格式是否全部在 `quickstart.md` 中定义？Mock 平台模式的配置方式（`MOCK_PLATFORM` 环境变量）是否完整说明？ `[Completeness, quickstart.md]` `Release`
- [ ] CHK058 - 服务重启后会话上下文清空（Assumptions 已声明）的处理是否包含：正在收集参数的 FSM 会话如何告知用户（下次消息时提示重新开始？）；进行中的异步 ReportTask 如何处理（自动标记为 failed / 保留 processing 状态）？ `[Completeness, Spec §Assumptions]` `Release`
- [ ] CHK059 - 服务优雅停机（graceful shutdown）的行为需求（等待进行中 HTTP 请求处理完毕的超时 / SSE 连接的关闭通知 / APScheduler 后台 Job 的中止方式）是否有明确定义？ `[Gap]` `Release`
- [ ] CHK060 - 对话记录（`conversation_retention_days` 默认 90 天）和审计日志（`audit_log_retention_days` 默认 365 天）的定时清理机制（内置定时 Job vs 外部脚本）、触发方式和清理失败的告警需求是否有定义？ `[Gap, Spec §全局运行时配置项]` `Release`

---

## 清单摘要

| 维度 | CHK 范围 | 项目数 | 主要关注质量维度 |
|---|---|---|---|
| 1. 环境配置 | CHK001-006 | 6 | Completeness / Gap |
| 2. 通用基础能力 | CHK007-012 | 6 | Clarity / Gap |
| 3. 文档功能（双平台） | CHK013-020 | 8 | Clarity / Gap / Consistency |
| 4. 报告生成 | CHK021-027 | 7 | Completeness / Clarity / Gap |
| 5. 机器人对话 | CHK028-034 | 7 | Gap / Completeness |
| 6. 平台兼容性 | CHK035-038 | 4 | Completeness / Consistency |
| 7. 异常场景 | CHK039-044 | 6 | Completeness / Gap |
| 8. 接口标准化 | CHK045-049 | 5 | Consistency / Completeness |
| 9. 性能可测量性 | CHK050-054 | 5 | Clarity / Measurability |
| 10. 上线运维 | CHK055-060 | 6 | Completeness / Gap |
| **合计** | CHK001-060 | **60** | — |

### 高优先级关注项（标记 `[Gap]` 的未定义盲区）

| CHK | 缺口描述 | 影响 |
|---|---|---|
| CHK005 | 启动时配置缺失的精确行为 | 上线故障排查困难 |
| CHK009 | SSE 并发上限配置项 | 生产负载未定义上界 |
| CHK012 | 健康检查端点响应 Schema | 运维监控无标准可依 |
| CHK020 | 飞书文档操作对等规格 | 飞书功能验收无依据 |
| CHK029 | FSM 状态机正式定义 | 机器人对话实现无参考 |
| CHK031 | 管理员身份识别机制 | 权限验收无法标准化 |
| CHK041 | 异步任务重启后恢复策略 | 生产稳定性盲区 |
| CHK059 | 优雅停机行为定义 | 运维操作无安全标准 |
| CHK060 | 数据清理机制定义 | 存储容量管理未定义 |
