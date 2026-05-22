"""页面自动化测试引擎。"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from os import getenv
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class UIStepResult:
    sequence_no: int
    action: str
    status: str
    assertion: str | None = None
    duration_ms: int = 0
    screenshot_path: str | None = None
    error_message: str | None = None

    def model_dump(self) -> dict[str, Any]:
        return asdict(self)


class UIAutomationEngine:
    _DEFAULT_BROWSER_CHANNELS = ("chrome", "msedge")

    async def run(self, page_url: str, scenario_steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
        try:
            from playwright.async_api import async_playwright  # type: ignore
        except Exception:  # noqa: BLE001
            return [
                UIStepResult(
                    sequence_no=1,
                    action="runtime_check",
                    status="blocked",
                    error_message="Playwright 运行时未安装，无法执行页面自动化测试",
                ).model_dump()
            ]

        results: list[dict[str, Any]] = []
        async with async_playwright() as playwright:
            try:
                browser = await self._launch_browser(playwright)
            except Exception as exc:  # noqa: BLE001
                return [
                    UIStepResult(
                        sequence_no=1,
                        action="browser_launch",
                        status="blocked",
                        error_message=str(exc),
                    ).model_dump()
                ]
            page = await browser.new_page()
            try:
                started = time.monotonic()
                await page.goto(page_url, wait_until="domcontentloaded")
                results.append(
                    UIStepResult(1, "goto", "passed", duration_ms=int((time.monotonic() - started) * 1000)).model_dump()
                )
                for index, step in enumerate(scenario_steps, start=2):
                    results.append(await self._run_step(page, index, step))
            finally:
                await browser.close()
        return results

    async def _launch_browser(self, playwright):  # noqa: ANN001,ANN202
        errors: list[str] = []
        try:
            return await playwright.chromium.launch(headless=True)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"playwright chromium: {exc}")

        for channel in self._browser_channels():
            try:
                return await playwright.chromium.launch(headless=True, channel=channel)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"channel {channel}: {exc}")

        executable_path = self._browser_executable_path()
        if executable_path is not None:
            try:
                return await playwright.chromium.launch(headless=True, executable_path=str(executable_path))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"executable_path {executable_path}: {exc}")

        raise RuntimeError("无法启动 Playwright 浏览器；" + "；".join(errors))

    def _browser_channels(self) -> tuple[str, ...]:
        configured = getenv("UI_TEST_BROWSER_CHANNEL")
        if configured:
            return (configured,)
        return self._DEFAULT_BROWSER_CHANNELS

    def _browser_executable_path(self) -> Path | None:
        configured = getenv("UI_TEST_BROWSER_EXECUTABLE_PATH") or getenv("PLAYWRIGHT_BROWSER_EXECUTABLE_PATH")
        if not configured:
            return None

        path = Path(configured).expanduser()
        return path if path.exists() else None

    async def _run_step(self, page, index: int, step: dict[str, Any]) -> dict[str, Any]:
        started = time.monotonic()
        action = step.get("action", "assert")
        try:
            locator_text = step.get("locator") or step.get("text") or step.get("label")
            if action == "click" and locator_text:
                await page.get_by_text(locator_text).first.click(timeout=3000)
            elif action == "input" and locator_text:
                await page.get_by_label(locator_text).fill(str(step.get("value", "")), timeout=3000)
            elif action == "assert":
                expected = step.get("expected") or locator_text
                if expected:
                    await page.get_by_text(str(expected)).first.wait_for(timeout=3000)
            screenshot_path = step.get("screenshot_path")
            if screenshot_path:
                await page.screenshot(path=screenshot_path)
            return UIStepResult(
                index, action, "passed", step.get("expected"), int((time.monotonic() - started) * 1000), screenshot_path
            ).model_dump()
        except Exception as exc:  # noqa: BLE001
            return UIStepResult(
                index,
                action,
                "failed",
                step.get("expected"),
                int((time.monotonic() - started) * 1000),
                error_message=str(exc),
            ).model_dump()
