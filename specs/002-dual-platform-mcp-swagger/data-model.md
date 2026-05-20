# Data Model: 双平台办公 MCP 服务与 Swagger 在线文档

## PlatformAccountConfig

Represents one configured enterprise account for DingTalk or Feishu.

**Fields**:
- `platform`: `dingtalk | feishu`, required
- `enterprise_id`: DingTalk `corp_id` or Feishu app/tenant identifier, required
- `app_type`: `internal | isv`, required
- `credential_refs`: environment-backed secret references, required
- `default_space_id`: platform default document space, optional
- `archive_dir_path`: configured archive directory, required
- `permission_scope`: admin/operator/reader scope, optional
- `token_refresh_state`: current token cache state, generated at runtime

**Relationships**:
- Used by platform adapters and token cache.
- Referenced by document, report, and robot operations through target platform and enterprise identifier.

**Validation Rules**:
- No duplicate enterprise id within the same platform.
- Secrets must be supplied by environment or encrypted config, never hard-coded.
- Platform-specific authorization fields stay inside adapter config.

## McpToolCall

Represents a standardized MCP capability invocation.

**Fields**:
- `name`: MCP Tool name, required
- `arguments`: JSON object validated by the tool input schema, required
- `platform`: `dingtalk | feishu` for all platform-bound tools, required
- `caller_identity`: API key/bearer/client identity, required after auth
- `trace_id`: correlation id propagated across logs and responses
- `result`: normalized success payload, optional
- `error`: normalized error payload, optional

**Relationships**:
- Executed by `mcp_router` and business services.
- May originate from MCP clients, robot command flow, or Swagger Try it out proxy.

**Validation Rules**:
- Tool must exist in runtime registry.
- Required fields must match runtime `input_schema.required`.
- Unknown platform or disabled platform returns standardized platform error.

## CloudDocument

Represents a DingTalk or Feishu cloud document managed by the service.

**Fields**:
- `platform`: `dingtalk | feishu`, required
- `document_id`: platform document id, required
- `title`: document title, required
- `directory_path`: configured archive or target directory, optional
- `permission_summary`: normalized permission view, optional
- `export_status`: `pending | processing | succeeded | failed`, optional
- `access_url`: returned document URL/reference, optional

**Relationships**:
- Created or modified by document tools.
- Used as output target for generated reports.
- Logged in OperationAuditLog.

**Validation Rules**:
- Must be associated with one platform and enterprise config.
- Generated documents must use configured archive paths.

## ReportRequest

Represents a report generation request.

**Fields**:
- `report_type`: `daily | weekly | project_progress | template_id`, required
- `business_data`: structured input data, required
- `reporting_period`: date/time range, optional
- `target_platform`: `dingtalk | feishu`, required
- `target_directory`: document archive directory, optional
- `template_id`: template identifier, required
- `generation_status`: `pending | processing | succeeded | failed`, generated
- `result_document`: CloudDocument reference, optional

**Relationships**:
- Rendered by report service/template engine.
- Stored through document service/platform adapter.
- Progress can be broadcast through SSE.

**Validation Rules**:
- Empty or insufficient business data must be rejected.
- No online edit/update state is modeled; output is generated and stored.

## RobotConversationSession

Represents a continuous robot interaction.

**Fields**:
- `platform`: `dingtalk | feishu`, required
- `group_id`: group/chat id, optional
- `user_id`: sender id, required for user-scoped state
- `intent_type`: `casual_chat | function_command`, generated
- `active_command`: recognized command name, optional
- `collected_parameters`: task parameters, optional
- `conversation_state`: `idle | collecting | confirming | executing`, generated
- `last_interaction_at`: timestamp, generated

**Relationships**:
- Managed by robot service/FSM.
- Function commands invoke McpToolCall.
- Messages and state transitions are audited.

**Validation Rules**:
- Function command intent has priority over casual chat when both match.
- Sessions are isolated by platform, group, user, and active task.

## SwaggerDocsConfig

Represents online documentation service configuration.

**Fields**:
- `enabled`: boolean, default true in development
- `host`: bind host, default `0.0.0.0`
- `port`: integer, default `8080`
- `paths`: list of UI paths, default `["/swagger", "/docs"]`
- `openapi_path`: OpenAPI JSON path, default `/openapi.json`
- `try_it_out_enabled`: boolean, default true outside locked-down production
- `environment_policy`: `development_enabled | production_disabled | manual`, default `manual`
- `core_mcp_base_url`: base URL for core MCP service proxy, optional/default local

**Relationships**:
- Loaded from GlobalSettings/YAML/env.
- Controls docs app startup and route registration.

**Validation Rules**:
- Port must be between 1 and 65535.
- Paths must start with `/` and must not collide with `openapi_path`.
- Disabled config means no docs server is started.

## SwaggerInterfaceDocument

Represents one auto-generated OpenAPI operation or grouped MCP Tool documentation item.

**Fields**:
- `tool_name`: runtime MCP Tool name, required
- `group`: `document | report | robot | system`, generated
- `display_name`: human-readable interface name
- `request_method`: `POST` for MCP tool calls and Try it out proxy
- `request_path`: logical path shown in Swagger
- `description`: generated from runtime tool description and metadata
- `request_schema`: JSON Schema from runtime `input_schema`
- `response_schema`: normalized MCP success envelope schema
- `error_codes`: global error code references
- `examples`: request/response examples
- `source_hash`: hash of runtime schema + metadata for drift detection

**Relationships**:
- Derived from runtime `TOOLS` and docs metadata.
- Included in OpenApiDocument.

**Validation Rules**:
- Every runtime Tool must have exactly one SwaggerInterfaceDocument.
- Required fields must match runtime `input_schema.required`.

## OpenApiDocument

Represents the generated Swagger/OpenAPI document.

**Fields**:
- `openapi`: OpenAPI version string
- `info`: title, version, description
- `servers`: docs/core service server list
- `paths`: generated UI/debug paths and logical MCP tool operations
- `components.schemas`: shared MCP envelopes, tool schemas, error schemas
- `components.securitySchemes`: API Key/Bearer auth definitions
- `tags`: document/report/robot/mcp groups

**Relationships**:
- Served by docs app at configured `openapi_path`.
- Consumed by Swagger UI.

**Validation Rules**:
- Tool count must match runtime MCP Tool registry.
- Error enum must match GlobalErrorCode table.

## GlobalErrorCode

Represents a standardized machine-readable error.

**Fields**:
- `code`: stable error string, required
- `http_status`: HTTP status, required
- `message`: default human-readable description, required
- `retryable`: boolean, required
- `category`: `validation | auth | permission | platform | capacity | internal`, required

**Initial Codes**:
- `missing_required_field` (400)
- `invalid_platform` (400)
- `platform_disabled` (400)
- `unauthorized` (401)
- `permission_denied` (403)
- `resource_not_found` (404)
- `rate_limit_exceeded` (429)
- `platform_api_error` (502)
- `sse_capacity_exceeded` (503)
- `internal_error` (500)

## SwaggerTryItOutRequest

Represents a Swagger UI online debug request.

**Fields**:
- `name`: MCP Tool name, required
- `arguments`: tool arguments, required
- `authorization`: API Key/Bearer credential from request header, required for protected calls
- `trace_id`: optional incoming correlation id

**Relationships**:
- Converted into a standard MCP `/mcp/tools/call` request.
- Result is the standard MCP response payload.

**Validation Rules**:
- Must not bypass normal auth, permission, platform routing, validation, logging, or audit.
- Write operations are allowed only when the underlying MCP call authorizes them.
