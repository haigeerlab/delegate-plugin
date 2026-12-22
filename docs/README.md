# 文档索引

简体中文 | [English](en/README.md)

delegate 的默认文档语言为简体中文。英文对应页覆盖当前维护的使用、设计、技术规格、贡献与版本说明；同一插件共用相同命令和实现，运行时提示仍以中文为主。

## 按阅读目标选择

- 首次使用：阅读 [README](../README.md) 的前置条件与快速开始，再用 `/delegate:doctor` 检查本地基础条件。
- 日常使用与排障：见 [用户与排障手册](user-guide.md)（命令行速查见 [README](../README.md)）；会话内可用 `/delegate:help`。
- 理解设计：先读 [设计与边界](../DESIGN.md)，再看 [能力图](../spec/CAPABILITY-MAP.md)。
- 开发与审查：先读模块规格和[贡献指南](../CONTRIBUTING.md)，从仓库根运行免费验证。[Claude 审查合同](../spec/claude-review.md)包含v0.5.0 双后端、review/run 接口与快捷范围预览；两方向普通真实审查均有成功记录，菜单实际执行已核对；主动模型越界、认证刷新与自然异常 helper 仍未验证。
- 升级：读 [v0.22.2 版本说明](releases/v0.22.2.md)；从 v0.4.0 升级还需读 [v0.5.0](releases/v0.5.0.md) 的命令迁移；后续变化看 [未发布记录](releases/unreleased.md)。

## 当前维护的双语文档

| 内容 | 简体中文 | English |
|---|---|---|
| 安装与快速开始 | [README](../README.md) | [README](../README.en.md) |
| 用户与排障手册 | [用户手册](user-guide.md) | [User guide](en/user-guide.md) |
| 文档索引 | 本页 | [Documentation index](en/README.md) |
| 贡献与验证 | [贡献指南](../CONTRIBUTING.md) | [Contributing](../CONTRIBUTING.en.md) |
| 安全问题报告 | [安全政策](../SECURITY.md) | [Security policy](../SECURITY.en.md) |
| 设计与边界 | [设计](../DESIGN.md) | [Design](en/DESIGN.md) |
| 模块职责 | [能力图](../spec/CAPABILITY-MAP.md) | [Capability map](en/capability-map.md) |
| 执行合同 | [通道规格](../spec/channel.md) | [Channel specification](en/SPEC-channel.md) |
| 探测与缓存 | [探测规格](../spec/detection.md) | [Detection specification](en/SPEC-detection.md) |
| 路由与行为评估 | [路由规格](../spec/routing.md) | [Routing specification](en/SPEC-routing.md) |
| Claude 审查 | [审查规格](../spec/claude-review.md) | [Review specification](en/SPEC-claude-review.md) |
| 对外接口 | [接口规格](../spec/integration-interface.md) | [Interface specification](en/SPEC-integration-interface.md) |
| 可续跑委托 | [续跑规格](../spec/run-resume.md) | [Run-resume specification](en/SPEC-run-resume.md) |
| run 超时 | [超时规格](../spec/run-timeout.md) | [Run-timeout specification](en/SPEC-run-timeout.md) |
| 写模式信任 | [信任规格](../spec/write-trust.md) | [Write-trust specification](en/SPEC-write-trust.md) |
| 结果文件 | [结果文件规格](../spec/run-result.md) | [Run-result specification](en/SPEC-run-result.md) |
| 接着派任务 | [续接规格](../spec/run-continue.md) | [Run-continue specification](en/SPEC-run-continue.md) |
| 长任务 | [长任务规格](../spec/run-longrun.md) | [Run-longrun specification](en/SPEC-run-longrun.md) |
| 写入授权（`--check` 已于 v0.21.0 退役） | [检查与授权规格](../spec/run-check.md) | [Run-check specification](en/SPEC-run-check.md) |
| 规则片段 | [规则片段规格](../spec/run-rules.md) | [Run-rules specification](en/SPEC-run-rules.md) |
| 补丁指纹 | [补丁指纹规格](../spec/review-fingerprint.md) | [Review-fingerprint specification](en/SPEC-review-fingerprint.md) |
| 发现严重程度 | [发现严重程度规格](../spec/review-severity.md) | [Review-severity specification](en/SPEC-review-severity.md) |
| 复审对照 | [复审对照规格](../spec/review-recheck.md) | [Review-recheck specification](en/SPEC-review-recheck.md) |
| 快照复审 | [快照复审规格](../spec/review-snapshot-recheck.md) | [Review-snapshot-recheck specification](en/SPEC-review-snapshot-recheck.md) |
| 技术方案审查判据 | [方案判据规格](../spec/design-review-criteria.md) | [Design-review-criteria specification](en/SPEC-design-review-criteria.md) |
| 第二审查者选择 | [第二审查者规格](../spec/reviewer-selection.md) | [Reviewer-selection specification](en/SPEC-reviewer-selection.md) |
| 默认模型配置 | [默认模型规格](../spec/default-model.md) | [Default-model specification](en/SPEC-default-model.md) |
| 发版准备（即将退役，改由 `autopilot solo-release`） | [发版准备规格](../spec/release-prepare.md) | [Release-prepare specification](en/SPEC-release-prepare.md) |
| 验证提速 | [验证提速规格](../spec/validate-speed.md) | [Validate-speed specification](en/SPEC-validate-speed.md) |
| AGY 后端 | [AGY 后端规格](../spec/agy-backend.md) | [AGY backend specification](en/SPEC-agy-backend.md) |
| 已决取舍透传 | [已决取舍规格](../spec/review-decisions.md) | [Review-decisions specification](en/SPEC-review-decisions.md) |
| 当前发行 | [v0.22.2](releases/v0.22.2.md) | [v0.22.2](en/releases/v0.22.2.md) |
| 后续变化 | [未发布记录](releases/unreleased.md) | [Unreleased](en/releases/unreleased.md) |
| 旧版发行记录 | [v0.22.1](releases/v0.22.1.md)、[v0.22.0](releases/v0.22.0.md)、[v0.21.2](releases/v0.21.2.md)、[v0.21.1](releases/v0.21.1.md)、[v0.21.0](releases/v0.21.0.md)、[v0.20.0](releases/v0.20.0.md)、[v0.19.0](releases/v0.19.0.md)、[v0.18.0](releases/v0.18.0.md)、[v0.17.0](releases/v0.17.0.md)、[v0.16.0](releases/v0.16.0.md)、[v0.15.0](releases/v0.15.0.md)、[v0.14.0](releases/v0.14.0.md)、[v0.13.2](releases/v0.13.2.md)、[v0.13.1](releases/v0.13.1.md)、[v0.13.0](releases/v0.13.0.md)、[v0.12.6](releases/v0.12.6.md)、[v0.12.5](releases/v0.12.5.md)、[v0.12.4](releases/v0.12.4.md)、[v0.12.3](releases/v0.12.3.md)、[v0.12.2](releases/v0.12.2.md)、[v0.12.1](releases/v0.12.1.md)、[v0.12.0](releases/v0.12.0.md)、[v0.11.0](releases/v0.11.0.md)、[v0.10.0](releases/v0.10.0.md)、[v0.9.0](releases/v0.9.0.md)、[v0.8.6](releases/v0.8.6.md)、[v0.8.5](releases/v0.8.5.md)、[v0.8.4](releases/v0.8.4.md)、[v0.8.3](releases/v0.8.3.md)、[v0.8.2](releases/v0.8.2.md)、[v0.8.1](releases/v0.8.1.md)、[v0.8.0](releases/v0.8.0.md)、[v0.7.1](releases/v0.7.1.md)、[v0.7.0](releases/v0.7.0.md)、[v0.6.0](releases/v0.6.0.md)、[v0.5.3](releases/v0.5.3.md)、[v0.5.2](releases/v0.5.2.md)、[v0.5.1](releases/v0.5.1.md)、[v0.5.0](releases/v0.5.0.md)、[v0.4.0](releases/v0.4.0.md)、[v0.3.1（历史）](releases/v0.3.1.md) | [v0.22.1](en/releases/v0.22.1.md), [v0.22.0](en/releases/v0.22.0.md), [v0.21.2](en/releases/v0.21.2.md), [v0.21.1](en/releases/v0.21.1.md), [v0.21.0](en/releases/v0.21.0.md), [v0.20.0](en/releases/v0.20.0.md), [v0.19.0](en/releases/v0.19.0.md), [v0.18.0](en/releases/v0.18.0.md), [v0.17.0](en/releases/v0.17.0.md), [v0.16.0](en/releases/v0.16.0.md), [v0.15.0](en/releases/v0.15.0.md), [v0.14.0](en/releases/v0.14.0.md), [v0.13.2](en/releases/v0.13.2.md), [v0.13.1](en/releases/v0.13.1.md), [v0.13.0](en/releases/v0.13.0.md), [v0.12.6](en/releases/v0.12.6.md), [v0.12.5](en/releases/v0.12.5.md), [v0.12.4](en/releases/v0.12.4.md), [v0.12.3](en/releases/v0.12.3.md), [v0.12.2](en/releases/v0.12.2.md), [v0.12.1](en/releases/v0.12.1.md), [v0.12.0](en/releases/v0.12.0.md), [v0.11.0](en/releases/v0.11.0.md), [v0.10.0](en/releases/v0.10.0.md), [v0.9.0](en/releases/v0.9.0.md), [v0.8.6](en/releases/v0.8.6.md), [v0.8.5](en/releases/v0.8.5.md), [v0.8.4](en/releases/v0.8.4.md), [v0.8.3](en/releases/v0.8.3.md), [v0.8.2](en/releases/v0.8.2.md), [v0.8.1](en/releases/v0.8.1.md), [v0.8.0](en/releases/v0.8.0.md), [v0.7.1](en/releases/v0.7.1.md), [v0.7.0](en/releases/v0.7.0.md), [v0.6.0](en/releases/v0.6.0.md), [v0.5.3](en/releases/v0.5.3.md), [v0.5.2](en/releases/v0.5.2.md), [v0.5.1](en/releases/v0.5.1.md), [v0.5.0](en/releases/v0.5.0.md), [v0.4.0](en/releases/v0.4.0.md), [v0.3.1 (historical)](en/releases/v0.3.1.md) |

安装和日常使用以 README 为入口；精确的实现与测试合同以当前 `spec/<id>.md` 为准。英文版与中文版应同步维护；发现差异时请提交问题，以当前实现和验证结果核对后同时修正。

项目源码和随附文档采用 [MIT 许可证](../LICENSE)。中文摘要见 [README 的许可章节](../README.md#许可)，英文标准全文以 LICENSE 为准。

## 源码入口

本仓库同时包含 marketplace 和插件源码：

```text
.claude-plugin/marketplace.json       marketplace 清单
plugins/delegate/
  .claude-plugin/plugin.json         Claude Code 插件清单
  .codex-plugin/plugin.json          Codex 插件清单
  .antigravity-plugin/plugin.json    Antigravity（AGY）原生插件清单
  interface.json                     对外接口版本与能力声明
  README.md                         插件目录说明，随安装缓存分发
  hooks.json                        AGY 钩子配置（默认禁用 SessionStart 冷启动探测）
  commands/                         review、run、doctor、help 会话入口
  skills/                           精简核心技能（delegate-review、delegate-run）
  references/                       按需参考文档（run.md、review.md、routing.md、doctor-and-help.md）
  hooks/                            按需探测工具与 doctor 入口（SessionStart 已默认停用）
  scripts/                          后端调用（Codex / Claude Code / AGY）与进程管理
  tests/                            离线桩测试与回归
scripts/                            仓库验证
evals/                              行为判决器和按需模型评估
.github/ISSUE_TEMPLATE/             Bug 报告与需求建议模板
```

命令文件和 skill 是宿主执行的指令，当前以中文编写；本页链接的英文文档解释其完整使用合同，不会注册第二套插件命令。

## 当前开发流程

[开发流程与 AI 约定](development-workflow.md)（[English](en/development-workflow.md)）说明两种宿主规则、标准路径、阶段确认及验证边界。当前模块维护清单：[channel](../tasks/channel/todo.md)、[detection](../tasks/detection/todo.md)、[routing](../tasks/routing/todo.md)、[claude-review](../tasks/claude-review/todo.md)、[integration-interface](../tasks/integration-interface/todo.md)、[run-resume](../tasks/run-resume/todo.md)、[run-timeout](../tasks/run-timeout/todo.md)、[write-trust](../tasks/write-trust/todo.md)、[run-result](../tasks/run-result/todo.md)、[run-continue](../tasks/run-continue/todo.md)、[run-longrun](../tasks/run-longrun/todo.md)、[run-check](../tasks/run-check/todo.md)、[run-rules](../tasks/run-rules/todo.md)，前三个只记录接入核对，不追认历史验收。

[合同条款与验证证据](verification/2026-10-08-contract-matrix.md) 把 13 条当前规格条件映射到源码、测试和缺口；当前维护完成不代表这些产品条件都得到充分验收。

新增 `claude-review` 的 [计划](../tasks/claude-review/plan.md) / [任务](../tasks/claude-review/todo.md) 单独跟踪多后端审查；[ADR-002](decisions/ADR-002-claude-review-isolation.md)（[English](en/decisions/ADR-002-claude-review-isolation.md)）记录 CLI、快照和早期隔离取舍；[ADR-003](decisions/ADR-003-review-process-boundary.md)（[English](en/decisions/ADR-003-review-process-boundary.md)）记录进程边界修订及 Linux/VM 方案；[ADR-004](decisions/ADR-004-native-mac-review.md)（[English](en/decisions/ADR-004-native-mac-review.md)）记录早期 Mac `srt`/`launchd` 边界方案——**以上重隔离设计已于 `v0.21.0`（PR `#106`）被原版 CLI 原生只读边界替代**。该模块已按分层标准完成本地验收；真实证据绑定各自源码版本，不承接其他模块的 live 验收。

## 历史与实施记录

这些资料保留当时的方案、检查清单和取舍，不是当前安装或行为合同。旧参数、认证判据、性能数字和未完成勾选不能直接用于判断当前版本。

- 早期模块计划、任务及双语修订记录：[按字节归档的原始资料](archive/pre-spec-guard/README.md)，保留原路径、勾选和 SHA-256。
- 2026-08-30 文档设计与对应实施记录（公开定位、中文 marketplace 定位、v0.3.0 发布说明草案）：[按字节归档的原始资料](archive/superpowers-2026-08-30/README.md)，保留原路径与 SHA-256。
- 本轮 Spec Guard 接入：[计划](process/2026-10-08-adoption/plan.md) / [任务与验收](process/2026-10-08-adoption/todo.md) / [检查结果](process/2026-10-08-adoption/report.md)。
- 既有修复与真实验证：[脱敏摘要及原始本地证据索引](verification/2026-10-08-history.md)。
- 全部验证记录：[按系列分组的验证记录索引](verification/README.md)，区分结果/记录与方案/预览，文件原位保留。

历史和实施记录保留原有语言，不逐篇翻译；当前维护文档通过上表提供双语阅读路径。

119 个历史未勾项的[逐项裁决](verification/2026-10-08-historical-reconciliation.md)及 26 项[免费定向补验](verification/2026-10-08-supplemental.md)保留当前证据与历史未知的边界。

[变异与业务目录零足迹核验](verification/2026-10-08-mutation.md)记录本批反向证据、工具声明来源和 F8 测试隔离缺项。

当前工具声明取舍：[ADR-001](decisions/ADR-001-command-tool-scope.md)（[English](en/decisions/ADR-001-command-tool-scope.md)）。七项集中处理的最新[整批结果](verification/2026-10-08-bulk.md)含实际宿主证据及唯一未完成条件。

[最后原生交互样本](verification/2026-10-08-proposal.md)及免费收束：119条当前裁决106/13/0，历史完成/批准未知及产品覆盖缺口继续保留。
