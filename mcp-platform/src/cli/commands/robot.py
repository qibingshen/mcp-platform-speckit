"""机器人 CLI 业务命令。"""
from __future__ import annotations

from argparse import Namespace

from src.cli.commands.business import execute_business
from src.cli.context import CLIExecutionContext
from src.cli.output import CLIResult
from src.cli.registry import CLICommandDefinition


def execute(args: Namespace, context: CLIExecutionContext, command: CLICommandDefinition) -> CLIResult:
	return execute_business(args, context, command)
