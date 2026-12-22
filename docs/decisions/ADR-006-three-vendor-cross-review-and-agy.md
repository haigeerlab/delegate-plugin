# ADR-006：接入 `agy` 后端形成三厂商异厂商优先审查体系

- **Status**: Accepted
- **Date**: 2026-12-08（`v0.15.0`，`interface.json` `1.9`）

## Context

`delegate` 早期仅支持 Codex（OpenAI）与 Claude Code（Anthropic），并且只有单向 `run`。随着 Antigravity（AGY，Google）成为正式主力宿主之一，需要实现三大宿主全互调，并避免同厂商自审盲区。

## Decision

1. 新增显式后端 `agy`（`google`），同时支持只读 `review` 与通用执行 `run`（含 `--write`、`--resumable`、`--resume`、`--continue`、`--timeout`、`--authorized-by`、`--rules-file`）。
2. 将 `--backend auto --author-host <host>` 的选审逻辑（`reviewer_select.py`）扩展至三厂商映射（`codex: openai`、`claude-code: anthropic`、`agy: google`）：优先按异厂商顺序探测，全部不可用时回退同厂商全新会话（`same_vendor_fallback`），仍不可用时输出 `no_reviewer_available` 未审报告。
3. 严禁静默切换后端：默认后端保持 `codex`；`--backend auto` 必须显式指定 `--author-host`；`--resume` / `--continue` 严格禁止跨后端续跑。
4. 通过 `DELEGATE_AGY_BIN` 支持显式绝对路径覆盖，`agy_backend.py` 在探测阶段验证 CLI `--help` 包含必需参数。

## Alternatives Considered

- **自动推断调用方宿主并静默切换审查者**：隐式路由难以复现与调试，且容易在多宿主嵌套场景选错执行者。
- **仅让 `agy` 支持 `review` 不支持 `run`**：无法复用 Google 执行视角承担明确授权的独立任务。

## Consequences

- 正面：Claude Code / Codex / AGY 三宿主均可获得真正异厂商的槽位 3 独立审查，增强缺陷检出多样性。
- 负面：需同步维护 `.antigravity-plugin/plugin.json` 并兼容 AGY CLI 的 `--output-format json` 与 `--conversation` 参数变化。
