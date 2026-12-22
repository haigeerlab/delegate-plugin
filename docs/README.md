# delegate 文档索引

> **双语边界说明**：对外门面（`README.md` / `README.en.md`、`CONTRIBUTING.md` / `CONTRIBUTING.en.md`、`SECURITY.md` / `SECURITY.en.md`）保留双语；仓内深度产品、架构、术语、状态流转、ADR 与模块规格统一**单语简体中文**。
> 历史上的一次性验收流水（`docs/verification/`、`docs/process/`、`docs/archive/`）、已完结 `tasks/` 与旧英文 Spec 镜像已随文档标准化清理（完整历史留存于 Git）。

## L0 门面与 AI 入口

- [README.md](../README.md) / [README.en.md](../README.en.md) — 定位、安装、1 分钟上手与常用参数速查
- [AGENTS.md](../AGENTS.md) / [CLAUDE.md](../CLAUDE.md) — AI 进仓导航地图与仓库纪律
- [CONSTRAINTS.md](../CONSTRAINTS.md) — 仓库自治红线（A 档受保护）
- [CHANGELOG.md](../CHANGELOG.md) — 版本索引（完整说明见 `docs/releases/`）
- [CONTRIBUTING.md](../CONTRIBUTING.md) / [CONTRIBUTING.en.md](../CONTRIBUTING.en.md) — 贡献与本地验证指南
- [SECURITY.md](../SECURITY.md) / [SECURITY.en.md](../SECURITY.en.md) — 安全政策与隐私边界
- [LICENSE](../LICENSE) — MIT 许可证

## L1 核心真源

- [PRD.md](PRD.md) — 产品定位、边界、三宿主/三后端能力矩阵与用户旅程
- [ARCHITECTURE.md](ARCHITECTURE.md) — 模块分层、原生只读边界、临时信任、进程组清理与存储边界
- [GLOSSARY.md](GLOSSARY.md) — 术语、接口枚举（`interface.json` `1.15`）、退出码、环境变量与诊断码唯一字典
- [FLOWS-AND-STATES.md](FLOWS-AND-STATES.md) — `review`、`run`（续跑与超时清理）及 `doctor` 状态机与流转
- [decisions/README.md](decisions/README.md) — 架构决策记录（ADR-001 至 ADR-006）

## L2 用户手册、流程与发行说明

- [user-guide.md](user-guide.md) — 进阶参数、两轮复审协议、写模式信任与 20 条故障排查
- [development-workflow.md](development-workflow.md) — 开发流程、本地校验与 AI 约定
- [DESIGN.md](../DESIGN.md) — 轻量导读指针与历史设计摘要
- [releases/v0.24.0.md](releases/v0.24.0.md) — 当前发行说明（后续变化见 [releases/unreleased.md](releases/unreleased.md)；历史版本说明均保留在 `docs/releases/` 与 `docs/en/releases/` 以兼容 CI 与历史 `CHANGELOG.md`）

## L3 活跃规划与模块合同（`spec/`）

- [spec/CAPABILITY-MAP.md](../spec/CAPABILITY-MAP.md) — 能力图与模块演进索引
- 核心模块合同：[`channel`](../spec/channel.md) · [`detection`](../spec/detection.md) · [`routing`](../spec/routing.md) · [`claude-review`](../spec/claude-review.md) · [`agy-backend`](../spec/agy-backend.md) · [`integration-interface`](../spec/integration-interface.md)
- `review` 扩展合同：[`review-fingerprint`](../spec/review-fingerprint.md) · [`review-severity`](../spec/review-severity.md) · [`review-recheck`](../spec/review-recheck.md) · [`review-snapshot-recheck`](../spec/review-snapshot-recheck.md) · [`design-review-criteria`](../spec/design-review-criteria.md) · [`reviewer-selection`](../spec/reviewer-selection.md) · [`review-decisions`](../spec/review-decisions.md)
- `run` 扩展合同：[`run-resume`](../spec/run-resume.md) · [`run-timeout`](../spec/run-timeout.md) · [`write-trust`](../spec/write-trust.md) · [`run-result`](../spec/run-result.md) · [`run-continue`](../spec/run-continue.md) · [`run-longrun`](../spec/run-longrun.md) · [`run-rules`](../spec/run-rules.md) · [`default-model`](../spec/default-model.md) · [`validate-speed`](../spec/validate-speed.md)
