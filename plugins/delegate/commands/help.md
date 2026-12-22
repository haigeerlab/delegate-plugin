---
description: "delegate 的审查、执行、后端能力与迁移帮助"
allowed-tools: Bash
---

先读取当前源码的无模型帮助，依据共享能力定义说明参数，不启动执行器或诊断：

```bash
/bin/bash "${CLAUDE_PLUGIN_ROOT}/scripts/delegate-exec.sh" --help
```

回答时按下列小标题分节、每条一行列出，不合并成长段；用户只问某项时只答那一节。

```text
/delegate:review --backend claude-code --paths src/login --model sonnet
/delegate:review --backend agy --paths src/login --model gemini-4-carbon-low
/delegate:review --backend codex --base main --head HEAD
/delegate:review --paths src/payments --module payments --spec spec/payments.md --dry-run
/delegate:review --changes working-tree --paths src/login --include-untracked
/delegate:review --context /path/review.json
/delegate:review --base main --head HEAD --previous-report /path/round1.report.json
/delegate:run --write 按已确认方案修复空指针并运行相关测试
/delegate:run --backend agy --write 按已确认方案修复空指针并运行相关测试
/delegate:run --resume 20261024183015.12345 --write 用户答复：选 A
/delegate:doctor --backend agy
```

**入口**
- `/delegate:review`：`codex`/`claude-code`/`agy`/`auto` 只读审查，拒绝 `--write`；`/delegate:run`：`codex` 与 `agy` 通用执行，拒绝 `--backend claude-code`；`/delegate:doctor`：无模型体检；`/delegate:help`。
- review 默认按用户配置 `review_backend_by_host`（配合 `--author-host`）或 `review_backend`（未配置为 `codex`），run 默认 `codex`，与主会话宿主无关；模型用 `--model`；不自动换宿主或 fallback，参数不混传。

**review 范围**
- 路径以仓库根为准，`--repo` 指定工作区；`paths`/`module` 默认读 `HEAD`，工作区须明确 `changes`，只有 `working-tree` 可含 `untracked`。
- `base`/`head` 与 `changes` 互斥；无 `paths` 时只选变更文件；`context` 与快捷参数互斥，旧 CLI `review-context` 保留；`exclude`/`spec`/`plan`/`criterion` 可重复。
- 仓库须已有提交，否则报 `repository_has_no_commits`（127）。`dry-run` 只预览，不调用模型、不查认证、不给结论。

**run**
- 末行 `run_id`/`status`/`resumable`：先看退出码 0 再看 `status=done`；超时退出 124。
- `--resumable` 才能停下问用户；`--resume <runId>` 只带用户原话。
- `--continue`、`--timeout` 541～7200（用宿主后台）、`--strict`、`--authorized-by`、`--rules-file` 适用于 `codex`/`agy`；用前读 `references/run.md`。`--write` 不提交，由调用方做。

**Claude / AGY 后端**
- Claude：调用本机 CLI ≥2.1.295 原生只读边界（`--safe-mode` + 只读 `Read` 与进程组超时清理）；可用 `DELEGATE_CLAUDE_BIN` 指定；拒绝 `effort`，支持 `max-turns`/`max-budget-usd`。
- AGY：调用本机 `agy`（可用 `DELEGATE_AGY_BIN` 指定），支持 `review` 与 `run`、`--effort`（`low|medium|high|xhigh|max`）及续跑链；仅 `plan`/`auto` + `--sandbox`。

**结果与退出码**
- 退出 0、JSON 有效、无输出都不等于无问题；核对证据，列未审范围，不授权修改、合并或交付。
- 产物在私有 `delegate-review`／`delegate` 目录，按需读片段；64 参数错误、127 条件不足、124 超时、130/143/129 中断。

**迁移**
- 旧 `/delegate:delegate`：通用任务改 `run`，审查改 `review`；详细合同见源码 `spec/`。
