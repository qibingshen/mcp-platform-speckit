"""平台无关 Port 抽象（六边形架构 hexagonal ports）。"""
from .document_port import DocumentExportPort, DocumentPort
from .models import (
    DocumentCreateRequest,
    DocumentEditRequest,
    DocumentExportResult,
    DocumentInfo,
    DocumentInsertTableRequest,
    DocumentMoveRequest,
    DocumentPermissionRequest,
    PlatformUserRole,
    RobotMessageInbound,
    RobotMessageOutbound,
)
from .report_port import ReportPort
from .robot_port import RobotPort

__all__ = [
    "DocumentPort",
    "DocumentExportPort",
    "ReportPort",
    "RobotPort",
    "DocumentInfo",
    "DocumentCreateRequest",
    "DocumentEditRequest",
    "DocumentInsertTableRequest",
    "DocumentPermissionRequest",
    "DocumentMoveRequest",
    "DocumentExportResult",
    "RobotMessageOutbound",
    "RobotMessageInbound",
    "PlatformUserRole",
]
