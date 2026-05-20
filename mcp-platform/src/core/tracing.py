"""trace_id 请求上下文传播。"""
from __future__ import annotations

import uuid
from contextvars import ContextVar

import structlog

_trace_id_ctx: ContextVar[str | None] = ContextVar("trace_id", default=None)


def new_trace_id() -> str:
    return uuid.uuid4().hex


def set_trace_id(trace_id: str) -> None:
    _trace_id_ctx.set(trace_id)
    structlog.contextvars.bind_contextvars(trace_id=trace_id)


def get_trace_id() -> str | None:
    return _trace_id_ctx.get()


def clear_trace_id() -> None:
    _trace_id_ctx.set(None)
    structlog.contextvars.unbind_contextvars("trace_id")
