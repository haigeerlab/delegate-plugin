# 架构决策记录（ADR）索引

本目录记录 `delegate-plugin` 中难以逆转的核心架构取舍、备选方案与后果。

## 生命周期规则

- 命名格式：`ADR-NNN-<kebab-case-slug>.md`，编号顺序递增，不重启编号。
- 状态枚举：`Proposed` → `Accepted` → (`Superseded by ADR-XXX` | `Deprecated`)。
- **严禁删除旧 ADR**；决策演进时新增 ADR，并在旧 ADR 顶部注明 `Superseded by ADR-XXX`。

## 索引表

| 编号 | 标题 | 状态 | 日期 |
|---|---|---|---|
| [ADR-001](ADR-001-command-tool-scope.md) | 保留委托命令的现行 Bash 声明 | Accepted | 2026-10-08 |
| [ADR-002](ADR-002-claude-review-isolation.md) | Claude 只读审查使用 CLI、快照和整个进程隔离 | Superseded by ADR-005 | 2026-10-09 |
| [ADR-003](ADR-003-review-process-boundary.md) | 审查进程边界修订（Linux VM / cgroup） | Superseded by ADR-005 | 2026-10-09 |
| [ADR-004](ADR-004-native-mac-review.md) | Claude 审查使用当前 Mac 本机 `launchd` coalition + `srt` 边界 | Superseded by ADR-005 | 2026-10-10 |
| [ADR-005](ADR-005-native-cli-sandbox-and-retire-srt.md) | 撤除 `srt`/`launchd` 重隔离层与冷启动探测，回归 CLI 原生只读边界 | Accepted | 2026-12-16 |
| [ADR-006](ADR-006-three-vendor-cross-review-and-agy.md) | 接入 `agy` 后端形成三厂商异厂商优先审查体系 | Accepted | 2026-12-08 |
