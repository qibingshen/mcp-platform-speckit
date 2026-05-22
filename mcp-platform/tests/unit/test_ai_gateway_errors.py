"""AI 网关统一错误测试。"""

from __future__ import annotations

from src.services.ai_gateway.errors import AIGatewayError, gateway_error_response


def test_gateway_error_response_is_sanitized() -> None:
    error = AIGatewayError(
        code="permission_denied",
        message="客户端无权调用该能力",
        http_status=403,
        details={"capability": "robot.send", "token": "secret-token"},
    )

    payload = gateway_error_response(error, trace_id="trace-1")

    assert payload["error"]["code"] == "permission_denied"
    assert payload["traceId"] == "trace-1"
    assert "token" not in payload["error"]["details"]
