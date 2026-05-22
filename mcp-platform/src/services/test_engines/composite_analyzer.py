"""组合式业务流程测试分析与场景生成。"""

from __future__ import annotations

from collections import Counter
from typing import Any

from src.services.llm_service import LLMAnalysisResult, LLMService
from src.services.test_engines.swagger_parser import ParsedEndpointInfo


class CompositeTestAnalyzer:
    """Build deterministic composite-test tables and ask LLM for broader combinations."""

    async def analyze(
        self,
        *,
        llm_service: LLMService,
        endpoints: list[ParsedEndpointInfo],
        results: list[dict[str, Any]],
        metrics: dict[str, Any] | None = None,
        requirement: str | None = None,
    ) -> dict[str, Any]:
        workflow_rows = self.workflow_rows(results)
        combination_rows = self.combination_rows(endpoints, results)
        llm_payload = self._llm_payload(endpoints, results, metrics, requirement, combination_rows)
        prompt = (
            "你是企业级测试架构师。请基于 OpenAPI 接口、实际执行结果和业务目标，尽可能多地给出组合式业务流程测试方式。"
            "请覆盖正向链路、逆向/异常链路、数据一致性、权限、边界、幂等、并发、重试、超时、性能、UI+API 联动、"
            "跨系统投递、回归分层和风险优先级。输出中文，按条目给出，每条包含：组合方式、适用场景、断言重点、优先级。"
            "控制在 1200 字以内，不要输出 Markdown 表格。"
        )
        llm_result = await llm_service.analyze(
            "composite_test_combinations",
            llm_payload,
            prompt_template=prompt,
        )
        llm_rows = self.llm_rows(llm_result)
        return {
            "workflow_rows": workflow_rows,
            "combination_rows": combination_rows,
            "llm_rows": llm_rows,
            "llm_output": llm_result.output_content,
            "llm_status": llm_result.status,
            "llm_error_message": llm_result.error_message,
        }

    def workflow_rows(self, results: list[dict[str, Any]]) -> list[list[Any]]:
        api_results = [item for item in results if item.get("result_type") == "single_api"]
        rows: list[list[Any]] = []
        for index, item in enumerate(api_results[:30], start=1):
            endpoint = item.get("endpoint") or {}
            rows.append(
                [
                    index,
                    self._business_action(endpoint),
                    f"{endpoint.get('method', '')} {endpoint.get('path', '')}".strip() or "-",
                    item.get("status", "-"),
                    f"{item.get('duration_ms')} ms" if item.get("duration_ms") is not None else "-",
                    item.get("error_message") or "状态码、响应结构、业务字段、上下游依赖",
                ]
            )
        if rows:
            return rows
        return [[1, "组合流程待生成", "依赖 Swagger/API/UI 测试结果", "pending", "-", "补充接口或页面执行结果后生成"]]

    def combination_rows(
        self, endpoints: list[ParsedEndpointInfo], results: list[dict[str, Any]] | None = None
    ) -> list[list[Any]]:
        endpoint_labels = [self._endpoint_label(endpoint) for endpoint in endpoints[:12]]
        representative = "；".join(endpoint_labels[:4]) or "基于已执行接口/页面"
        method_counts = Counter(endpoint.method for endpoint in endpoints)
        has_write = any(endpoint.method in {"POST", "PUT", "PATCH"} for endpoint in endpoints)
        has_delete = any(endpoint.method == "DELETE" for endpoint in endpoints)
        has_auth = any(endpoint.auth_required for endpoint in endpoints)
        failed_count = sum(1 for item in results or [] if item.get("status") == "failed")
        rows = [
            [1, "正向主链路组合", representative, "串联核心 GET/POST 步骤，验证主业务闭环", "P0"],
            [2, "查询-详情-关联资源组合", representative, "列表到详情再到关联资源，验证 ID 传递和数据一致性", "P0"],
            [
                3,
                "创建-查询-更新-再查询组合",
                "写接口 + 读接口" if has_write else representative,
                "验证写入后可读、更新可见和字段一致",
                "P0" if has_write else "P1",
            ],
            [4, "异常参数组合", representative, "缺失、非法、越界、类型错误参数下错误码和错误文案一致", "P0"],
            [
                5,
                "权限矩阵组合",
                "鉴权接口" if has_auth else representative,
                "未登录、低权限、跨租户、管理员路径隔离",
                "P0" if has_auth else "P1",
            ],
            [6, "边界数据组合", representative, "空结果、最大分页、长文本、特殊字符、多语言数据", "P1"],
            [
                7,
                "幂等与重复提交组合",
                "POST/PUT/PATCH" if has_write else representative,
                "重复请求、重试、网络抖动下不产生重复副作用",
                "P0" if has_write else "P2",
            ],
            [8, "并发竞争组合", representative, "同一资源并发读写、顺序一致性、锁冲突和最终状态", "P1"],
            [9, "性能退化组合", representative, "接口链路 TP90/TP95、慢步骤定位、组合链路总耗时", "P1"],
            [
                10,
                "失败补偿组合",
                representative,
                "中间步骤失败后的状态回滚、可重试性和错误提示",
                "P0" if failed_count else "P1",
            ],
            [
                11,
                "删除/归档后访问组合",
                "DELETE 接口 + 查询接口" if has_delete else representative,
                "删除或归档后的详情、列表、关联资源状态",
                "P0" if has_delete else "P2",
            ],
            [12, "UI + API 端到端组合", representative, "页面操作触发接口，接口结果反映到 UI 状态", "P1"],
            [13, "跨平台投递组合", representative, "测试结果生成报告后推送钉钉/飞书/在线文档", "P1"],
            [14, "回归冒烟组合", representative, "选取 P0 主链路和历史失败点，形成每次发布必跑集合", "P0"],
            [15, "混沌与超时组合", representative, "上游超时、限流、429/5xx、半成功响应下系统降级", "P1"],
        ]
        if method_counts:
            rows.append(
                [
                    16,
                    "方法覆盖组合",
                    ", ".join(f"{k}:{v}" for k, v in sorted(method_counts.items())),
                    "确保读写删和安全跳过策略均被覆盖",
                    "P1",
                ]
            )
        return rows

    def llm_rows(self, result: LLMAnalysisResult) -> list[list[Any]]:
        paragraphs = [line.strip(" -0123456789.、") for line in result.output_content.splitlines() if line.strip()]
        rows = [["调用状态", result.status, result.error_message or "-"]]
        for index, paragraph in enumerate(paragraphs[:20], start=1):
            rows.append([index, paragraph[:80], paragraph[80:260] or "-"])
        return rows

    def _llm_payload(
        self,
        endpoints: list[ParsedEndpointInfo],
        results: list[dict[str, Any]],
        metrics: dict[str, Any] | None,
        requirement: str | None,
        combination_rows: list[list[Any]],
    ) -> dict[str, Any]:
        status_counts = Counter(item.get("status", "unknown") for item in results)
        return {
            "requirement": requirement or "生成尽可能完整的组合式业务流程测试方式",
            "endpoint_count": len(endpoints),
            "endpoints": [
                {
                    "method": endpoint.method,
                    "path": endpoint.path,
                    "summary": endpoint.summary,
                    "risk_level": endpoint.risk_level,
                    "auth_required": endpoint.auth_required,
                }
                for endpoint in endpoints[:30]
            ],
            "result_status_counts": dict(status_counts),
            "metrics": metrics or {},
            "deterministic_combinations": combination_rows[:16],
        }

    def _business_action(self, endpoint: dict[str, Any]) -> str:
        summary = endpoint.get("summary")
        if summary:
            return str(summary)[:60]
        method = endpoint.get("method", "").upper()
        path = endpoint.get("path", "")
        if method == "GET" and "{" in path:
            return "读取资源详情"
        if method == "GET":
            return "读取资源列表/状态"
        if method == "POST":
            return "创建资源或提交动作"
        if method in {"PUT", "PATCH"}:
            return "更新资源状态"
        if method == "DELETE":
            return "删除或归档资源"
        return "执行业务接口"

    def _endpoint_label(self, endpoint: ParsedEndpointInfo) -> str:
        summary = f"({endpoint.summary[:20]})" if endpoint.summary else ""
        return f"{endpoint.method} {endpoint.path}{summary}"
