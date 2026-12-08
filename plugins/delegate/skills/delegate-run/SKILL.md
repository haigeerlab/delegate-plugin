---
name: delegate-run
description: "把已明确范围的通用任务或显式写入任务交给 Codex 或 AGY 执行（默认只读，显式 --write 才可改文件）。当用户明确请求执行委托、运行 /delegate:run 或续跑/接着派 Codex/AGY 任务时使用。"
---

# Delegate Run

用户直接请求本技能或明确命令即授权其明确任务；模型主动提议后须等待用户明确肯定答复。只委托已决策且用户明确交代的范围，不补充任务、不重复索取已有的同范围授权。支持 `--backend codex`（默认）与 `--backend agy`。

定位插件根目录（优先 `${PLUGIN_ROOT}`，其次 `${CLAUDE_PLUGIN_ROOT}`，否则若从工作区或源码加载则取本文件上两级目录，或回退 `~/.gemini/config/plugins/delegate`）：

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" run [选项] -- "<任务>"
```

- 任务作为一个完整参数安全引用；在业务 Git 工作区执行。`run` 支持 `--backend codex`（默认）与 `--backend agy`，默认只读；`--backend claude-code` 明确拒绝，Claude 仅通过 `delegate-review` 提供只读审查。`run` 不接受 `--review-context` 或范围快捷参数；禁止跨后端 `--resume` / `--continue`。
- `--write` 须用户在该轮明确要求；唯一例外：`${DELEGATE_ROOT}/references/run.md` 所列认可使用方满足各自四条件并带 `--authorized-by <文件>`，任一条不满足就回到当轮要求。不自行升级权限。写入返回后无论成功、失败、超时或空答复，都核对 Git 验收块和真实 diff；失败不自动回滚，不能只相信执行器自述。Codex 固定 `approval_policy="never"`，AGY 只读使用 `--mode plan --sandbox`、写模式使用 `--mode auto --sandbox`，均不提交、不推送或发布。
- 期限默认 540 秒，`--timeout <秒>` 可放大到 541～7200 秒（只要带 `--timeout` 就必须用宿主的后台模式调用，并等宿主的完成通知，不要轮询；一次运行最多约 `T + 30` 秒结束，要停下就停止那个后台任务）。过程日志与结果文件在 `${TMPDIR:-/tmp}/delegate/`，只按需用 `sed -n` 读取必要片段，不 `cat` 整个日志。递归调用 delegate 被拒绝。
- 成功和超时时 stdout 末行是 `delegate: run_id=<id> status=<done|needs-input|timeout> resumable=<true|false>`；失败、信号中断、空答复不输出。判断成功先看退出码 0 再看 `status=done`；`status` 是开放集合，不认识的值当失败。
- 读结果文件或用 `--continue`、`--check`、`--authorized-by`、`--rules-file`、`--strict`、`--timeout` 等 1.3 参数前，**必须先读** `${DELEGATE_ROOT}/references/run.md` 对应一节。
- 超时 `status=timeout` 一律退出 124；超时不等于完成，进度交用户，续跑由用户决定。
- 可续跑模式仅在明确要求时加 `--resumable`：`status=needs-input` 退出码为 0，答复以 `NEED_USER:` 开头，标记之后的全部内容要原样转给用户，不得替用户回答。用户答复后续跑：

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" run --resume <runId> [--write] -- "<用户答复>"
```

- 续跑须同一仓库、`--write` 有无与原运行一致，只能续跑最近一轮且状态为 `needs-input` 或 `timeout` 的 `runId`，不接受 `--model`、`--effort`、`--resumable`；拒绝时退出 64。帮助见 `delegate-help`。
