# ADR-005：撤除 `srt`/`launchd` 重隔离层与冷启动探测，回归 CLI 原生只读边界

- **Status**: Accepted（`Supersedes` [ADR-002](ADR-002-claude-review-isolation.md), [ADR-003](ADR-003-review-process-boundary.md), [ADR-004](ADR-004-native-mac-review.md)）
- **Date**: 2026-12-16（`v0.21.0`，PR `#105` / `#106`）

## Context

早期设计（ADR-002 至 ADR-004）为了实现操作系统级绝对隔离，引入了 `srt 0.0.79`、`launchd` resource coalition（依赖私有 libproc ABI）、`system_trust_export` TLS 证书导出、`run_check`（`--check`）命令执行以及 `SessionStart` 后台探测。这些重机制带来了显著问题：

- 依赖 Node/第三方沙箱工具与 macOS 私有 ABI，系统升级或路径变化极易触发故障；
- 本地 TLS 解密证书、钥匙串读取、长 `TMPDIR` 等边缘问题反复导致审查失败；
- 维护成本远超单人跨厂商代码审查的实际收益；
- `SessionStart` 探测与过多的常驻 Skill 拖慢宿主冷启动并消耗上下文预算。

## Decision

1. 彻底撤除 `srt`、`launchd` coalition、`system_trust_export` 与 Linux VM 隔离设计，三后端全部回归各自原版 CLI 的**原生只读/受限工作区沙箱**：
   - Codex：`read-only` + `approval_policy="never"`，审查禁用 shell/apps/plugins/multi_agent/web_search/mcp；
   - Claude Code：`--safe-mode` + `--restricted` + `--strict-mcp-config` + `--disallowedTools` + 固定快照 + `start_new_session` / `killpg`；
   - Antigravity（AGY）：`--mode plan --sandbox --output-format json --json-schema`。
2. 移除 `run_check`（`--check`）与默认 `SessionStart` 冷启动探测，体检改为按需运行 `/delegate:doctor`。
3. 精简常驻暴露 Skill 至 2 个核心技能（`delegate-review`、`delegate-run`），路由与排障下沉到 `plugins/delegate/references/`。

## Alternatives Considered

- **继续维护 `srt` + `launchd` 私有 ABI**：长期脆弱且阻断跨平台演进，不符合简化原则。
- **改用 Docker/VM 容器化审查**：启动开销高、认证同步困难，不适合日常高频终检。

## Consequences

- 正面：运行时回到纯 Python 标准库 + Bash 3.2 + 原版 CLI，故障率大幅下降、冷启动零探测开销。
- 负面：不再承诺内核级隔离 detached setsid helper；文件系统边界取决于各厂商原版 CLI 与宿主配置（已在 `docs/PRD.md` 与 `docs/ARCHITECTURE.md` 诚实披露）。
