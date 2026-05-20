from __future__ import annotations

import time

import pytest

from src.cli.main import build_parser
from src.cli.validators import validate_platform, validate_port


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    index = int(len(ordered) * 0.95) - 1
    return ordered[max(index, 0)]


def test_cli_parser_help_p95_under_300ms() -> None:
    timings: list[float] = []
    for _ in range(30):
        start = time.perf_counter()
        parser = build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["--help"])
        timings.append(time.perf_counter() - start)

    assert _p95(timings) <= 0.3


def test_cli_argument_validation_p95_under_300ms() -> None:
    timings: list[float] = []
    for _ in range(100):
        start = time.perf_counter()
        validate_platform("dingtalk")
        validate_port("8080")
        timings.append(time.perf_counter() - start)

    assert _p95(timings) <= 0.3
