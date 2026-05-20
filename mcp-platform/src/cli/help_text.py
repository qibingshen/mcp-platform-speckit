"""CLI 中文帮助文本。"""

EPILOG = """
示例：
  mcp-platform service status --base-url http://127.0.0.1:3000
  mcp-platform document create --platform dingtalk --corp-id corpDemo --title 示例文档
  mcp-platform report generate --platform dingtalk --corp-id corpDemo --template-id daily --report-title 研发日报
  mcp-platform robot send --platform dingtalk --corp-id corpDemo --group-id group-001 --content 部署完成
  mcp-platform docs enable --config config/config.yaml --port 8080
"""

GROUP_DESCRIPTIONS = {
    "service": "服务运维命令",
    "config": "平台配置和环境变量命令",
    "document": "文档业务命令",
    "report": "报告业务命令",
    "robot": "机器人业务命令",
    "docs": "Swagger 文档服务管理命令",
    "diagnostics": "日志、连通性和权限自检命令",
}
