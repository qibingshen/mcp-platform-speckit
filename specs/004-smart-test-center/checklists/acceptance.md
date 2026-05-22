# Acceptance Checklist: 智能测试中心

**Purpose**: 校验新增智能测试中心验收项是否在需求规格和技术方案中写清楚、可测量、可追踪，并确认原有业务功能验收保持不变。  
**Created**: 2026-05-21  
**Feature**: [spec.md](../spec.md)

**Note**: 本清单用于检查需求质量，不用于验证代码实现。每一项都关注需求、计划和契约是否完整、清晰、一致、可验收。

## 原有功能边界

- [ ] CHK001 原有双平台文档操作、办公报告生成、机器人对话、Swagger 在线文档服务、CLI 命令行工具的验收边界是否明确保持不变？ [Completeness, Spec §FR-001]
- [ ] CHK002 智能测试中心“不侵入原有业务、不影响 MCP、Swagger、CLI、双平台功能”的约束是否在规格和技术方案中均有可追踪描述？ [Consistency, Spec §FR-002, Plan §Constitution Check]
- [ ] CHK003 原有业务回归验收是否被明确纳入新增功能完成标准，而不仅是口头假设？ [Acceptance Criteria, Spec §SC-012, Plan §Testing Strategy]

## 测试类型选择

- [ ] CHK004 三种测试类型“接口测试、性能测试、页面自动化测试”是否在需求中被明确列为可选择项？ [Completeness, Spec §FR-003]
- [ ] CHK005 三种测试类型相互独立、可单独执行或组合执行的要求是否清晰定义？ [Clarity, Spec §Clarifications]
- [ ] CHK006 MCP、CLI、HTTP 契约是否都使用一致的测试类型表达方式，避免单入口只能选择一种、另一个入口可多选的冲突？ [Consistency, Contracts §mcp-tools/http-api/cli]

## Swagger 接口测试验收

- [ ] CHK007 Swagger/OpenAPI 地址输入、在线获取、解析失败降级和重试边界是否完整定义？ [Completeness, Spec §FR-006, Spec §Edge Cases]
- [ ] CHK008 “接口列表完整”的验收标准是否有可量化指标或最低覆盖率定义？ [Measurability, Spec §SC-002]
- [ ] CHK009 接口列表包含路径、请求方式、参数、请求体、响应结构和描述等字段的要求是否清晰？ [Clarity, Spec §FR-006, Data Model §ParsedEndpoint]
- [ ] CHK010 自动生成用例、异常参数测试、单接口测试和组合调用测试的需求边界是否分别定义？ [Completeness, Spec §FR-007, Spec §FR-009, Spec §FR-010]
- [ ] CHK011 大模型分析业务场景、字段含义、依赖关系、组合调用流程的要求是否可追踪到报告输出？ [Traceability, Spec §FR-009, Spec §FR-018]

## 性能测试验收

- [ ] CHK012 性能测试并发数、持续时间、请求总量、超时和重试配置是否都有明确需求来源？ [Completeness, Spec §FR-012, Spec §FR-004]
- [ ] CHK013 QPS、RT、TP90、成功率、错误率等核心指标是否被列为必须统计项？ [Completeness, Spec §FR-013]
- [ ] CHK014 响应时延、TP95、TP99、吞吐量等扩展指标与用户验收项之间的关系是否在规格或计划中说明？ [Consistency, Spec §FR-013, Plan §Technical Context]
- [ ] CHK015 性能指标是否要求可追溯到原始执行数据，避免报告只有 AI 总结而缺少可验证数据？ [Measurability, Spec §SC-004]
- [ ] CHK016 高并发或请求总量超过安全限制时的处理要求是否覆盖，尤其是不影响原有服务正常运行？ [Edge Case, Spec §Edge Cases, Plan §Constraints]

## 页面自动化验收

- [ ] CHK017 页面自动化测试的输入是否明确为“页面 URL + 简易测试需求”？ [Clarity, Spec §FR-015]
- [ ] CHK018 大模型自动生成完整测试场景的内容是否定义到步骤、动作、断言和失败判定粒度？ [Completeness, Spec §FR-016, Data Model §UIAutomationScenario]
- [ ] CHK019 自动执行点击、输入、跳转、表单、弹窗、断言、截图等页面行为的要求是否完整覆盖？ [Coverage, Spec §User Story 4, Spec §FR-017]
- [ ] CHK020 页面测试结果是否要求包含步骤结果、错误日志、加载性能和截图证据？ [Acceptance Criteria, Spec §FR-017, Spec §SC-005]
- [ ] CHK021 对验证码、登录态缺失、文件上传、第三方弹窗等受限页面场景是否有明确降级或人工补充说明？ [Edge Case, Spec §Edge Cases]

## 统一报告验收

- [ ] CHK022 自动生成完整测试报告的内容结构是否明确包含概述、场景、测试结果、统计、AI 分析、优化建议？ [Completeness, Spec §FR-018]
- [ ] CHK023 报告是否明确区分事实测试结果与 AI 推断建议？ [Clarity, Spec §FR-029]
- [ ] CHK024 精简版、完整版和自定义报告维度是否有清晰适用范围和最低内容要求？ [Completeness, Spec §FR-019, Spec §User Story 5]
- [ ] CHK025 报告生成时效是否有可测量验收标准？ [Measurability, Spec §SC-006]

## 投递与云文档验收

- [ ] CHK026 报告推送到钉钉、飞书群的目标配置、成功记录、失败原因和重试要求是否完整？ [Completeness, Spec §FR-020, Spec §SC-007]
- [ ] CHK027 报告保存为钉钉/飞书云文档的归档路径、文档 URL、任务关联是否有明确要求？ [Completeness, Spec §FR-021, Spec §SC-008]
- [ ] CHK028 推送和云文档归档是否明确复用现有机器人和文档能力，而不是新增绕过平台边界的实现？ [Consistency, Plan §Architecture Flow, Plan §Constitution Check]
- [ ] CHK029 当钉钉或飞书推送/归档失败时，本地报告保留和后续重试要求是否清晰？ [Recovery, Spec §FR-030, Spec §Edge Cases]

## CLI 与配置验收

- [ ] CHK030 CLI 命令执行测试的入口、参数、输出和 MCP Tool 映射是否有明确契约？ [Completeness, Spec §FR-022, Contracts §cli]
- [ ] CHK031 配置开关、测试环境、并发数、超时时间、重试次数、推送目标、保存文档开关是否全部进入任务配置要求？ [Completeness, Spec §FR-004]
- [ ] CHK032 MCP、CLI、HTTP 三种入口的配置语义和报告结果是否要求保持一致？ [Consistency, Spec §FR-022]
- [ ] CHK033 配置中大模型 APIKey、平台密钥、认证信息是否有脱敏和不落明文要求？ [Security, Plan §Constitution Check, Data Model §AIAnalysisLog]

## 历史与任务状态验收

- [ ] CHK034 测试日志、历史记录、任务状态、AI 分析日志和报告投递记录是否均有持久化需求？ [Completeness, Spec §FR-024]
- [ ] CHK035 历史查询维度是否覆盖测试类型、任务状态、目标地址、时间范围、报告名称和推送状态？ [Coverage, Spec §FR-025]
- [ ] CHK036 暂停、终止、重测和定时批量测试的状态变化与历史追踪要求是否可验收？ [Acceptance Criteria, Spec §FR-023, Spec §SC-010]

## Notes

- 本清单覆盖用户新增 11 条验收项，并保留“原有所有功能验收不变”的边界要求。
- 后续生成 tasks 时，应确保每个高优先级验收点至少映射到一个契约测试、集成测试或回归测试任务。
