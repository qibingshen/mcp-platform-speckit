"""智能测试报告生成与投递编排。"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from src.domain.ports import DocumentCreateRequest, DocumentEditRequest, DocumentInsertTableRequest
from src.domain.schemas.test import ReportDeliveryRequest


class TestReportService:
    __test__ = False

    def __init__(self, *, robot_service: Any = None, document_service: Any = None) -> None:
        self.robot_service = robot_service
        self.document_service = document_service

    async def build_report(
        self,
        *,
        task_id: str,
        test_types: list[str],
        results: list[dict[str, Any]],
        metrics: dict[str, Any] | None = None,
        ai_summary: str | None = None,
        composite_analysis: dict[str, Any] | None = None,
        mode: str = "brief",
    ) -> dict[str, Any]:
        passed = sum(1 for item in results if item.get("status") == "passed")
        failed = sum(1 for item in results if item.get("status") == "failed")
        skipped = sum(1 for item in results if item.get("status") in {"skipped", "blocked"})
        summary = {
            "test_types": test_types,
            "total": len(results),
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "metrics": metrics or {},
        }
        tables = self._tables(summary, results, composite_analysis)
        content = self._markdown(task_id, summary, results, ai_summary, mode, tables)
        return {
            "task_id": task_id,
            "report_title": f"智能测试报告 {task_id}",
            "report_mode": mode,
            "content_markdown": content,
            "summary": summary,
            "tables": tables,
            "created_at": datetime.now(UTC).isoformat(),
        }

    async def deliver(self, report: dict[str, Any], request: ReportDeliveryRequest) -> dict[str, Any]:
        if request.delivery_type == "robot_group" and self.robot_service:
            return await self._deliver_robot(report, request)
        if request.delivery_type == "online_document" and self.document_service:
            return await self._deliver_document(report, request)
        return {"status": "degraded", "error_message": "目标平台服务未配置，报告仅保存在本地历史"}

    async def _deliver_robot(self, report: dict[str, Any], request: ReportDeliveryRequest) -> dict[str, Any]:
        if hasattr(self.robot_service, "send_text"):
            result = await self.robot_service.send_text(
                request.platform, request.target, report["content_markdown"][:3500]
            )
            return {"status": "delivered", "message_id": getattr(result, "message_id", None)}
        return {"status": "degraded", "error_message": "机器人服务不支持统一 send_text"}

    async def _deliver_document(self, report: dict[str, Any], request: ReportDeliveryRequest) -> dict[str, Any]:
        if not all(hasattr(self.document_service, name) for name in ("create", "edit", "insert_table")):
            return {"status": "degraded", "error_message": "文档服务不支持结构化表格投递"}
        if not request.corp_id:
            return {"status": "degraded", "error_message": "在线文档投递需要 corp_id/app_id"}
        if request.platform == "dingtalk":
            result = await self.document_service.create(
                DocumentCreateRequest(
                    platform=request.platform,
                    corp_id=request.corp_id,
                    title=report["report_title"],
                    dir_path=request.target,
                    initial_content=report["content_markdown"],
                )
            )
            return {"status": "delivered", "doc_url": getattr(result, "url", None), "doc_id": result.doc_id}
        result = await self.document_service.create(
            DocumentCreateRequest(
                platform=request.platform,
                corp_id=request.corp_id,
                title=report["report_title"],
                dir_path=request.target,
            )
        )
        await self.document_service.edit(
            DocumentEditRequest(
                platform=request.platform,
                corp_id=request.corp_id,
                doc_id=result.doc_id,
                edits=[{"op": "append", "text": f"# {report['report_title']}\n\n"}],
            )
        )
        for table_name, table in report.get("tables", {}).items():
            rows = table.get("rows") or []
            columns = table.get("columns") or []
            if not rows or not columns:
                continue
            await self.document_service.edit(
                DocumentEditRequest(
                    platform=request.platform,
                    corp_id=request.corp_id,
                    doc_id=result.doc_id,
                    edits=[{"op": "append", "text": f"\n## {table.get('title') or table_name}\n"}],
                )
            )
            await self.document_service.insert_table(
                DocumentInsertTableRequest(
                    platform=request.platform,
                    corp_id=request.corp_id,
                    doc_id=result.doc_id,
                    columns=columns,
                    rows=rows,
                )
            )
        return {"status": "delivered", "doc_url": getattr(result, "url", None), "doc_id": result.doc_id}

    def _markdown(
        self,
        task_id: str,
        summary: dict[str, Any],
        results: list[dict[str, Any]],
        ai_summary: str | None,
        mode: str,
        tables: dict[str, Any],
    ) -> str:
        lines = [
            f"# 智能测试报告 {task_id}",
            "",
            "## 汇总",
            self._markdown_table(tables["summary"]["columns"], tables["summary"]["rows"]),
        ]
        metrics = summary.get("metrics") or {}
        if metrics:
            lines.extend(
                [
                    "",
                    "## 性能指标",
                    self._markdown_table(tables["metrics"]["columns"], tables["metrics"]["rows"]),
                ]
            )
        if ai_summary:
            lines.extend(["", "## AI 解读", ai_summary])
        if "composite_workflow" in tables:
            lines.extend(
                [
                    "",
                    "## 组合式测试执行链路",
                    self._markdown_table(
                        tables["composite_workflow"]["columns"], tables["composite_workflow"]["rows"]
                    ),
                    "",
                    "## 组合式测试方式清单",
                    self._markdown_table(
                        tables["composite_combinations"]["columns"], tables["composite_combinations"]["rows"]
                    ),
                    "",
                    "## 大模型组合分析建议",
                    self._markdown_table(tables["composite_llm"]["columns"], tables["composite_llm"]["rows"]),
                ]
            )
        if mode == "full":
            lines.extend(
                [
                    "",
                    "## 明细",
                    self._markdown_table(tables["details"]["columns"], tables["details"]["rows"]),
                ]
            )
        return "\n".join(lines)

    def _tables(
        self,
        summary: dict[str, Any],
        results: list[dict[str, Any]],
        composite_analysis: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        metrics = summary.get("metrics") or {}
        tables = {
            "summary": {
                "title": "汇总",
                "columns": ["指标", "值"],
                "rows": [
                    ["测试类型", ", ".join(summary.get("test_types") or [])],
                    ["用例总数", summary["total"]],
                    ["通过", summary["passed"]],
                    ["失败", summary["failed"]],
                    ["跳过/阻塞", summary["skipped"]],
                    ["通过率", self._rate(summary["passed"], summary["total"])],
                ],
            },
            "metrics": {
                "title": "性能指标",
                "columns": ["指标", "值"],
                "rows": [
                    ["QPS", f"{metrics.get('qps', 0):.2f}"],
                    ["平均响应时间", f"{metrics.get('rt_avg_ms', 0):.2f} ms"],
                    ["TP90", f"{metrics.get('tp90_ms', 0):.2f} ms"],
                    ["TP95", f"{metrics.get('tp95_ms', 0):.2f} ms"],
                    ["TP99", f"{metrics.get('tp99_ms', 0):.2f} ms"],
                    ["成功率", self._percent(metrics.get("success_rate", 0))],
                    ["错误率", self._percent(metrics.get("error_rate", 0))],
                    ["吞吐量", f"{metrics.get('throughput_bytes_per_sec', 0):.2f} bytes/s"],
                ],
            },
            "details": {
                "title": "明细",
                "columns": ["序号", "类型", "状态", "耗时", "接口/动作", "错误信息"],
                "rows": [self._detail_row(item) for item in results[:200]],
            },
        }
        if composite_analysis:
            tables["composite_workflow"] = {
                "title": "组合式测试执行链路",
                "columns": ["步骤", "业务动作", "接口/页面", "状态", "耗时", "断言重点"],
                "rows": composite_analysis.get("workflow_rows") or [],
            }
            tables["composite_combinations"] = {
                "title": "组合式测试方式清单",
                "columns": ["序号", "组合方式", "适用对象", "测试重点", "优先级"],
                "rows": composite_analysis.get("combination_rows") or [],
            }
            tables["composite_llm"] = {
                "title": "大模型组合分析建议",
                "columns": ["序号/项", "建议", "说明/错误"],
                "rows": composite_analysis.get("llm_rows") or [],
            }
        return tables

    def _detail_row(self, item: dict[str, Any]) -> list[Any]:
        endpoint = item.get("endpoint") or {}
        target = ""
        if endpoint:
            target = f"{endpoint.get('method', '')} {endpoint.get('path', '')}".strip()
        else:
            target = item.get("action") or item.get("result_type") or "-"
        duration = item.get("duration_ms")
        return [
            item.get("sequence_no", "-"),
            item.get("result_type", "case"),
            item.get("status", "-"),
            f"{duration} ms" if duration is not None else "-",
            target or "-",
            item.get("error_message") or "-",
        ]

    def _markdown_table(self, columns: list[str], rows: list[list[Any]]) -> str:
        header = "| " + " | ".join(self._cell(column) for column in columns) + " |"
        divider = "| " + " | ".join("---" for _ in columns) + " |"
        body = ["| " + " | ".join(self._cell(value) for value in row) + " |" for row in rows]
        return "\n".join([header, divider, *body])

    def _cell(self, value: Any) -> str:
        text = str(value if value is not None else "-")
        return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ")

    def _rate(self, numerator: int, denominator: int) -> str:
        return self._percent(numerator / denominator if denominator else 0)

    def _percent(self, value: Any) -> str:
        try:
            return f"{float(value):.2%}"
        except (TypeError, ValueError):
            return "0.00%"
