"""CLI 执行上下文与目标服务定位。"""
from __future__ import annotations

import os
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class ServiceTarget:
    base_url: str = "http://127.0.0.1:3000"
    docs_base_url: str = "http://127.0.0.1:8080"
    source: str = "default"

    @property
    def health_url(self) -> str:
        return f"{self.base_url.rstrip('/')}/health"

    @property
    def ready_url(self) -> str:
        return f"{self.base_url.rstrip('/')}/ready"


@dataclass(slots=True)
class CLIExecutionContext:
    trace_id: str
    target: ServiceTarget
    config_path: Path
    output_mode: str = "human"
    log_level: str = "INFO"
    auth_headers: dict[str, str] = field(default_factory=dict)
    working_directory: Path = field(default_factory=Path.cwd)
    distribution_mode: str = "local"

    @classmethod
    def from_args(cls, args: Any) -> CLIExecutionContext:
        base_url = getattr(args, "base_url", None) or os.getenv("MCP_BASE_URL") or "http://127.0.0.1:3000"
        docs_base_url = getattr(args, "docs_base_url", None) or os.getenv("MCP_DOCS_BASE_URL") or "http://127.0.0.1:8080"
        config_path = Path(getattr(args, "config", None) or os.getenv("MCP_CONFIG_PATH") or "config/config.yaml")
        output_mode = "quiet" if getattr(args, "quiet", False) else getattr(args, "output", "human")
        headers: dict[str, str] = {"X-Trace-Id": getattr(args, "trace_id", None) or str(uuid.uuid4())}
        api_key = getattr(args, "api_key", None) or os.getenv("MCP_API_KEY")
        bearer = getattr(args, "bearer_token", None) or os.getenv("MCP_BEARER_TOKEN")
        if api_key:
            headers["X-API-Key"] = api_key
        if bearer:
            headers["Authorization"] = f"Bearer {bearer}"
        mode = "global" if Path.cwd().name != "mcp-platform" else "local"
        return cls(
            trace_id=headers["X-Trace-Id"],
            target=ServiceTarget(base_url=base_url, docs_base_url=docs_base_url, source="argument_or_env"),
            config_path=config_path,
            output_mode=output_mode,
            log_level=getattr(args, "log_level", "INFO"),
            auth_headers=headers,
            distribution_mode=mode,
        )
