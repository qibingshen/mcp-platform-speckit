"""统一配置模型 + YAML 加载 + 环境变量覆盖 + 启动校验（FR-G009）。"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator

from src.domain.schemas.ai_gateway import AIGatewayConfig


# -------------------------- 钉钉配置 --------------------------
class DingTalkConfig(BaseModel):
    """单个钉钉企业配置项。"""

    model_config = ConfigDict(extra="forbid")

    app_type: Literal["internal", "isv"] = "internal"
    corp_id: str
    app_key: str
    app_secret: SecretStr
    agent_id: str | None = None
    default_space_id: str | None = None
    default_workspace_id: str | None = None
    default_root_node_id: str | None = None
    default_operator_id: str | None = None
    default_operator_union_id: str | None = None
    archive_dir_path: str = "/mcp-archive"
    robot_webhook_token: SecretStr | None = None
    # ISV 模式额外字段
    suite_key: str | None = None
    suite_secret: SecretStr | None = None

    @model_validator(mode="after")
    def _check_isv_fields(self) -> DingTalkConfig:
        if self.app_type == "isv":
            missing = [k for k in ("suite_key", "suite_secret") if not getattr(self, k)]
            if missing:
                raise ValueError(f"DingTalk ISV 模式缺失字段：{missing}")
        return self


# -------------------------- 飞书配置 --------------------------
class FeishuConfig(BaseModel):
    """单个飞书企业配置项。"""

    model_config = ConfigDict(extra="forbid")

    feishu_app_type: Literal["internal", "isv"] = "internal"
    feishu_app_id: str
    feishu_app_secret: SecretStr
    feishu_verification_token: SecretStr
    feishu_encrypt_key: SecretStr | None = None
    feishu_default_space_id: str | None = None
    feishu_archive_dir_path: str = "/mcp-archive"
    feishu_bot_app_id: str | None = None
    feishu_suite_key: str | None = None
    feishu_suite_secret: SecretStr | None = None

    @model_validator(mode="after")
    def _check_isv_fields(self) -> FeishuConfig:
        if self.feishu_app_type == "isv":
            missing = [k for k in ("feishu_suite_key", "feishu_suite_secret") if not getattr(self, k)]
            if missing:
                raise ValueError(f"Feishu ISV 模式缺失字段：{missing}")
        return self


# -------------------------- 全局运行时配置 --------------------------
class GlobalSettings(BaseModel):
    """spec.md 全局运行时配置项。"""

    model_config = ConfigDict(extra="forbid")

    log_level: Literal["DEBUG", "INFO", "WARN", "WARNING", "ERROR"] = "INFO"
    audit_log_retention_days: int = Field(default=180, ge=1)
    conversation_retention_days: int = Field(default=90, ge=1)
    report_async_timeout_sec: int = Field(default=60, ge=1)
    pagination_row_limit: int = Field(default=200, ge=1)
    null_placeholder: str = "-"
    api_retry_max: int = Field(default=3, ge=0)
    api_retry_base_delay_ms: int = Field(default=200, ge=0)
    export_size_limit_mb: int = Field(default=20, ge=1)
    max_conversation_turns: int = Field(default=10, ge=1)
    confirming_timeout_sec: int = Field(default=180, ge=1)
    sse_max_connections: int = Field(default=50, ge=1)
    graceful_shutdown_timeout_sec: int = Field(default=30, ge=1)
    data_cleanup_enabled: bool = True
    data_cleanup_cron: str = "0 3 * * *"
    llm_fallback_enabled: bool = False
    llm_provider: Literal["openai_compatible", "anthropic"] = "openai_compatible"
    llm_api_url: str = ""
    llm_api_key: SecretStr | None = None
    llm_model: str = "default"
    admin_user_ids: list[str] = Field(default_factory=list)
    swagger_docs_enabled: bool = False
    swagger_docs_host: str = "127.0.0.1"
    swagger_docs_port: int = Field(default=8080, ge=1, le=65535)
    swagger_docs_paths: list[str] = Field(default_factory=lambda: ["/swagger", "/docs"])
    swagger_docs_openapi_path: str = "/openapi.json"
    swagger_docs_try_it_out_enabled: bool = True
    swagger_docs_environment_policy: Literal["manual", "development", "production"] = "manual"
    core_mcp_base_url: str = "http://127.0.0.1:3000"

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_level(cls, v: str) -> str:
        if isinstance(v, str) and v.upper() == "WARN":
            return "WARNING"
        return v.upper() if isinstance(v, str) else v

    @field_validator("swagger_docs_paths")
    @classmethod
    def _check_swagger_paths(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("swagger_docs_paths must not be empty")
        invalid = [path for path in value if not path.startswith("/")]
        if invalid:
            raise ValueError(f"Swagger docs paths must start with '/': {invalid}")
        return value

    @field_validator("swagger_docs_openapi_path")
    @classmethod
    def _check_openapi_path(cls, value: str) -> str:
        if not value.startswith("/"):
            raise ValueError("swagger_docs_openapi_path must start with '/'")
        return value

    @property
    def swagger_docs_effective_enabled(self) -> bool:
        if self.swagger_docs_environment_policy == "production":
            return False
        return self.swagger_docs_enabled


# -------------------------- 顶层聚合 --------------------------
class ArchiveConfig(BaseModel):
    """归档输出统一配置（archive.yml）。"""

    model_config = ConfigDict(extra="allow")
    dingtalk_archive_dir: str = "/mcp-archive/dingtalk"
    feishu_archive_dir: str = "/mcp-archive/feishu"
    subdirs: dict[str, str] = Field(default_factory=dict)


class AppConfig(BaseModel):
    """顶层应用配置。"""

    model_config = ConfigDict(extra="forbid")

    dingtalk: list[DingTalkConfig] = Field(default_factory=list)
    feishu: list[FeishuConfig] = Field(default_factory=list)
    global_settings: GlobalSettings = Field(default_factory=GlobalSettings)
    archive: ArchiveConfig = Field(default_factory=ArchiveConfig)
    ai_clients: AIGatewayConfig = Field(default_factory=AIGatewayConfig)

    @model_validator(mode="after")
    def _check_duplicate_corp_ids(self) -> AppConfig:
        seen_ding: set[str] = set()
        for c in self.dingtalk:
            if c.corp_id in seen_ding:
                raise ValueError(f"重复的 DingTalk corp_id：{c.corp_id}")
            seen_ding.add(c.corp_id)
        seen_feishu: set[str] = set()
        for c in self.feishu:
            if c.feishu_app_id in seen_feishu:
                raise ValueError(f"重复的 Feishu app_id：{c.feishu_app_id}")
            seen_feishu.add(c.feishu_app_id)
        return self

    # 运行时索引
    def dingtalk_by_corp(self, corp_id: str) -> DingTalkConfig | None:
        return next((c for c in self.dingtalk if c.corp_id == corp_id), None)

    def feishu_by_app(self, app_id: str) -> FeishuConfig | None:
        return next((c for c in self.feishu if c.feishu_app_id == app_id), None)

    @property
    def has_dingtalk(self) -> bool:
        return len(self.dingtalk) > 0

    @property
    def has_feishu(self) -> bool:
        return len(self.feishu) > 0

    @property
    def active_platforms(self) -> list[str]:
        names = []
        if self.has_dingtalk:
            names.append("dingtalk")
        if self.has_feishu:
            names.append("feishu")
        return names


# -------------------------- 加载与校验 --------------------------
_ENV_PATTERN = re.compile(r"\$\{([A-Z_][A-Z0-9_]*)\}")


def _interpolate_env(value: Any) -> Any:
    """递归将 ${ENV_NAME} 占位符替换为环境变量值。"""
    if isinstance(value, str):
        def _sub(m: re.Match[str]) -> str:
            env_name = m.group(1)
            return os.environ.get(env_name, "")
        return _ENV_PATTERN.sub(_sub, value)
    if isinstance(value, dict):
        return {k: _interpolate_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_interpolate_env(v) for v in value]
    return value


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"配置文件根必须为 mapping：{path}")
    return data


def load_archive_config(archive_path: str | Path | None = None) -> ArchiveConfig:
    """加载独立归档配置文件，供启动配置合并与单测复用。"""
    archive_path = Path(archive_path or os.getenv("MCP_ARCHIVE_CONFIG_PATH", "config/archive.yml"))
    data = _interpolate_env(_load_yaml(archive_path))
    return ArchiveConfig.model_validate(data)


def load_ai_gateway_config(ai_config_path: str | Path | None = None) -> AIGatewayConfig:
    """加载通用 AI 客户端接入配置。"""
    ai_config_path = Path(ai_config_path or os.getenv("AI_GATEWAY_CONFIG_PATH", "config/ai-clients.example.yaml"))
    data = _interpolate_env(_load_yaml(ai_config_path))
    return AIGatewayConfig.model_validate(data)


def load_config(
    config_path: str | Path | None = None,
    archive_path: str | Path | None = None,
) -> AppConfig:
    """加载主配置 + 归档配置；缺失必填字段以非零退出码退出（FR-G009）。"""
    config_path = Path(config_path or os.getenv("MCP_CONFIG_PATH", "config/config.yaml"))
    archive_path = Path(archive_path or os.getenv("MCP_ARCHIVE_CONFIG_PATH", "config/archive.yml"))

    try:
        main = _interpolate_env(_load_yaml(config_path))
        archive = load_archive_config(archive_path)
        main["archive"] = archive.model_dump()
        _apply_env_overrides(main)
        cfg = AppConfig.model_validate(main)
    except Exception as exc:  # noqa: BLE001
        _print_startup_error(str(exc))
        sys.exit(2)

    if not cfg.has_dingtalk and not cfg.has_feishu:
        _print_startup_error("至少需要一个 DingTalk 或 Feishu 企业配置")
        sys.exit(2)

    return cfg


def _env_bool(name: str) -> bool | None:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return None
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _apply_env_overrides(main: dict[str, Any]) -> None:
    settings = main.setdefault("global_settings", {})
    if not isinstance(settings, dict):
        return
    bool_value = _env_bool("LLM_FALLBACK_ENABLED")
    if bool_value is not None:
        settings["llm_fallback_enabled"] = bool_value
    for env_name, field_name in {
        "LLM_PROVIDER": "llm_provider",
        "LLM_API_URL": "llm_api_url",
        "LLM_API_KEY": "llm_api_key",
        "LLM_MODEL": "llm_model",
    }.items():
        value = os.environ.get(env_name)
        if value not in {None, ""}:
            settings[field_name] = value


def _print_startup_error(message: str, missing_fields: list[str] | None = None) -> None:
    import json
    payload = {"startup_error": "missing_config", "message": message}
    if missing_fields:
        payload["missing_fields"] = missing_fields
    print(json.dumps(payload, ensure_ascii=False), file=sys.stderr)  # noqa: T201
