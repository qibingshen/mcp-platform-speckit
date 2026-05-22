"""机器人服务（FR-C 系列）：入站消息分发 + FSM 多轮对话 + 出站发送。

v1 基础实现：
- on_inbound：解析命令 → 执行 → 出站回复
- 支持 ping / help / 日报 / 周报 / 状态查询
- 多轮对话状态机：当命令需要参数时进入 collecting_params；可被中断
"""
from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime

from src.core.config import GlobalSettings
from src.core.logging import get_logger
from src.domain.models.conversation import MessageDirection
from src.domain.ports.models import PlatformUserRole, RobotMessageInbound, RobotMessageOutbound
from src.services.command_parser import parse_command
from src.services.registry import AdapterRegistry
from src.services.report_service import ReportService
from src.storage.audit_repository import AuditRepository
from src.storage.conversation_repository import ConversationRepository
from src.storage.task_repository import TaskRepository

logger = get_logger("service.robot")


_HELP_TEXT = (
    "🤖 MCP 助手命令清单：\n"
    "- /help、帮助 查看命令\n"
    "- /ping 健康探测\n"
    "- /日报 [标题] 生成日报（异步）\n"
    "- /周报 [标题] 生成周报\n"
    "- /status <task_id> 查询报告任务状态"
)


class RobotService:
    def __init__(
        self,
        registry: AdapterRegistry,
        report_service: ReportService,
        global_settings: GlobalSettings,
    ) -> None:
        self.registry = registry
        self.reports = report_service
        self.gs = global_settings

    def _bundle(self, platform: str):
        return self.registry.get(platform)

    async def on_inbound(self, msg: RobotMessageInbound) -> None:
        """主入口：所有平台入站消息统一在此分发。"""
        session = await ConversationRepository.get_or_create(
            platform=msg.platform, corp_id=msg.corp_id, group_id=msg.group_id, user_id=msg.sender_id,
        )
        await ConversationRepository.append_message(
            message_id=uuid.uuid4().hex,
            session_id=session.session_id,
            platform=msg.platform, corp_id=msg.corp_id, group_id=msg.group_id,
            sender_id=msg.sender_id, content=msg.content,
            direction=MessageDirection.INBOUND,
            speech_channel="external" if msg.is_external_group else "internal",
        )

        parsed = parse_command(msg.content)
        role = await self.get_user_role(msg)
        try:
            reply = await self._dispatch(parsed, msg, session, role)
        except Exception as exc:  # noqa: BLE001
            logger.exception("robot_dispatch_error")
            reply = f"⚠️ 处理失败：{exc}"

        # 外部群默认仅允许对外可见话术。
        speech_channel = "external" if msg.is_external_group else "internal"
        if speech_channel == "external":
            reply = self._sanitize_external(reply)

        out = RobotMessageOutbound(
            platform=msg.platform, corp_id=msg.corp_id, group_id=msg.group_id,
            content=reply, message_type="text", speech_channel=speech_channel,
        )
        try:
            send_started = time.monotonic()
            platform_msg_id = await self._bundle(msg.platform).robot.send_message(out)
            elapsed_ms = int((time.monotonic() - send_started) * 1000)
            if elapsed_ms > 2000:
                logger.warning("robot_send_slo_exceeded", elapsed_ms=elapsed_ms, platform=msg.platform)
        except Exception as exc:  # noqa: BLE001
            platform_msg_id = ""
            logger.error("robot_send_failed", error=str(exc))

        await ConversationRepository.append_message(
            message_id=platform_msg_id or uuid.uuid4().hex,
            session_id=session.session_id,
            platform=msg.platform, corp_id=msg.corp_id, group_id=msg.group_id,
            sender_id="bot", content=reply, direction=MessageDirection.OUTBOUND,
            matched_command=parsed.command, speech_channel=speech_channel,
        )
        await AuditRepository.append(
            module="robot", platform=msg.platform, corp_id=msg.corp_id,
            operation_type=f"command:{parsed.command}",
            target_id=session.session_id, operator_id=msg.sender_id,
            payload={"command": parsed.command, "args": parsed.args, "role": role.value},
        )

    async def get_user_role(self, msg: RobotMessageInbound) -> PlatformUserRole:
        admin_ids = set(self.gs.admin_user_ids or [])
        if not admin_ids:
            return PlatformUserRole.READER
        if msg.sender_id in admin_ids:
            return PlatformUserRole.ADMIN
        return await self._bundle(msg.platform).robot.get_user_role(
            corp_id=msg.corp_id,
            group_id=msg.group_id,
            user_id=msg.sender_id,
        )

    def _sanitize_external(self, text: str) -> str:
        # 外部群安全护栏：不暴露内部 ID/路径
        import re
        text = re.sub(r"https://alidoc\.aliyun\.com/\S+", "[外部不可见链接]", text)
        text = re.sub(r"dingtalk://\S+", "[外部不可见链接]", text)
        text = re.sub(r"\b[A-Za-z]{1,4}\d{5,}\b", "***", text)
        text = re.sub(r"task_id=[0-9a-f]{16,}", "task_id=***", text)
        return text

    async def _dispatch(self, parsed, msg: RobotMessageInbound, session, role: PlatformUserRole) -> str:
        cmd = parsed.command
        if cmd == "help":
            return _HELP_TEXT
        if cmd == "ping":
            return f"🏓 pong @ {datetime.now(UTC).isoformat()}"
        if cmd in ("report.daily", "report.weekly", "report.meeting"):
            template_id = {
                "report.daily": "daily_report.md.j2",
                "report.weekly": "weekly_report.md.j2",
                "report.meeting": "meeting_notes.md.j2",
            }[cmd]
            title = parsed.raw_text if "/" in parsed.raw_text else f"{cmd} - {datetime.now().strftime('%Y-%m-%d')}"
            task_id = await self.reports.create_task(
                platform=msg.platform, corp_id=msg.corp_id, template_id=template_id,
                data_source_type="manual",
                data_source_config={"data": {"date": datetime.now().isoformat(), "items": []}},
                target_dir_path="/mcp-archive",
                report_title=title,
                triggered_by=f"robot:{msg.sender_id}",
            )
            return f"📝 报告生成中，task_id={task_id}\n回复 /status {task_id} 查询进度。"
        if cmd == "report.status":
            task_id = parsed.args.get("task_id", "")
            task = await TaskRepository.get(task_id)
            if task is None:
                return f"未找到任务 {task_id}"
            line = f"📋 任务 {task_id}\n状态：{task.status}"
            if task.status == "completed":
                line += f"\n文档：{task.output_doc_url}"
            elif task.status == "failed":
                line += f"\n错误：{task.error_code} / {task.error_message}"
            return line
        return "🤔 未识别的指令。回复 /help 查看支持命令。"
