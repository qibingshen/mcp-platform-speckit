# AI 客户端连接示例

以下示例均调用标准 MCP 网关入口，业务执行仍由原 `/mcp/tools/call` 分发链路完成。

## IDE 助手

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:3000/mcp/tools/call `
  -ContentType 'application/json' `
  -Headers @{'X-AI-Client-ID'='generic_mcp_ide'; 'X-AI-Client-Type'='ide_assistant'; 'X-MCP-Version'='1.0.0'} `
  -Body '{"name":"test.get_task","arguments":{"task_id":"demo"}}'
```

## 本地 CLI Agent

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:3000/mcp/tools/call `
  -ContentType 'application/json' `
  -Headers @{'X-AI-Client-ID'='local_cli_agent'; 'X-AI-Client-Type'='local_cli'; 'Authorization'='Bearer replace-with-token'} `
  -Body '{"tool":"test.get_task","params":{"taskId":"demo"}}'
```

## 桌面 AI 客户端

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:3000/mcp/tools/call `
  -ContentType 'application/json' `
  -Headers @{'X-AI-Client-ID'='desktop_agent'; 'X-AI-Client-Type'='desktop_app'; 'X-Client-Signature'='replace-with-signature'} `
  -Body '{"params":{"name":"test.get_task","arguments":{"taskId":"demo"}}}'
```

## 网页端 AI Agent

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:3000/mcp/tools/call `
  -ContentType 'application/json' `
  -Headers @{'X-AI-Client-ID'='web_agent'; 'X-AI-Client-Type'='web_agent'} `
  -Body '{"tool":"test.get_task","input":{"taskId":"demo"}}'
```

## 自动化工程 Agent

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:3000/mcp/tools/call `
  -ContentType 'application/json' `
  -Headers @{'X-AI-Client-ID'='automation_agent'; 'X-AI-Client-Type'='automation_agent'} `
  -Body '{"task":{"tool":"test.get_task","input":{"taskId":"demo"}}}'
```
