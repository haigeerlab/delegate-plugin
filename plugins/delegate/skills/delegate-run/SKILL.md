---
name: delegate-run
description: "把已决策任务交给 Codex 或 AGY 执行，默认只读，显式 --write 才写文件（/delegate:run）。"
---

# Delegate Run

用户直接请求或确认后执行明确任务，不自行扩范围或升级写权限；支持 `--backend codex|agy`（拒绝 `claude-code`），默认只读，`--write` 须用户该轮明确授权（或符合参考文档 `--authorized-by`）。

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" run [选项] -- "<任务>"
```

- 先看退出码 `0` 再看末行 `status=done`（超时退出 `124`）；`needs-input` 原样转问并用 `run --resume <runId> [--write] -- "<用户答复>"` 续跑。
- 写模式须核对真实 diff；日志按路径 `sed -n` 读片段。
- `--timeout`（后台）、`--continue`、`--authorized-by`、`--rules-file`、`--strict` 见 `${DELEGATE_ROOT}/references/run.md`；帮助与体检见 `${DELEGATE_ROOT}/references/doctor-and-help.md`。
- 绝不自动派，仅在用户直接请求或明确确认后调用；分流边界见 `${DELEGATE_ROOT}/references/routing.md`。
