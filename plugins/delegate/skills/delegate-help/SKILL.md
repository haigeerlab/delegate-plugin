---
name: delegate-help
description: "显示 delegate 插件的审查、执行、后端能力、参数、退出码及迁移说明（无模型帮助）。当用户请求 help、/delegate:help 或询问 delegate 命令/参数用法时使用。"
---

# Delegate Help

读取当前源码的无模型帮助，依据共享能力定义说明参数，不启动执行器或诊断。支持 Codex、Claude Code 与 Antigravity（AGY）三方互调（含 `--backend agy`）。

定位插件根目录（优先 `${PLUGIN_ROOT}`，其次 `${CLAUDE_PLUGIN_ROOT}`，否则若从工作区或源码加载则取本文件上两级目录，或回退 `~/.gemini/config/plugins/delegate`）：

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" --help
```

回答时按下列小标题分节、每条一行列出，不合并成长段；用户只问某项时只答那一节。

```text
review --backend claude-code --paths src/login --model sonnet
review --backend agy --paths src/login --model gemini-4-carbon-low
review --backend codex --base main --head HEAD
review --paths src/payments --module payments --spec spec/payments.md --dry-run
review --changes working-tree --paths src/login --include-untracked
review --context /path/review.json
review --base main --head HEAD --previous-report /path/round1.report.json
run --write 按已确认方案修复空指针并运行相关测试
run --backend agy --write 按已确认方案修复空指针并运行相关测试
run --resume 20261024183015.12345 --write 用户答复：选 A
doctor --backend agy
```

**入口**
- AGY 宿主通过技能入口使用：`delegate-review`（或 Claude/Codex 下的 `/delegate:review`）、`delegate-run`（`/delegate:run`）、`delegate-doctor`（`/delegate:doctor`）、`delegate-help`（`/delegate:help`）、`delegate-routing`。
- `review`：三个后端（`codex` / `claude-code` / `agy` / `auto`）只读审查，拒绝 `--write`；`run`：支持 `codex` 与 `agy` 通用执行，拒绝 `--backend claude-code`；`doctor`：指定后端无模型体检；`help`：无模型本地帮助。
- 后端默认 `codex`，与主会话宿主无关；模型用 `--model`；不自动换宿主或 fallback，参数不混传。

**review 范围**
- 路径以仓库根为准，`--repo` 指定工作区；`paths`/`module` 默认读 `HEAD`，工作区须明确 `--changes`，只有 `working-tree` 可含 `--include-untracked`。
- `base`/`head` 与 `changes` 互斥；无 `paths` 时只选变更文件，不全项目扫描；`context` 与快捷参数互斥；`exclude`/`spec`/`plan`/`criterion` 可重复。
- 仓库须已有提交，否则报 `repository_has_no_commits`（127）。`--dry-run` 只预览，不调用模型、不查认证、不给结论。

**run**
- 末行 `run_id`/`status`/`resumable`：先看退出码 0 再看 `status=done`；超时退出 124。`--resumable` 才能停下问用户；`--resume <runId>` 只带用户原话。
- 1.3+ 参数支持 `codex` 与 `agy`：`--continue`、`--timeout` 541～7200（带它就用宿主后台模式）、`--strict`、`--check`、`--authorized-by`、`--rules-file`；用前先读 `${DELEGATE_ROOT}/references/run.md`。
- `--write` 不提交，提交由调用方做。

**Claude / AGY 后端**
- Claude：仅 Mac 本机 CLI ≥2.1.295、Node ≥22.12.0、`srt` 0.0.79（npm 包 `@anthropic-ai/sandbox-runtime`）、GUI launchd；可用 `DELEGATE_CLAUDE_BIN`、`DELEGATE_NODE_BIN`、`DELEGATE_SRT_BIN` 指定已有路径。拒绝 `effort`，`max-turns` 默认 12。
- AGY：调用本机 `agy` CLI（可用 `DELEGATE_AGY_BIN` 指定绝对路径），支持 `review`（`--mode plan --sandbox`）与 `run`（只读 `plan` / `--write` `auto` + `--sandbox`）、`--effort`（`low|medium|high|xhigh|max`）及续跑链；`usage.session` 按链累计。

**结果与退出码**
- 退出 0、JSON 有效、无输出都不等于无问题；核对证据，列未审范围，不授权修改、合并或交付。
- 产物在私有 `delegate-review`／`delegate` 目录，按需读片段，要留证据须自行复制。
- 64 参数错误、127 条件不足、124 超时、130/143/129 中断；`doctor` 退出 0 只表示诊断完成（配置无效时退出 1）。

**迁移**
- 旧 `/delegate:delegate`：通用任务改 `run`，审查改 `review`；详细合同见源码 `spec/claude-review.md`，历史证据在源码 `docs/verification/`。
