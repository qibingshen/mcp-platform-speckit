# Quickstart: 智能测试中心

**Feature**: 004-smart-test-center  
**Audience**: 开发、测试、运维人员  
**Goal**: 在不改变原有 MCP、Swagger、CLI、双平台文档/报告/机器人能力的前提下，验证新增智能测试中心的端到端流程。

## 前置条件

1. 已完成项目基础配置，至少启用一个钉钉或飞书平台配置。
2. 本地服务可启动，数据库可用。
3. 若需要 AI 分析，已配置大模型 `api_url`、`api_key` 或密钥引用、模型名称。
4. 若需要页面自动化测试，运行环境已安装浏览器自动化运行时。
5. 若需要报告推送或在线文档归档，钉钉/飞书机器人和文档能力已通过现有功能验证。

## 启动服务

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 3000
```

## 通过 MCP 触发 Swagger 接口自动化测试

```json
{
  "name": "test.run",
  "arguments": {
    "test_types": ["swagger"],
    "target_url": "http://127.0.0.1:3000/openapi.json",
    "environment": "test",
    "concurrency": 2,
    "timeout_seconds": 30,
    "retry_count": 1,
    "report_mode": "brief",
    "push": {
      "enabled": false
    },
    "document": {
      "enabled": false
    }
  }
}
```

预期结果：返回 `task_id` 和初始状态，随后可通过 `test.get_task` 查询解析接口数、执行结果、通过率、异常记录和 AI 调用建议。

## 通过 CLI 触发性能测试

```powershell
mcp-platform test run --type performance --target-url http://127.0.0.1:3000/health --environment test --concurrency 5 --duration 30 --timeout 5 --report-mode full
```

预期结果：创建性能测试任务，并在报告中看到 QPS、RT、响应时延、TP90、TP95、TP99、成功率、错误率和吞吐量。

## 通过 HTTP 触发页面自动化测试

```http
POST /api/v1/tests/tasks
Content-Type: application/json

{
  "test_types": ["ui"],
  "target_url": "http://127.0.0.1:8080/swagger",
  "requirement": "打开 Swagger 页面，确认接口列表可见，点击一个接口展开详情",
  "environment": "test",
  "timeout_seconds": 30,
  "retry_count": 0,
  "report_mode": "full"
}
```

预期结果：大模型生成页面测试场景，页面自动化引擎执行访问、点击、断言和截图，报告包含步骤结果、错误日志、加载性能和兼容性建议。

## 查询任务状态

```json
{
  "name": "test.get_task",
  "arguments": {
    "task_id": "<task_id>"
  }
}
```

预期结果：返回状态、进度、摘要、错误信息和报告引用。

## 控制任务

```json
{
  "name": "test.control",
  "arguments": {
    "task_id": "<task_id>",
    "action": "pause",
    "reason": "人工检查目标环境"
  }
}
```

支持 `pause`、`terminate`、`retry`。

## 推送或归档报告

```json
{
  "name": "test.deliver_report",
  "arguments": {
    "report_id": "<report_id>",
    "delivery_type": "robot_group",
    "platform": "dingtalk",
    "corp_id": "<corp_id>",
    "target": "<group_id>"
  }
}
```

预期结果：复用现有机器人能力推送报告摘要；若 `delivery_type=online_document`，则复用现有文档能力保存为钉钉/飞书在线文档。

## 验证清单

- 三类测试可独立创建任务。
- 统一流程为配置 → AI 解析 → 自动执行 → 生成报告 → 推送飞书/钉钉或保存文档。
- Swagger 测试可解析接口、生成用例、组合调用。
- 性能测试输出 QPS、RT、响应时延、TP90、TP95、TP99、成功率、错误率。
- 页面自动化测试输出步骤、截图、错误日志和加载性能。
- MCP、CLI、HTTP 三个入口创建的任务在历史查询中一致。
- 智能测试中心启用后，原有文档、报告、机器人、Swagger、CLI 回归测试保持通过。
