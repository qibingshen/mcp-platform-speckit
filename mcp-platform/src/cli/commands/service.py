"""服务运维命令。"""
from __future__ import annotations

import subprocess
import sys
from argparse import Namespace

from src.cli.client import CLIClient
from src.cli.context import CLIExecutionContext
from src.cli.output import CLIResult
from src.cli.registry import CLICommandDefinition


def execute(args: Namespace, context: CLIExecutionContext, command: CLICommandDefinition) -> CLIResult:
    client = CLIClient(context)
    if command.name == "health":
        data = client.get("/health")
    elif command.name == "ready":
        data = client.get("/ready")
    elif command.name == "status":
        data = {
            "health": client.get("/health"),
            "ready": client.get("/ready"),
            "base_url": context.target.base_url,
        }
    elif command.name == "cleanup":
        data = client.post("/internal/cleanup", {"target": getattr(args, "target", "all")})
    elif command.name == "start":
        host = getattr(args, "host", "127.0.0.1")
        port = int(getattr(args, "port", 3000))
        process = subprocess.Popen(  # noqa: S603
            [sys.executable, "-m", "uvicorn", "src.main:create_app", "--factory", "--host", host, "--port", str(port)]
        )
        data = {"status": "starting", "pid": process.pid, "host": host, "port": port}
    else:
        data = {"status": "not_managed", "message": "当前 CLI 未发现受管进程，请通过部署平台停止或重启服务"}
    return CLIResult(True, command.path, command.operation_type, context.trace_id, data=data)
