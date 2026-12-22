---
name: delegate-review
description: "通过 Codex、Claude Code 或 AGY 对明确范围执行只读审查（/delegate:review）。"
---

# Delegate Review

用户直接请求或确认后按明确范围只读审查；不扩范围、不重复确认、不自动修复（拒绝 `--write`）。支持 `codex`、`claude-code`、`agy` 与 `auto`。

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" review [选项] -- "<任务>"
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" review --repo <dir> --changes working-tree --include-untracked --profile delivery -- "<任务>"
```

- 必看参数：`--backend codex|claude-code|agy|auto`（`auto` 配 `--author-host`）；用户未点名时省略 `--backend`，可配 `--author-host` 读取 `review_backend_by_host` / `review_backend`，失败不自动换后端；范围选 `--paths`/`--module`/`--changes`/`--base` 或 `--context`（缺范围不扫全仓）。
- 退出 0 不等于无缺陷，须核对 `execution_status`、`review_outcome` 与证据；命令超时 ≥600s。
- 细则与三后端约束见 `${DELEGATE_ROOT}/references/review.md`；帮助与体检入口见 `${DELEGATE_ROOT}/references/doctor-and-help.md`。
- 绝不自动派，仅在用户直接请求或明确确认后调用；分流边界见 `${DELEGATE_ROOT}/references/routing.md`。
