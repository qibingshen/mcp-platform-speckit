"""单元测试：FSM 状态转换、轮次上限和确认超时。"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from src.fsm.state_machine import StateMachine


def test_session_id_formula():
    assert StateMachine.session_id("dingtalk", "g1", "u1") == "dingtalk:g1:u1"


def test_collecting_to_confirming():
    sm = StateMachine(max_turns=10, confirming_timeout_sec=180)
    result = sm.next_state(state="collecting_params", message="标题=日报", turns=1)
    assert result.state == "confirming"
    assert result.params["last_input"] == "标题=日报"


def test_turn_limit_resets():
    sm = StateMachine(max_turns=1, confirming_timeout_sec=180)
    result = sm.next_state(state="collecting_params", message="x", turns=1)
    assert result.state == "idle"
    assert result.reset


def test_confirming_timeout_resets():
    sm = StateMachine(max_turns=10, confirming_timeout_sec=180)
    result = sm.next_state(
        state="confirming",
        message="yes",
        turns=1,
        updated_at=datetime.now(UTC) - timedelta(seconds=181),
    )
    assert result.state == "idle"
    assert result.reset
