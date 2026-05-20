# CLI 专项验收需求质量清单：双平台办公 MCP 服务、Swagger 在线文档与 CLI 命令行工具

**Purpose**: 验证新增 CLI 命令行工具专项验收要求是否完整、清晰、可度量，并确保原有功能验收、双平台兼容、异常容错和 Swagger 文档验收标准保持不变。
**Created**: 2026-05-20
**Feature**: [spec.md](../spec.md)

**Note**: 本清单由 `/speckit.checklist` 基于当前功能规格、技术方案、CLI/MCP/Swagger 对齐契约和用户新增验收要求生成；清单用于验证需求质量，不用于替代实现测试。2026-05-20 已复核并补强 `spec.md`、`plan.md` 和 `contracts/` 中的 CLI 命令契约、Swagger 配置生效语义、交互式配置指标、输出模式边界和性能口径。

## Requirement Completeness

- [X] CHK001 CLI 全部命令范围是否已按服务运维、配置、文档、报告、机器人、日志诊断和 Swagger 管理完整定义？ [Completeness, Spec §FR-015, Spec §FR-028, Spec §FR-044]
- [X] CHK002 CLI 帮助指令的中文展示内容是否覆盖命令列表、子命令、参数、示例、错误提示和下一步建议？ [Completeness, Spec §用户故事3, Spec §FR-027, Spec §SC-019]
- [X] CHK003 服务启停、重启、状态查看、健康检查和就绪检查类运维验收要求是否全部被规格覆盖？ [Completeness, Spec §FR-016, Plan §CLI Architecture]
- [X] CHK004 环境配置类命令是否同时覆盖钉钉、飞书、机器人参数、归档路径、数据库连接和全局环境参数？ [Completeness, Spec §FR-017]
- [X] CHK005 文档创建、内容写入、报告生成、消息推送等业务命令是否均明确要求映射到既有 MCP Tool 或服务内置接口？ [Completeness, Spec §FR-019, Spec §SC-016]
- [X] CHK006 Swagger 开关、端口、访问路径和 Try it out 配置是否均已有 CLI 管理验收要求？ [Completeness, Spec §FR-025, Spec §FR-045]
- [X] CHK007 CLI 日志查看、连通性检测、凭证状态和权限自检能力是否均有独立需求和验收依据？ [Completeness, Spec §FR-021, Spec §FR-022, Spec §FR-023, Spec §FR-024]
- [X] CHK008 本地调用、全局安装调用和独立分发调用三类使用方式是否均有验收要求覆盖？ [Completeness, Spec §FR-029, Spec §FR-030, Spec §FR-042]

## Requirement Clarity

- [X] CHK009 “终端可正常调用 CLI 全部命令”的“全部命令”是否被清晰限定为规格和命令契约中的命令组与子命令集合？ [Clarity, Spec §FR-015, Spec §FR-044, Plan §命令分组]
- [X] CHK010 “帮助指令展示完整无误”的完整性标准是否具备可判定内容项，而不是仅使用笼统描述？ [Clarity, Spec §FR-027, Spec §SC-019]
- [X] CHK011 服务启停和状态查看验收是否明确区分本地受管进程、远程服务状态、端口占用和健康检查失败等状态？ [Clarity, Spec §边界场景, Spec §FR-016]
- [X] CHK012 “业务命令执行结果与接口调用一致”是否明确比较输入语义、输出字段、错误码、trace 标识和审计记录？ [Clarity, Spec §用户故事4, Contract §输出对齐示例]
- [X] CHK013 “Swagger 修改端口配置并实时生效”的实时生效语义是否明确区分立即生效、需刷新状态和需重启服务三种情形？ [Ambiguity, Spec §FR-026, Spec §FR-045, Contract §Swagger 配置生效语义]
- [X] CHK014 “清晰终端提示”是否明确包含错误原因、受影响参数、退出状态、下一步建议和敏感信息脱敏要求？ [Clarity, Spec §SC-010, Spec §边界场景]
- [X] CHK015 “交互式配置流程流畅”的质量标准是否具备可衡量指标，例如步骤数量、必填项提示、冲突处理和取消语义？ [Measurability, Spec §FR-017, Spec §FR-018, Spec §FR-046, Spec §SC-022]
- [X] CHK016 “CLI 执行效率高、无多余冗余输出”的性能和输出标准是否以时间阈值、输出模式和静默模式行为清晰量化？ [Clarity, Spec §FR-047, Spec §FR-048, Spec §SC-023, Plan §Performance Goals]

## Requirement Consistency

- [X] CHK017 CLI 业务能力验收是否与原有 MCP Tool 发现、调用和统一协议验收保持一致，没有引入 CLI 专属业务入口？ [Consistency, Spec §FR-007, Spec §FR-020, Spec §FR-036]
- [X] CHK018 CLI 双平台配置和业务调用验收是否与钉钉、飞书上层语义一致性要求保持一致？ [Consistency, Spec §FR-002, Spec §FR-034]
- [X] CHK019 CLI Swagger 管理验收是否与生产环境禁用策略一致，没有要求 CLI 绕过生产策略强制打开 Swagger？ [Consistency, Spec §FR-012, Spec §FR-038, Spec §边界场景]
- [X] CHK020 CLI 权限不足提示验收是否与“不得新增独立权限体系”的约束一致？ [Consistency, Spec §FR-041, Spec §用户故事4]
- [X] CHK021 CLI 日志、审计和 trace 验收是否与 MCP 和 Swagger 调试操作的审计标准一致？ [Consistency, Spec §FR-009, Spec §SC-009]
- [X] CHK022 原有功能验收、双平台兼容、异常容错和 Swagger 文档验收是否明确标记为继续有效，而不是被 CLI 专项验收替代？ [Consistency, Spec §假设, Spec §FR-043]

## Acceptance Criteria Quality

- [X] CHK023 成功标准是否覆盖 CLI 全部命令可调用和帮助展示完整性，而不只覆盖少数代表性命令？ [Acceptance Criteria, Spec §SC-012, Spec §SC-013, Spec §SC-019, Spec §SC-020]
- [X] CHK024 成功标准是否以可度量方式覆盖服务运维、环境配置、业务调用、Swagger 管理和诊断类命令？ [Acceptance Criteria, Spec §SC-003, Spec §SC-004, Spec §SC-005, Spec §SC-020]
- [X] CHK025 成功标准是否定义 CLI 与 MCP/Swagger 一致性的通过阈值，并明确达到 100% 的范围边界？ [Acceptance Criteria, Spec §SC-008, Spec §SC-016]
- [X] CHK026 成功标准是否覆盖参数缺失、参数错误、权限不足、服务不可用和平台失败等失败类别？ [Acceptance Criteria, Spec §SC-010, Spec §SC-014]
- [X] CHK027 成功标准是否覆盖交互式配置和直接参数传参两种模式的同等配置结果？ [Acceptance Criteria, Spec §SC-015]
- [X] CHK028 成功标准是否覆盖静默执行模式下的退出状态、结构化诊断和无冗余输出要求？ [Acceptance Criteria, Spec §SC-017, Spec §SC-023]

## Scenario Coverage

- [X] CHK029 主流程验收场景是否覆盖终端帮助、配置初始化、服务状态、业务调用、Swagger 管理、日志诊断和连通性检测？ [Coverage, Spec §用户故事3]
- [X] CHK030 多入口一致性场景是否覆盖同一业务动作分别通过 CLI、MCP 和 Swagger 执行后的结果、权限和审计一致性？ [Coverage, Spec §用户故事4]
- [X] CHK031 双平台场景是否明确覆盖钉钉和飞书的配置录入、凭证状态、业务调用和平台失败提示？ [Coverage, Spec §FR-017, Spec §FR-022, Spec §SC-002]
- [X] CHK032 本地调用与全局调用场景是否覆盖配置定位、版本差异、目标服务定位和源码工程缺失场景？ [Coverage, Spec §FR-029, Spec §FR-030, Spec §边界场景]
- [X] CHK033 自动化脚本使用场景是否覆盖结构化输出、退出码、静默模式和失败诊断要求？ [Coverage, Spec §FR-032, Spec §FR-033, Contract §退出码建议]

## Edge Case Coverage

- [X] CHK034 参数缺失、参数格式错误、枚举非法和冲突参数场景是否均有需求级处理规则？ [Edge Case, Spec §FR-018, Spec §边界场景]
- [X] CHK035 配置文件只读、格式错误、并发修改和未初始化配置场景是否均有保护原配置和修复提示要求？ [Edge Case, Spec §边界场景]
- [X] CHK036 端口占用、未找到受管进程、服务不可用和文档服务不可达场景是否均有明确状态和失败提示要求？ [Edge Case, Spec §边界场景, Spec §SC-014]
- [X] CHK037 下游钉钉或飞书限流、超时、凭证不可用和权限失败场景是否要求 CLI 与 MCP 使用一致失败语义？ [Edge Case, Spec §边界场景, Spec §SC-010]
- [X] CHK038 敏感密钥通过交互式输入或直接参数输入时，规格是否定义日志、错误详情和终端输出中的脱敏要求？ [Edge Case, Spec §边界场景, Spec §FR-010]
- [X] CHK039 Swagger 被生产策略关闭时，CLI 的可用能力边界和禁止绕过策略要求是否已明确？ [Edge Case, Spec §FR-038, Spec §边界场景]

## Non-Functional Requirements

- [X] CHK040 CLI 性能验收是否覆盖帮助/参数校验、状态检查和业务调用额外开销的具体阈值？ [Non-Functional, Spec §FR-048, Plan §Performance Goals]
- [X] CHK041 CLI 输出体验是否明确区分人类可读、JSON 结构化和 quiet 静默三种模式？ [Non-Functional, Spec §FR-047, Contract §输出模式边界]
- [X] CHK042 CLI 可观测性要求是否覆盖 trace_id、日志级别、审计摘要和最近失败请求查询？ [Non-Functional, Spec §FR-021, Spec §FR-009]
- [X] CHK043 CLI 安全要求是否覆盖密钥保护、权限复用、生产 Swagger 策略和真实写操作风险提示？ [Non-Functional, Spec §FR-039, Spec §FR-041]
- [X] CHK044 CLI 分发可用性是否定义脱离源码工程后的最小可用命令集合和配置发现规则？ [Non-Functional, Spec §FR-042, Spec §SC-018]

## Dependencies & Assumptions

- [X] CHK045 CLI 验收是否明确依赖已有 MCP Tool 注册表、Swagger OpenAPI 生成逻辑和主服务 HTTP 接口，而不是新增业务源？ [Dependency, Contract §总体规则]
- [X] CHK046 双平台真实验收对合法钉钉、飞书企业应用和权限配置的依赖是否被记录，并提供 Mock 或沙箱替代说明？ [Dependency, Spec §假设]
- [X] CHK047 Swagger 实时配置验收是否记录配置写入、服务刷新和进程重启之间的依赖关系？ [Dependency, Spec §FR-045, Contract §Swagger 配置生效语义]
- [X] CHK048 全局调用验收是否记录 `project.scripts`、wheel 安装、显式 `--base-url` 和 `--config` 的依赖关系？ [Dependency, Plan §打包与调用]

## Ambiguities & Conflicts

- [X] CHK049 “实时生效”是否需要在规格中进一步定义为无需重启、自动重载、或仅配置立即写入后提示刷新？ [Ambiguity, Spec §FR-045, Contract §Swagger 配置生效语义]
- [X] CHK050 “CLI 全部命令”是否需要绑定到一份稳定命令契约清单，避免后续任务阶段新增或遗漏命令？ [Ambiguity, Spec §FR-044, Contract §业务命令映射, Contract §运维命令映射]
- [X] CHK051 “执行效率高”是否需要补充统一验收口径，例如 P95 阈值、网络超时策略和输出行数约束？ [Ambiguity, Spec §FR-048, Plan §Performance Goals]
- [X] CHK052 “无多余冗余输出”是否需要明确不同输出模式下允许出现的提示、警告、进度和错误信息边界？ [Ambiguity, Spec §FR-047, Contract §输出模式边界]

## Notes

- 本清单保留原有验收标准，不删除或替换 [requirements.md](requirements.md) 中已完成的规格质量检查。
- 本清单的条目用于检验验收要求是否写得完整、清晰、一致、可度量；实际 CLI 功能执行测试应在后续 `tasks.md` 和测试用例中展开。
