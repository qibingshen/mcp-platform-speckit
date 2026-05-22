"""智能测试中心请求与响应模型。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TestType = Literal["swagger", "performance", "ui", "composite"]
TaskStatus = Literal["pending", "processing", "paused", "terminated", "completed", "failed", "scheduled"]
ReportMode = Literal["brief", "full", "custom"]
RiskPolicy = Literal["skip_dangerous", "confirm_required", "allow_explicit"]


class LLMConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    api_url: str | None = None
    api_key_ref: str | None = None
    api_key: str | None = None
    model: str | None = None
    prompt_template: str | None = None


class PushConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    enabled: bool = False
    platform: Literal["dingtalk", "feishu"] | None = None
    corp_id: str | None = None
    group_id: str | None = None


class DocumentArchiveConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    enabled: bool = False
    platform: Literal["dingtalk", "feishu"] | None = None
    corp_id: str | None = None
    dir_path: str | None = None


class TestTaskCreateRequest(BaseModel):
    __test__ = False

    model_config = ConfigDict(extra="forbid")

    test_types: list[TestType] = Field(min_length=1)
    target_url: str | None = None
    swagger_file: str | None = None
    source_type: Literal["url", "local_file"] = "url"
    local_file_path: str | None = None
    environment: str = "test"
    enabled: bool = True
    concurrency: int = Field(default=1, ge=1)
    timeout_seconds: int = Field(default=30, ge=1)
    retry_count: int = Field(default=0, ge=0)
    duration_seconds: int | None = Field(default=None, ge=1)
    request_total: int | None = Field(default=None, ge=1)
    max_rate_per_second: int | None = Field(default=None, ge=1)
    requirement: str | None = None
    llm: LLMConfig | None = None
    push: PushConfig = Field(default_factory=PushConfig)
    document: DocumentArchiveConfig = Field(default_factory=DocumentArchiveConfig)
    report_mode: ReportMode = "brief"
    risk_policy: RiskPolicy = "skip_dangerous"
    created_by: str = "mcp:unknown"

    @field_validator("test_types")
    @classmethod
    def _dedupe_test_types(cls, value: list[TestType]) -> list[TestType]:
        deduped = list(dict.fromkeys(value))
        if not deduped:
            raise ValueError("test_types 不能为空")
        return deduped

    @model_validator(mode="after")
    def _normalize_source_and_check_requirements(self) -> TestTaskCreateRequest:
        if self.swagger_file and not self.local_file_path:
            self.local_file_path = self.swagger_file
        if self.local_file_path and not self.target_url:
            self.source_type = "local_file"
        if not self.target_url and not self.local_file_path:
            raise ValueError("target_url 或 swagger_file 必须提供一项")
        if "performance" in self.test_types and not (self.duration_seconds or self.request_total):
            raise ValueError("性能测试必须配置 duration_seconds 或 request_total")
        if "ui" in self.test_types and not self.requirement:
            self.requirement = "打开页面并检查关键内容可见"
        return self

    def config_summary(self) -> dict[str, Any]:
        return {
            "concurrency": self.concurrency,
            "timeout_seconds": self.timeout_seconds,
            "retry_count": self.retry_count,
            "duration_seconds": self.duration_seconds,
            "request_total": self.request_total,
            "max_rate_per_second": self.max_rate_per_second,
            "risk_policy": self.risk_policy,
            "push": self.push.model_dump(exclude_none=True),
            "document": self.document.model_dump(exclude_none=True),
        }


class TestTaskResponse(BaseModel):
    task_id: str
    status: str
    progress: int = 0
    trace_id: str | None = None
    summary: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None


class TestTaskDetailResponse(TestTaskResponse):
    config: dict[str, Any] = Field(default_factory=dict)
    results: list[dict[str, Any]] = Field(default_factory=list)
    reports: list[dict[str, Any]] = Field(default_factory=list)


class TestControlRequest(BaseModel):
    action: Literal["pause", "terminate", "retry"]
    reason: str | None = None


class TestReportResponse(BaseModel):
    report_id: str
    task_id: str
    report_title: str
    report_mode: str = "brief"
    summary: dict[str, Any] = Field(default_factory=dict)
    online_doc_url: str | None = None
    created_at: str | None = None


class ReportDeliveryRequest(BaseModel):
    delivery_type: Literal["robot_group", "online_document", "export_file"]
    platform: Literal["dingtalk", "feishu"]
    corp_id: str | None = None
    target: str


class ReportDeliveryResponse(BaseModel):
    delivery_id: str
    status: str
    error_message: str | None = None
