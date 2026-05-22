# Data Model: 智能测试中心

**Feature**: 004-smart-test-center  
**Date**: 2026-05-21  
**Storage Target**: 继续使用现有 SQLite/PostgreSQL + SQLAlchemy async + Alembic，本地持久化测试数据、AI 分析日志和历史报告。

## Entity: TestTask（测试任务）

**Purpose**: 表示一次由 MCP、CLI、HTTP 或定时计划触发的测试执行；三类测试可单独执行，也可在一个任务配置中组合执行。

**Fields**:
- `task_id`: 字符串主键，系统生成。
- `test_types`: 字符串数组，包含 `swagger` / `performance` / `ui` 中的一个或多个。
- `status`: 枚举，`pending` / `processing` / `paused` / `terminated` / `completed` / `failed` / `scheduled`。
- `trigger_source`: 枚举，`mcp` / `cli` / `http` / `scheduler`。
- `source_type`: 枚举，`url` / `local_file`，表示测试目标来自在线地址或本地文件。
- `target_url`: 字符串，Swagger/OpenAPI 地址、接口地址或页面 URL；当 Swagger 使用本地文件输入时可为空。
- `local_file_path`: 字符串，可为空，本地 Swagger/OpenAPI JSON/YAML 文件路径，仅允许服务端可访问路径。
- `environment`: 字符串，测试环境标识，例如 `dev`、`test`、`staging`、`production`。
- `enabled`: 布尔值，表示该任务配置是否启用。
- `config`: JSON，保存并发、超时、重试、认证、风险策略、推送和文档保存开关等配置摘要。
- `ai_config`: JSON，保存大模型调用配置摘要，不保存明文密钥。
- `report_profile`: 字符串，`brief` / `full` / 自定义报告模板标识。
- `push_enabled`: 布尔值，是否推送群消息。
- `document_enabled`: 布尔值，是否保存在线文档。
- `created_by`: 字符串，发起人或调用方。
- `trace_id`: 字符串，可为空，用于贯穿日志和审计。
- `parent_task_id`: 字符串，可为空，重测任务关联原任务。
- `created_at`: 时间戳。
- `started_at`: 时间戳，可为空。
- `completed_at`: 时间戳，可为空。
- `updated_at`: 时间戳。
- `error_code`: 字符串，可为空。
- `error_message`: 字符串，可为空。

**Relationships**:
- 一个 `TestTask` 拥有多个 `ParsedEndpoint`、`EndpointDependency`、`TestExecutionResult`、`PerformanceMetrics`、`UIAutomationScenario`、`AIAnalysisLog`。
- 一个 `TestTask` 可生成一个或多个 `TestReport`。
- 一个 `TestTask` 可由一个 `TestSchedule` 触发。

**Validation Rules**:
- `test_types` 不得为空，且每一项必须属于三大测试类型之一。
- `target_url` 与 `local_file_path` 至少提供一项；`source_type=url` 时 `target_url` 必须为合法 URL，`source_type=local_file` 时 `local_file_path` 必须指向允许读取的 JSON/YAML 文件。
- `environment` 必须非空；当标记为生产环境时，破坏性测试必须显式确认或跳过。
- `status` 只允许按状态机转换，不允许从终态回到运行态；重测必须创建新任务。

**State Transitions**:
- `pending` → `processing` → `completed`
- `pending` → `processing` → `failed`
- `processing` → `paused` → `processing`
- `processing` → `terminated`
- `scheduled` → `pending`
- 任意非终态 → `failed`（系统异常或服务重启恢复）

## Entity: TestConfiguration（测试配置）

**Purpose**: 表示用户为测试中心配置的执行参数，可嵌入任务，也可作为可复用配置保存。

**Fields**:
- `config_id`: 字符串主键。
- `name`: 配置名称。
- `test_types`: 字符串数组，允许单选或多选三类测试。
- `environment`: 测试环境。
- `concurrency`: 整数，并发数。
- `timeout_seconds`: 整数，单请求或单步骤超时时间。
- `retry_count`: 整数，重试次数。
- `duration_seconds`: 整数，性能测试持续时间，可为空。
- `request_total`: 整数，性能测试请求总量，可为空。
- `risk_policy`: 枚举，`skip_dangerous` / `confirm_required` / `allow_explicit`。
- `max_rate_per_second`: 整数，可为空，性能测试限流阈值。
- `push_targets`: JSON，钉钉/飞书群目标配置。
- `document_targets`: JSON，钉钉/飞书在线文档归档配置。
- `llm_profile`: JSON，大模型地址、模型名和模板标识，不保存明文密钥。

**Validation Rules**:
- `concurrency`、`timeout_seconds`、`retry_count`、`max_rate_per_second` 必须在系统安全限制内。
- `push_targets` 或 `document_targets` 可为空；为空时仅本地保存报告。
- 若 `test_types` 包含 `performance`，必须配置 `duration_seconds` 或 `request_total` 至少一项。

## Entity: ParsedEndpoint（接口定义）

**Purpose**: 表示从 Swagger/OpenAPI 文档解析出的接口定义。

**Fields**:
- `endpoint_id`: 字符串主键。
- `task_id`: 外键，关联 `TestTask`。
- `path`: 接口路径。
- `method`: HTTP 方法。
- `operation_id`: OpenAPI operationId，可为空。
- `summary`: 摘要说明。
- `parameters`: JSON，路径、查询、Header、Cookie 参数。
- `request_body_schema`: JSON，请求体结构。
- `response_schema`: JSON，响应结构。
- `auth_required`: 布尔值。
- `risk_level`: 枚举，`read` / `write` / `dangerous`。
- `testable`: 布尔值。
- `skip_reason`: 字符串，可为空。

**Relationships**:
- 多个 `ParsedEndpoint` 归属一个 `TestTask`。
- 多个 `EndpointDependency` 可描述接口之间的前后依赖。

**Validation Rules**:
- `method` 必须为标准 HTTP 方法。
- 对无法构造请求的接口，`testable=false` 且必须有 `skip_reason`。

## Entity: EndpointDependency（接口依赖）

**Purpose**: 表示大模型或规则分析出的接口组合调用依赖。

**Fields**:
- `dependency_id`: 字符串主键。
- `task_id`: 外键。
- `from_endpoint_id`: 前置接口。
- `to_endpoint_id`: 后续接口。
- `mapping`: JSON，前置响应字段到后续请求字段的映射。
- `scenario_name`: 业务场景名称。
- `confidence`: 浮点数，分析置信度。
- `source`: 枚举，`ai` / `rule` / `manual`。

**Validation Rules**:
- `confidence` 范围为 0 到 1。
- 同一组合调用流程中不得形成循环依赖，除非明确标记为轮询场景。

## Entity: TestExecutionResult（测试执行结果）

**Purpose**: 表示单接口、组合接口、性能请求批次或页面步骤的执行记录。

**Fields**:
- `result_id`: 字符串主键。
- `task_id`: 外键。
- `endpoint_id`: 外键，可为空；页面步骤可不关联接口。
- `sequence_no`: 整数，执行顺序。
- `result_type`: 枚举，`single_api` / `api_flow` / `performance_sample` / `ui_step`。
- `status`: 枚举，`passed` / `failed` / `skipped` / `blocked`。
- `request_summary`: JSON，脱敏后的请求摘要。
- `response_summary`: JSON，脱敏后的响应摘要。
- `duration_ms`: 整数。
- `retry_count`: 整数。
- `assertions`: JSON，断言结果。
- `error_code`: 字符串，可为空。
- `error_message`: 字符串，可为空。
- `screenshot_path`: 字符串，可为空，仅页面测试使用。
- `created_at`: 时间戳。

**Validation Rules**:
- 不保存敏感 Header、Cookie、Token 明文。
- 失败结果必须包含 `error_code` 或 `error_message`。

## Entity: PerformanceMetrics（性能指标）

**Purpose**: 表示性能测试聚合统计。

**Fields**:
- `metrics_id`: 字符串主键。
- `task_id`: 外键。
- `endpoint_id`: 外键，可为空。
- `qps`: 浮点数。
- `rt_avg_ms`: 浮点数。
- `rt_min_ms`: 浮点数。
- `rt_max_ms`: 浮点数。
- `latency_avg_ms`: 浮点数。
- `tp90_ms`: 浮点数。
- `tp95_ms`: 浮点数。
- `tp99_ms`: 浮点数。
- `success_rate`: 浮点数。
- `error_rate`: 浮点数。
- `throughput_bytes_per_sec`: 浮点数。
- `sample_count`: 整数。
- `created_at`: 时间戳。

**Validation Rules**:
- 百分比字段范围为 0 到 1。
- `sample_count` 必须大于 0。

## Entity: UIAutomationScenario（页面自动化场景）

**Purpose**: 表示由大模型生成或用户确认的页面自动化测试场景。

**Fields**:
- `scenario_id`: 字符串主键。
- `task_id`: 外键。
- `page_url`: 页面 URL。
- `requirement_text`: 用户输入的简易测试需求。
- `steps`: JSON，步骤数组，包含动作、定位器、输入值、预期断言。
- `ai_generated`: 布尔值。
- `review_status`: 枚举，`generated` / `accepted` / `adjusted` / `rejected`。
- `created_at`: 时间戳。

**Validation Rules**:
- 每个步骤必须包含 `action` 和预期结果。
- 涉及登录、上传、支付或删除等风险动作时必须标记风险。

## Entity: AIAnalysisLog（AI 分析记录）

**Purpose**: 记录大模型对接口逻辑、字段含义、业务流程、页面场景、性能瓶颈和优化建议的分析过程。

**Fields**:
- `analysis_id`: 字符串主键。
- `task_id`: 外键。
- `analysis_type`: 枚举，`swagger_parse` / `case_generation` / `flow_analysis` / `ui_scenario` / `performance_analysis` / `report_summary`。
- `prompt_template`: 模板标识。
- `input_summary`: JSON，脱敏输入摘要。
- `output_content`: 文本或 JSON。
- `status`: 枚举，`completed` / `failed` / `degraded`。
- `error_message`: 字符串，可为空。
- `created_at`: 时间戳。

**Validation Rules**:
- 不保存明文 APIKey。
- 报告中必须区分 AI 推断与实际测试事实。

## Entity: TestReport（测试报告）

**Purpose**: 表示统一格式测试报告。

**Fields**:
- `report_id`: 字符串主键。
- `task_id`: 外键。
- `report_title`: 标题。
- `report_mode`: 枚举，`brief` / `full` / `custom`。
- `content_markdown`: 报告正文。
- `summary`: JSON，核心统计摘要。
- `local_path`: 本地导出路径，可为空。
- `online_doc_platform`: 枚举，`dingtalk` / `feishu`，可为空。
- `online_doc_id`: 字符串，可为空。
- `online_doc_url`: 字符串，可为空。
- `created_at`: 时间戳。

**Validation Rules**:
- 报告必须包含测试结果、AI 分析、优化建议三类内容。
- 精简版报告仍必须保留失败摘要和关键指标。

## Entity: ReportDeliveryRecord（报告投递记录）

**Purpose**: 记录报告推送到钉钉群、飞书群或保存为在线文档的结果。

**Fields**:
- `delivery_id`: 字符串主键。
- `report_id`: 外键。
- `platform`: 枚举，`dingtalk` / `feishu`。
- `delivery_type`: 枚举，`robot_group` / `online_document` / `export_file`。
- `target`: 字符串，群 ID、文档目录或导出目标。
- `status`: 枚举，`pending` / `completed` / `failed`。
- `message_id`: 字符串，可为空。
- `doc_url`: 字符串，可为空。
- `error_message`: 字符串，可为空。
- `created_at`: 时间戳。
- `updated_at`: 时间戳。

**Validation Rules**:
- 失败记录必须保存失败原因。
- 可重试投递必须保留原始报告引用。

## Entity: TestSchedule（定时测试计划）

**Purpose**: 表示周期性触发测试任务的计划配置。

**Fields**:
- `schedule_id`: 字符串主键。
- `name`: 计划名称。
- `enabled`: 布尔值。
- `cron_expression`: Cron 表达式。
- `test_config`: JSON，复用测试配置。
- `last_task_id`: 字符串，可为空。
- `last_status`: 字符串，可为空。
- `next_run_at`: 时间戳，可为空。
- `created_at`: 时间戳。
- `updated_at`: 时间戳。

**Validation Rules**:
- `cron_expression` 必须可被 APScheduler 解析。
- 停用计划不得触发新任务。
