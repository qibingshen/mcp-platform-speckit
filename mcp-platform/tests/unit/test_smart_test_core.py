from __future__ import annotations

import json
from pathlib import Path

import pytest
import respx
from httpx import Response

from src.domain.schemas.test import TestTaskCreateRequest
from src.services.llm_service import LLMService
from src.services.test_engines.composite_analyzer import CompositeTestAnalyzer
from src.services.test_engines.performance_engine import calculate_metrics
from src.services.test_engines.swagger_parser import ParsedEndpointInfo, SwaggerParser
from src.services.test_report_service import TestReportService
from src.services.test_service import TestService


def test_test_task_request_accepts_swagger_local_file_without_target_url(tmp_path: Path) -> None:
    spec_file = tmp_path / "openapi.yaml"
    spec_file.write_text("openapi: 3.0.3\npaths: {}\n", encoding="utf-8")

    request = TestTaskCreateRequest(test_types=["swagger"], swagger_file=str(spec_file))

    assert request.source_type == "local_file"
    assert request.local_file_path == str(spec_file)


def test_test_task_request_accepts_composite_test_type() -> None:
    request = TestTaskCreateRequest(test_types=["composite"], target_url="https://example.com")

    assert request.test_types == ["composite"]


def test_test_task_request_rejects_performance_without_duration_or_total() -> None:
    with pytest.raises(ValueError, match="duration_seconds 或 request_total"):
        TestTaskCreateRequest(test_types=["performance"], target_url="https://example.com/health")


@pytest.mark.asyncio
async def test_swagger_parser_reads_local_openapi_file(tmp_path: Path) -> None:
    spec_file = tmp_path / "openapi.json"
    spec_file.write_text(
        json.dumps(
            {
                "openapi": "3.0.3",
                "paths": {
                    "/users": {
                        "get": {
                            "summary": "查询用户",
                            "parameters": [{"name": "page", "in": "query", "schema": {"type": "integer"}}],
                            "responses": {"200": {"description": "ok"}},
                        }
                    }
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    parsed = await SwaggerParser().parse(swagger_file=str(spec_file))

    assert len(parsed.endpoints) == 1
    endpoint = parsed.endpoints[0]
    assert endpoint.path == "/users"
    assert endpoint.method == "GET"
    assert endpoint.testable is True


def test_performance_metrics_include_required_rates() -> None:
    metrics = calculate_metrics(
        [
            {"duration_ms": 100, "status": "passed", "response_bytes": 1000},
            {"duration_ms": 200, "status": "failed", "response_bytes": 500},
            {"duration_ms": 300, "status": "passed", "response_bytes": 1500},
        ],
        elapsed_seconds=1.5,
    )

    assert metrics.qps == pytest.approx(2.0)
    assert metrics.rt_avg_ms == pytest.approx(200.0)
    assert metrics.success_rate == pytest.approx(2 / 3)
    assert metrics.error_rate == pytest.approx(1 / 3)
    assert metrics.throughput_bytes_per_sec == pytest.approx(2000.0)
    assert metrics.tp90_ms >= 200


@pytest.mark.asyncio
async def test_llm_service_degrades_when_api_unavailable() -> None:
    service = LLMService(api_url="", api_key=None, fallback_enabled=True)

    result = await service.analyze("report_summary", {"summary": "基础结果"})

    assert result.status == "degraded"
    assert "基础结果" in result.output_content


def test_test_service_blocks_production_performance_by_default() -> None:
    service = TestService(repository=None, llm_service=None, report_service=None)
    request = TestTaskCreateRequest(
        test_types=["performance"],
        target_url="https://example.com/health",
        environment="production",
        duration_seconds=10,
    )

    with pytest.raises(ValueError, match="生产环境"):
        service.validate_safety(request)


def test_llm_service_exposes_configured_model_and_endpoint() -> None:
    service = LLMService(
        api_url="https://llm.example.com/v1/chat/completions",
        api_key="secret",
        model="gpt-test",
        fallback_enabled=False,
    )

    assert service.api_url == "https://llm.example.com/v1/chat/completions"
    assert service.api_key == "secret"
    assert service.model == "gpt-test"
    assert service.fallback_enabled is False


@pytest.mark.asyncio
async def test_llm_service_calls_anthropic_messages_api() -> None:
    with respx.mock(assert_all_called=True) as router:
        request = router.post("https://open.bigmodel.cn/api/anthropic/v1/messages").mock(
            return_value=Response(200, json={"content": [{"type": "text", "text": "分析完成"}]})
        )
        service = LLMService(
            api_url="https://open.bigmodel.cn/api/anthropic",
            api_key="secret",
            model="GLM-4.7",
            provider="anthropic",
            fallback_enabled=False,
        )

        result = await service.analyze("report_summary", {"summary": "基础结果"})

    assert result.status == "completed"
    assert result.output_content == "分析完成"
    payload = request.calls.last.request.read().decode("utf-8")
    assert "GLM-4.7" in payload
    assert "基础结果" in payload
    assert "max_tokens" in payload


@pytest.mark.asyncio
async def test_composite_analyzer_generates_many_combination_methods() -> None:
    analyzer = CompositeTestAnalyzer()
    endpoints = [
        ParsedEndpointInfo(path="/users", method="GET", summary="查询用户"),
        ParsedEndpointInfo(path="/posts", method="POST", summary="创建文章", risk_level="write"),
        ParsedEndpointInfo(path="/posts/{id}", method="DELETE", summary="删除文章", risk_level="dangerous"),
    ]
    rows = analyzer.combination_rows(endpoints, results=[{"status": "failed"}])

    assert len(rows) >= 15
    assert any("权限" in row[1] for row in rows)
    assert any("并发" in row[1] for row in rows)
    assert any("UI + API" in row[1] for row in rows)


@pytest.mark.asyncio
async def test_test_report_service_renders_tables_for_push_content() -> None:
    report = await TestReportService().build_report(
        task_id="task-demo",
        test_types=["performance"],
        results=[
            {
                "sequence_no": 1,
                "result_type": "single_api",
                "status": "passed",
                "duration_ms": 123,
                "endpoint": {"method": "GET", "path": "/posts/1"},
            },
            {
                "sequence_no": 2,
                "result_type": "single_api",
                "status": "failed",
                "duration_ms": 456,
                "endpoint": {"method": "GET", "path": "/users/1"},
                "error_message": "timeout",
            },
        ],
        metrics={
            "qps": 1.5,
            "rt_avg_ms": 200,
            "tp90_ms": 250,
            "tp95_ms": 280,
            "tp99_ms": 300,
            "success_rate": 0.5,
            "error_rate": 0.5,
            "throughput_bytes_per_sec": 1024,
        },
        ai_summary="接口整体可用",
        composite_analysis={
            "workflow_rows": [[1, "读取用户", "GET /users/1", "passed", "123 ms", "状态码和用户名"]],
            "combination_rows": [[1, "正向主链路组合", "GET /users/1", "验证主业务闭环", "P0"]],
            "llm_rows": [["调用状态", "completed", "-"]],
        },
        mode="full",
    )

    content = report["content_markdown"]
    assert "| 指标 | 值 |" in content
    assert "| 用例总数 | 2 |" in content
    assert "| QPS | 1.50 |" in content
    assert "| 序号 | 类型 | 状态 | 耗时 | 接口/动作 | 错误信息 |" in content
    assert "| 2 | single_api | failed | 456 ms | GET /users/1 | timeout |" in content
    assert "## 组合式测试方式清单" in content
    assert "| 1 | 正向主链路组合 | GET /users/1 | 验证主业务闭环 | P0 |" in content
    assert "## 大模型组合分析建议" in content
    assert report["tables"]["summary"]["rows"][1] == ["用例总数", 2]
    assert report["tables"]["composite_combinations"]["rows"][0][1] == "正向主链路组合"


class _FakeDocumentService:
    def __init__(self) -> None:
        self.created = None
        self.edits = []
        self.tables = []

    async def create(self, request):
        from src.domain.ports import DocumentInfo

        self.created = request
        return DocumentInfo(doc_id="doc-1", title=request.title, url="mock://doc/doc-1", dir_path=request.dir_path)

    async def edit(self, request):
        self.edits.append(request)
        from src.domain.ports import DocumentInfo

        return DocumentInfo(doc_id=request.doc_id, title="", url="mock://doc/doc-1", dir_path="/")

    async def insert_table(self, request):
        self.tables.append(request)
        from src.domain.ports import DocumentInfo

        return DocumentInfo(doc_id=request.doc_id, title="", url="mock://doc/doc-1", dir_path="/")


@pytest.mark.asyncio
async def test_report_delivery_uses_structured_document_tables() -> None:
    document_service = _FakeDocumentService()
    report_service = TestReportService(document_service=document_service)
    report = await report_service.build_report(
        task_id="task-doc",
        test_types=["composite"],
        results=[],
        composite_analysis={
            "workflow_rows": [[1, "组合流程待生成", "-", "pending", "-", "补充接口"]],
            "combination_rows": [[1, "正向主链路组合", "接口", "主链路", "P0"]],
            "llm_rows": [["调用状态", "completed", "-"]],
        },
    )

    result = await report_service.deliver(
        report,
        request=__import__("src.domain.schemas.test", fromlist=["ReportDeliveryRequest"]).ReportDeliveryRequest(
            delivery_type="online_document",
            platform="feishu",
            corp_id="app-1",
            target="/reports",
        ),
    )

    assert result["status"] == "delivered"
    assert document_service.created.dir_path == "/reports"
    assert any(
        table.columns == ["序号", "组合方式", "适用对象", "测试重点", "优先级"]
        for table in document_service.tables
    )


@pytest.mark.asyncio
async def test_dingtalk_report_delivery_writes_full_markdown_once() -> None:
    document_service = _FakeDocumentService()
    report_service = TestReportService(document_service=document_service)
    report = await report_service.build_report(
        task_id="task-dingtalk",
        test_types=["composite"],
        results=[],
        composite_analysis={
            "workflow_rows": [[1, "读取用户", "GET /users/1", "passed", "123 ms", "状态码和用户名"]],
            "combination_rows": [[1, "正向主链路组合", "接口", "主链路", "P0"]],
            "llm_rows": [["调用状态", "completed", "-"]],
        },
    )

    result = await report_service.deliver(
        report,
        request=__import__("src.domain.schemas.test", fromlist=["ReportDeliveryRequest"]).ReportDeliveryRequest(
            delivery_type="online_document",
            platform="dingtalk",
            corp_id="corp-1",
            target="root-node",
        ),
    )

    assert result["status"] == "delivered"
    assert document_service.created.initial_content is not None
    assert "## 组合式测试方式清单" in document_service.created.initial_content
    assert "| 1 | 正向主链路组合 | 接口 | 主链路 | P0 |" in document_service.created.initial_content
    assert document_service.edits == []
    assert document_service.tables == []
