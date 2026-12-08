---
description: "把已明确任务交给 Codex 或 AGY 执行，默认只读，显式 write 才可改文件"
argument-hint: "[--backend codex|agy] [--write] [--model <slug>] [--effort <level>] [--resumable] [--strict] [--timeout <秒>] [--check <命令>] [--authorized-by <文件>] [--rules-file <文件>] <任务> | --resume <runId> [--write] [--strict] <用户答复> | --continue <runId> [--write] [--strict] <下一个任务>"
allowed-tools: Bash
---

用户直接输入本命令授权其明确任务；模型主动提议后须等待肯定答复。只委托已决策且用户明确交代的范围，不补充任务、不重复索取已有的同范围授权。

```bash
/bin/bash "${CLAUDE_PLUGIN_ROOT}/scripts/delegate-exec.sh" run [选项] -- "<任务>"
```

任务作为一个完整参数安全引用；Bash timeout 设为 600000。在业务 Git 工作区执行。run 支持 `--backend codex`（默认）和 `--backend agy`，默认只读；`--backend claude-code` 明确拒绝，Claude 仅通过 `/delegate:review` 提供只读审查。run 不接受 review-context 或范围快捷参数。

`--write` 须用户在该轮明确要求；唯一例外：references/run.md 所列使用方满足各自四条件并带 `--authorized-by`，任一条不满足就回到当轮要求。不自行升级权限。写入返回后无论成功、失败、超时或空答复，都核对 Git 验收块和真实 diff；失败不自动回滚，不能只相信执行器自述。Codex 固定 `approval_policy="never"`，AGY 只读用 `--mode plan --sandbox`、写模式用 `--mode auto --sandbox`：越出沙箱的命令直接被拒，均不自动提交/推送/发布，沿用原有认证、沙箱、期限和日志合同。

期限默认 540 秒，`--timeout` 可放大到 541～7200 秒（超过 540 必须用宿主后台模式）；中止时回收全部后代进程组，清理结果与残留 PID 输出到 stderr；未能回收退出 125。过程日志与结果文件在 `${TMPDIR:-/tmp}/delegate/`，只按需用 `sed -n` 读必要片段，不 `cat` 整个日志。递归调用拒绝。

成功和超时时 stdout 末行是 `delegate: run_id=<id> status=<done|needs-input|timeout> resumable=<true|false>`；先看退出码 0 再看 `status=done`。使用 1.3+ 参数或读结果文件前须先读 `references/run.md`。

超时 `status=timeout` 退出 124：可续跑 run 再只读收尾一轮，否则兜底。`--resumable` 开启后可 `NEED_USER:` 停下问用户并用 `--resume <runId>` 带原话续跑；`done` 后可用 `--continue <runId>` 接着派下一个任务（不能跨后端续跑）。旧 codex-exec.sh 与 `/delegate:help` 继续有效。
