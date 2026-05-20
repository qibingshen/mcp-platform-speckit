# Feature Specification: 双平台办公 MCP 服务与 Swagger 在线文档

**Feature Branch**: `003-dual-platform-mcp-swagger`  
**Created**: 2026-05-20  
**Status**: Draft  
**Input**: User description: "严格遵循第一步项目宪法不做任何改动，基于宪法编写完整业务需求规格说明书，同时增补新增附属功能需求：双平台文档服务、智能报告生成、机器人对话、MCP 统一调用，以及 Swagger 在线文档附属能力。"

## Clarifications

### Session 2026-05-20

- Q: 双平台业务能力是否允许存在平台差异化调用逻辑或使用场景？ → A: 不允许；钉钉与飞书的文档、报告、机器人核心能力在上层调用逻辑和使用场景上必须完全对等，仅底层授权配置和平台开放接口适配存在差异。
- Q: 机器人闲聊对话和功能指令对话如何区分？ → A: 系统必须自动分流识别闲聊消息与功能指令消息，二者互不冲突；功能指令优先进入任务流程，普通闲聊进入话术/对话流程。
- Q: 报告生成是否包含在线编辑修改能力？ → A: 不包含；报告生成仅负责根据业务数据和模板自动渲染并写入指定平台文档，后续在线编辑不属于本功能范围。
- Q: 核心对外能力是否允许非 MCP 方式替代调用？ → A: 不允许；所有核心对外能力统一使用标准 MCP 协议调用格式，入参、出参、字段命名和异常返回全局一致。
- Q: Swagger 在线文档的最终边界是什么？ → A: Swagger 在线文档是独立辅助能力，仅用于接口查阅、联调对接和受控在线调试，不替代 MCP 调用方式；文档端口和路由可配置，开发环境可开启，生产环境可一键关闭，端口冲突不得影响核心 MCP 主服务。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 通过统一 MCP 调用双平台文档能力 (Priority: P1)

作为 MCP 客户端或企业内部系统调用方，我需要通过统一的 MCP 工具调用格式操作钉钉和飞书云文档，包括新建、写入、修改、目录归类、权限查询和文件导出，使上层调用方无需感知两家办公平台的接口差异；两个平台在上层能力、调用逻辑和使用场景上必须完全对等，仅底层授权配置和开放接口适配区分平台。

**Why this priority**: 双平台文档服务是本项目的核心入口能力，也是报告生成和机器人指令落地的基础。若该能力不可用，服务无法完成标准化办公平台中间件定位。

**Independent Test**: 在已配置钉钉和飞书企业凭证的环境中，分别通过同一 MCP 工具调用创建文档、写入内容、修改内容、归类目录、查询权限并导出文件；验证同一调用格式、同一字段命名、同一错误结构可在两个平台返回标准化结果。

**Acceptance Scenarios**:

1. **Given** 调用方提供合法鉴权凭证、目标平台标识和文档创建参数，**When** 发起新建文档 MCP 调用，**Then** 系统在指定平台创建文档并返回标准化文档标识、访问地址和操作结果。
2. **Given** 已存在目标文档且调用方拥有写入权限，**When** 发起内容写入或内容修改 MCP 调用，**Then** 系统将内容同步到目标平台文档，并返回成功状态和更新后的文档引用信息。
3. **Given** 已存在目标文档和目标目录，**When** 调用方发起目录归类请求，**Then** 系统将文档移动或归档到指定目录，并保留可追溯操作记录。
4. **Given** 调用方需要确认文档授权状态，**When** 发起权限查询请求，**Then** 系统返回标准化权限信息，包含可读、可写、可管理等必要授权结果。
5. **Given** 目标文档支持导出，**When** 调用方发起文件导出请求，**Then** 系统返回导出任务状态或可下载文件引用，并以统一结构表达成功、处理中或失败状态。

---

### User Story 2 - 自动生成并归档办公报告 (Priority: P2)

作为业务人员或自动化系统，我需要传入业务数据并选择报告类型，由服务基于内置模板自动排版生成日报、周报或项目进度报告，并自动存入指定钉钉或飞书文档位置，减少手工整理和格式调整成本；报告生成仅做自动渲染入库，不提供在线编辑修改能力。

**Why this priority**: 报告生成直接体现办公自动化价值，并复用双平台文档能力形成完整业务闭环。

**Independent Test**: 提供一组合法业务数据、报告类型和目标平台，发起报告生成调用；验证系统生成包含数据摘要、时间范围、明细内容和模板排版的报告，并存入指定平台文档。

**Acceptance Scenarios**:

1. **Given** 调用方提交日报数据和目标平台，**When** 发起报告生成请求，**Then** 系统生成日报文档并返回文档标识、访问地址、报告类型和生成状态。
2. **Given** 调用方提交周报数据并指定归档目录，**When** 报告生成完成，**Then** 系统将周报自动归档到目标平台指定目录。
3. **Given** 调用方提交项目进度数据，**When** 系统生成项目进度报告，**Then** 报告内容包含进度摘要、关键指标、风险事项和下一步计划。
4. **Given** 报告生成输入缺少必填业务数据，**When** 调用方提交请求，**Then** 系统拒绝生成空白报告并返回标准化参数错误。

---

### User Story 3 - 通过企业机器人完成消息交互和指令调用 (Priority: P3)

作为企业群成员，我需要在钉钉或飞书企业机器人中发送消息，与机器人进行日常闲聊、触发功能指令、接收主动推送，并在连续会话中补充参数，使文档和报告能力可以通过群聊自然调用；系统必须自动区分闲聊消息与功能指令消息，二者互不冲突。

**Why this priority**: 机器人交互是 MCP 能力面向办公用户的低门槛入口，可让非技术用户通过指令完成文档与报告操作。

**Independent Test**: 在钉钉和飞书机器人会话中分别发送闲聊消息、功能指令和多轮参数补充消息；验证系统能自动分流闲聊与指令、维护上下文、调用对应能力并返回清晰反馈。

**Acceptance Scenarios**:

1. **Given** 群成员发送普通闲聊消息，**When** 机器人收到消息，**Then** 系统返回符合当前群属性和话术规则的日常回复。
2. **Given** 群成员发送文档或报告相关功能指令，**When** 系统识别到有效指令，**Then** 机器人进入对应任务流程并提示所需参数。
3. **Given** 群成员发送的消息同时包含闲聊文本和可识别功能指令，**When** 系统进行意图识别，**Then** 功能指令流程优先处理，闲聊回复不得打断或污染任务上下文。
4. **Given** 用户在连续会话中补充缺失参数，**When** 参数满足任务要求，**Then** 系统执行对应 MCP 能力并将执行结果发送回群聊。
5. **Given** 管理员或系统触发主动通知，**When** 消息推送请求合法，**Then** 机器人向指定群或成员发送标准化通知内容。
6. **Given** 同一群内多个用户同时发起对话，**When** 系统处理消息，**Then** 不同用户或会话的上下文不会互相串扰。

---

### User Story 4 - 通过 Swagger 网页查看并调试接口 (Priority: P4)

作为外部系统集成方、测试人员或内部开发者，我需要在浏览器中访问内置 Swagger UI 在线接口文档，查看全部业务接口的路径、方法、描述、参数、响应、错误码和数据结构，并可在网页中直接发起接口请求实时查看结果；Swagger 仅用于接口查阅、联调对接和受控在线调试，不替代原有 MCP 调用方式。

**Why this priority**: Swagger 在线文档是独立辅助功能，提升集成效率和可测试性；它不是主体业务功能，不得改变原有 MCP 调用逻辑、双平台业务流程或服务主体运行。

**Independent Test**: 启动服务后访问配置的 Swagger 文档地址，验证页面可展示全部业务接口和全局错误码；使用有效凭证在页面内发起一次在线调试请求，确认返回结果与标准 MCP 调用一致。

**Acceptance Scenarios**:

1. **Given** Swagger 文档服务已开启，**When** 服务启动完成，**Then** 系统自动开放文档访问端口，调用方可通过任意主流浏览器访问网页接口文档页面。
2. **Given** 项目存在双平台文档、报告生成、机器人对话和 MCP 统一调用能力，**When** 调用方打开 Swagger 页面，**Then** 页面自动展示全部业务接口的接口名称、请求路径、请求方式和功能描述。
3. **Given** 接口存在入参、默认值、响应字段和错误码，**When** 调用方查看接口详情，**Then** 页面完整展示参数类型、是否必填、默认值、响应数据结构和全局错误码。
4. **Given** 调用方在 Swagger 页面提供合法鉴权信息和请求参数，**When** 发起在线调试，**Then** 系统执行与标准 MCP 调用一致的业务逻辑并实时展示返回结果。
5. **Given** 文档访问端口、访问路由或启停状态被配置修改，**When** 服务按新配置启动，**Then** Swagger 文档服务按配置生效，可规避本地端口占用冲突，且核心 MCP 服务行为不变。
6. **Given** 代码中的接口注解或契约定义发生变化，**When** 文档重新生成或服务重新启动，**Then** Swagger 页面同步展示最新接口内容，避免文档与代码不一致。
7. **Given** 生产环境关闭 Swagger 文档服务，**When** 服务启动，**Then** 文档页面不可访问，但双平台文档、报告生成、机器人对话和 MCP 调用能力继续正常运行。

### Edge Cases

- 当目标平台标识缺失、非法或当前未配置时，系统应拒绝请求并返回标准化平台参数错误。
- 当钉钉或飞书访问令牌过期时，系统应自动刷新令牌；刷新失败时返回可追踪的鉴权错误。
- 当平台开放接口限流、超时或临时不可用时，系统应返回明确失败原因，并避免重复执行有副作用操作。
- 当文档写入、目录归类或导出操作部分成功时，系统应清晰返回成功项、失败项和可重试信息。
- 当报告输入数据为空、字段不完整或类型不匹配时，系统不得生成误导性空白报告。
- 当机器人收到无法识别的指令或参数不足的指令时，系统应给出可理解的补充提示，不应静默丢弃。
- 当多个机器人会话并发进行时，系统应隔离上下文并防止消息串话。
- 当 Swagger 文档服务关闭时，任何文档页面和在线调试入口都应不可访问，核心业务仍可正常调用。
- 当 Swagger 在线调试触发写操作时，系统必须沿用既有鉴权、权限、日志和业务校验，不得提供绕过入口。
- 当 Swagger 文档端口被占用时，系统应记录清晰启动问题并关闭本次 Swagger 文档服务实例；核心 MCP 主服务必须继续启动或保持运行，运维人员可通过自定义文档端口解决冲突。
- 当消息意图既像闲聊又像功能指令时，系统应优先按功能指令处理，避免同时生成闲聊回复造成流程冲突。
- 当调用方尝试通过非 MCP 替代入口调用核心对外能力时，系统应拒绝或转化为标准 MCP 调用路径，保持全局协议一致性。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST expose all core capabilities through standardized MCP tool calls with consistent request structure, response structure, field naming, and error format.
- **FR-002**: System MUST support platform selection for DingTalk and Feishu without requiring upper-level callers to handle platform-specific interface differences; both platforms MUST provide equivalent upper-level capabilities, calling logic, usage scenarios, request fields, response fields, and error structures.
- **FR-003**: System MUST provide DingTalk and Feishu document creation capability, returning standardized document identifiers, access references, platform information, and operation status.
- **FR-004**: System MUST provide DingTalk and Feishu document content writing and content modification capabilities, including validation of target document existence and caller permission.
- **FR-005**: System MUST provide document directory classification or archive capability for both supported platforms.
- **FR-006**: System MUST provide document permission query capability for both supported platforms and normalize permission results into a consistent structure.
- **FR-007**: System MUST provide document export capability for both supported platforms, including clear status reporting for synchronous completion, asynchronous processing, or failure.
- **FR-008**: System MUST independently configure each platform's enterprise information, application credentials, access credentials, default document locations, and permission scope.
- **FR-009**: System MUST support automatic access token refresh and persistent token state so normal requests do not require manual token intervention.
- **FR-010**: System MUST generate daily reports, weekly reports, and project progress reports from caller-provided business data using predefined report templates; report generation MUST only render and store reports, and MUST NOT provide online report editing or rich-text editing capability.
- **FR-011**: System MUST store generated reports into the caller-selected DingTalk or Feishu document location and return standardized report generation results.
- **FR-012**: System MUST reject report generation requests when required business data is missing, invalid, or insufficient to produce a meaningful report.
- **FR-013**: System MUST support DingTalk and Feishu enterprise robot message receiving, including group message listening and sender context identification.
- **FR-014**: System MUST support robot daily conversation replies, function command recognition, active message pushing, and continuous contextual conversations; the system MUST automatically route casual chat and function-command conversations into separate flows so they do not conflict.
- **FR-015**: System MUST keep robot conversation context isolated by platform, group, user, and active task session.
- **FR-016**: System MUST route recognized robot function commands to the same standardized MCP capability layer used by direct MCP clients.
- **FR-017**: System MUST record traceable logs for all document operations, conversation interactions, and interface calls, including caller identity, target platform, operation type, result status, and correlation identifier.
- **FR-018**: System MUST support local debugging, background resident operation, and lightweight container deployment, with service health status observable by operators.
- **FR-019**: System MUST use an adapter-style platform separation model so platform differences are isolated below a unified calling layer, and future office platforms can be added without redesigning core business flows.
- **FR-020**: System MUST NOT provide a visual rich-text document editing interface; document and report operations are driven by interface calls and robot commands.
- **FR-021**: System MUST include a complete Swagger UI online interface documentation service as an auxiliary capability that runs independently from core business execution.
- **FR-022**: System MUST automatically open a configurable documentation access port after startup when Swagger documentation is enabled.
- **FR-023**: System MUST allow documentation access route and documentation port to be configured, and MUST support enabling the documentation service in development environments and disabling it in production environments.
- **FR-024**: System MUST automatically scan or aggregate all business-facing interfaces and generate OpenAPI-standard documentation covering interface name, request path, request method, and functional description.
- **FR-025**: Swagger documentation MUST display request parameters, parameter types, required flags, default values, response fields, response data structures, and global error codes.
- **FR-026**: Swagger documentation MUST support online request execution from the web page and display real-time call results.
- **FR-027**: Swagger online requests MUST follow the same authentication, authorization, MCP calling logic, validation, logging, and business rules as normal interface calls.
- **FR-028**: Swagger documentation MUST be generated from code annotations or code-owned interface definitions so documentation changes synchronize with code changes and do not require maintaining a separate manual interface copy.
- **FR-029**: Swagger documentation MUST NOT change existing MCP calling logic, replace MCP invocation, alter dual-platform business flows, modify platform adapter boundaries, or affect primary service runtime behavior.
- **FR-030**: System MUST provide standardized error responses for authentication failure, authorization failure, missing required fields, invalid platform selection, unsupported operation, downstream platform failure, rate limiting, and unexpected internal errors.
- **FR-031**: When the configured Swagger documentation port is unavailable, the system MUST record a clear startup or runtime diagnostic for the documentation service and keep the core MCP service available if its own runtime requirements are satisfied.

### Key Entities *(include if feature involves data)*

- **PlatformAccountConfig**: Represents one configured enterprise account for a supported office platform. Key attributes include platform, enterprise identifier, application identifier, credential references, default document location, permission scope, and token refresh status.
- **McpToolCall**: Represents a standardized capability invocation. Key attributes include tool name, caller identity, target platform, request arguments, validation status, execution result, and correlation identifier.
- **CloudDocument**: Represents a DingTalk or Feishu document managed by the service. Key attributes include platform, document identifier, title, directory location, permission summary, export status, and access reference.
- **ReportRequest**: Represents a request to generate an office report. Key attributes include report type, business data payload, reporting period, target platform, target directory, template selection, generation status, and resulting document reference.
- **RobotConversationSession**: Represents a continuous robot interaction. Key attributes include platform, group identifier, user identifier, active command, collected parameters, conversation state, last interaction time, and message history reference.
- **OperationAuditLog**: Represents traceable evidence for document operations, conversations, and interface calls. Key attributes include timestamp, caller, platform, operation type, request summary, result status, error code, and correlation identifier.
- **SwaggerDocsConfig**: Represents online documentation service configuration. Key attributes include enabled state, documentation port, access routes, environment policy, and documentation generation source.
- **SwaggerInterfaceDocument**: Represents an auto-generated interface documentation item. Key attributes include interface name, request path, request method, description, request schema, response schema, examples, error codes, and source definition reference.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A caller can create, update, classify, query permission for, and export documents on both DingTalk and Feishu through one standardized calling style without platform-specific caller logic.
- **SC-002**: At least one daily report, one weekly report, and one project progress report can be generated from valid business data and stored into the selected office platform document location.
- **SC-003**: Robot users can complete a document or report task through command recognition and contextual parameter collection in no more than 5 message turns for a normal complete request.
- **SC-004**: 100% of document operations, robot interactions, and interface calls produce traceable logs containing caller, platform, operation type, result status, and correlation identifier.
- **SC-005**: Invalid platform, missing required parameter, permission denial, and downstream platform failure each return standardized, machine-readable errors that can be tested consistently across both platforms.
- **SC-006**: Local debugging, background resident operation, and lightweight container deployment can each start the service and expose a healthy service status within 60 seconds in a correctly configured environment.
- **SC-007**: Adding a new office platform can be planned by implementing a new platform adapter and configuration profile without changing upper-level MCP tool contracts.
- **SC-008**: When Swagger documentation is enabled, a browser can load the configured documentation page within 5 seconds after service startup in a correctly configured environment.
- **SC-009**: Swagger documentation displays 100% of business-facing interfaces, including document, report, robot, and MCP unified calling capabilities, with request parameters, responses, and global error codes.
- **SC-010**: At least one authenticated Swagger online debug request returns the same standardized result shape as the equivalent normal MCP call.
- **SC-011**: When Swagger documentation is disabled, documentation routes are inaccessible while all core MCP business capabilities continue to operate normally.
- **SC-012**: After an interface definition changes in code, regenerated or restarted documentation reflects the change without manually editing a separate documentation source.
- **SC-013**: A mixed robot message containing both casual text and a valid function command is handled by the function-command flow without producing a conflicting casual-chat response.
- **SC-014**: If the configured Swagger documentation port is occupied while the MCP core service port is available, the core MCP service remains available and the documentation service failure is visible through logs or startup diagnostics.

## Assumptions

- The project constitution remains unchanged and is the highest-level constraint for this specification.
- DingTalk and Feishu are the first supported office platforms; later platforms should follow the same adapter boundary and unified MCP calling model.
- Callers are MCP clients, enterprise systems, developers, testers, or enterprise robot users with appropriate credentials and permissions.
- Platform enterprise information, application credentials, tokens, default document locations, and environment policies are supplied through deployment configuration rather than hard-coded values.
- Swagger online documentation is an auxiliary integration and testing tool, not a management console and not a replacement for MCP tool contracts.
- Swagger online debugging may execute real business operations when pointed at real platform credentials, so it must obey the same authentication, permission, logging, and validation rules as normal calls.
- Visual rich-text document editing is outside this feature scope; content changes are initiated through API calls, MCP tool calls, or robot commands.
- DingTalk and Feishu may require different low-level authorization, token refresh, API endpoint, payload conversion, or SDK handling, but those differences must remain inside platform adapters and configuration.
- Swagger online documentation can expose the same operation for debugging, but any real core business execution still resolves to the standard MCP contract and must not create an independent business API surface.
- The specification defines business requirements and acceptance outcomes only; concrete frameworks, libraries, storage engines, and deployment products are selected during planning.
