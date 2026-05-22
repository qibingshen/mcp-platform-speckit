# 智能测试中心 CLI 契约

CLI 继续采用现有 `argparse` + `COMMANDS` 注册表模式，新增 `test` 命令组。除非另有说明，命令通过 MCP Tool 调用统一服务，输出支持 `human`、`json`、`quiet`。

## 命令：`test run`

**用途**: 创建并启动测试任务。

**参数**:
- `--type`: 必填，可重复或使用逗号分隔，取值为 `swagger` / `performance` / `ui`。
- `--target-url`: 可选，Swagger/OpenAPI 地址、接口地址或页面 URL；当 `--type swagger` 且提供 `--swagger-file` 时可省略。
- `--swagger-file`: 可选，本地 Swagger/OpenAPI JSON/YAML 文件路径，用于在线地址不可访问或需要离线解析的场景。
- `--environment`: 可选，默认 `test`。
- `--concurrency`: 可选，并发数。
- `--timeout`: 可选，超时时间，单位秒。
- `--retry`: 可选，重试次数。
- `--duration`: 可选，性能测试持续时间，单位秒。
- `--request-total`: 可选，性能测试请求总量。
- `--max-rate`: 可选，性能测试限流阈值，单位为每秒请求数。
- `--requirement`: 可选，页面自动化测试需求。
- `--report-mode`: 可选，`brief` / `full` / `custom`。
- `--push-platform`: 可选，`dingtalk` / `feishu`。
- `--push-group-id`: 可选，群 ID。
- `--document-platform`: 可选，`dingtalk` / `feishu`。
- `--document-dir-path`: 可选，在线文档归档目录。

**MCP Tool**: `test.run`

## 命令：`test status`

**用途**: 查询测试任务状态。

**参数**:
- `--task-id`: 必填。

**MCP Tool**: `test.get_task`

## 命令：`test control`

**用途**: 暂停、终止或重测任务。

**参数**:
- `--task-id`: 必填。
- `--action`: 必填，`pause` / `terminate` / `retry`。
- `--reason`: 可选，操作原因。

**MCP Tool**: `test.control`

## 命令：`test reports`

**用途**: 查询历史测试报告。

**参数**:
- `--type`: 可选，测试类型筛选，可重复或使用逗号分隔。
- `--status`: 可选，任务或报告状态。
- `--target-url`: 可选，目标地址。
- `--limit`: 可选，默认 50。

**MCP Tool**: `test.list_reports`

## 命令：`test deliver`

**用途**: 重新推送或归档已有测试报告。

**参数**:
- `--report-id`: 必填。
- `--delivery-type`: 必填，`robot_group` / `online_document` / `export_file`。
- `--platform`: 必填，`dingtalk` / `feishu`。
- `--corp-id`: 可选，企业标识。
- `--target`: 必填，群 ID、文档目录或导出目标。

**MCP Tool**: `test.deliver_report`
