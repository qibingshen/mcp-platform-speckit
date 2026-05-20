"""机器人 FSM 与命令注册模块。"""
from .state_machine import StateMachine, TransitionResult

__all__ = ["StateMachine", "TransitionResult"]
