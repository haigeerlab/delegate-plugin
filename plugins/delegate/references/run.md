# /delegate:run 参考（接口 1.3）

`/delegate:run` 的命令说明受体积限制，1.3 各参数的用法和授权纪律写在这里。使用下面任何一项之前先读完对应一节；没读到的纪律不能当作已获授权。

## 结果文件与 `--strict`

- 每次启动过执行器（Codex 或 AGY）的运行都写一份 JSON 结果文件 `${TMPDIR:-/tmp}/delegate/<runId>.result.json`（0600），其中 `backend` 标明实际后端。有结果行时，结果行前一行是 `delegate: result=<路径>`；失败、中断、未能回收（退出 125）、空答复时这一行在 stderr，`status` 分别为 `failed`、`interrupted`、`unreaped`、`empty`。
- 机器读取运行结果用这个文件，不解析过程日志。过程日志是两个文件：`<runId>.events.jsonl`（Codex 的 JSON 事件流或 AGY 的单次 JSON 响应）和 `<runId>.log`（stderr）；只按需用 `sed -n` 读片段。
- token 口径：`usage.session` 是整个会话的总量，`usage.run` 是本次用量。Codex 的 `turn.completed` 返回会话累计值（续跑时 `usage.run` 取与上一轮差值）；AGY 的 `--output-format json` 返回单次调用用量（续跑时由 `run_state` 累加得到 `usage.session`）。不要把各轮的 `usage.session` 相加。
- `--strict`：提示词要求最终答复首行必须是 `DONE:`、`NEED_USER:`（仅可续跑）或 `TIME_UP:`，并声明它优先于项目 AGENTS.md 的格式要求。缺标记判 `status=unmarked`、退出 1，不算完成，也不能续跑。
- 判断成功仍先看退出码为 0，再看 `status=done`；`status` 是开放集合，不认识的值当失败。

## `--continue`：done 之后接着派下一个任务

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" run --continue <runId> [--write] [--strict] -- "<下一个任务>"
```

- 只接受 `--resumable` 起头的链上、状态为 `done` 的 runId；`needs-input`、`timeout` 仍用 `--resume`，`unmarked` 和失败的运行不能接。
- 同一仓库根目录、同一执行后端（不允许 Codex 与 AGY 之间跨后端续跑），`--write` 有无须与原运行一致，模型和推理档沿用原运行，不接受 `--model`、`--effort`、`--resumable`、`--resume`。一个 runId 只能被 `--resume` 或 `--continue` 接一次；每轮返回新 runId，`parent` 指向上一轮，可以一直接下去。拒绝时退出 64，不启动执行器，`run not done` 表示状态不是 done。
- 纪律：任务正文必须来自已批准 Plan 里的 Task 或用户本人的要求，不得自行编写；`--continue --write` 的前提与 `--resume --write` 相同（原运行已获写入授权且没有收回）；上一轮的 `done` 不代表上一个 Task 已验收，核对、提交仍由调用方做完再派下一个。
- 链上的状态文件和结果文件保留 14 天，过程日志仍只保留最近 50 组；日志被清掉后仍可以接着跑，只是旧轮的日志查不到。

## `--timeout`：放大期限

- `--timeout <秒>` 只能把期限放大到 541～7200 秒（十进制整数），其他值退出 64、不启动 Codex。不带时仍是默认 540 秒，`DELEGATE_TIMEOUT_SECONDS` 仍只能缩短默认值；带 `--timeout` 时忽略这个环境变量。可用于普通 run、`--resumable`、`--resume`、`--continue`，每次调用各自给，不随链继承。
- 期限的分配与默认期限相同：收尾轮 `W = min(45, T // 6)`、主运行 `M = T − W`，提示词里的阈值 `S = max(M − 90, M // 2)`；例如 `T = 1800` 时 `M = 1755`、`S = 1665`。时间预算段、收尾轮、兜底和退出码都不变，结果文件记 `timeoutSeconds`。
- 后台调用要求：
  1. 带 `--timeout` 的调用一律用宿主的后台模式，并等宿主的完成通知，不要轮询（run-longrun S9：超过 540 秒必须后台；不要按 Claude Code 的 Bash 前台上限 600 秒自行判断能否前台跑）。
  2. delegate 不提供后台启动、查询、取消；要停下一次运行，就停止那个宿主后台任务，delegate 按收到信号处理（退出 143／130／129），并回收 Codex 起的全部后代进程。
  3. 一次运行最多约 `T + 30` 秒才结束（中止清理与收尾的余量），给后台任务的等待上限不要小于这个数。

## `--check`：做完后跑检查

- `--check "<命令>"` 在运行以 `done` 结束后，由 delegate 在仓库根按参数列表执行（不经 shell，stdin 为空，期限 600 秒），结果写进结果文件的 `check`（`passed`、`failed`、`timeout`、`cannot-run`、`unreaped`、`skipped`），元数据里有一行「检查：…」。其他状态不执行，记为 `skipped`。检查结果不改变运行本身的状态和退出码，要看 `check.status` 自己判断。
- 命令按 module-crew S30 的规则校验：先 POSIX `shlex.split`，任何 token 以 `&&`、`||`、`;`、`|`、`>`、`<`、`` ` ``、`$(` 开头或结尾就拒绝（退出 64，不启动 Codex），拒绝文案与 module-crew 一字不差。要组合多步，写进项目脚本，或写成 `/bin/sh -c '<原命令>'`。
- **纪律：检查命令在沙箱外以用户的权限执行，只能取自项目配置里用户批过的 checkCommand 或 quickCheckCommand，不能由 Codex、调用方模型或模块会话临时拼写。** delegate 无法核实来源。

## `--authorized-by`：事先给好的写入授权

- 写法：`run --write --authorized-by <文件> …`，可用于 `--write` 的普通 run、`--resumable`、`--resume`、`--continue`。没有 `--write` 时拒绝；文件须是普通文件、不是软链接、可读、非空、不超过 64 KiB，否则 `authorization file not usable`。
- delegate 只记录文件的路径、sha256、大小（结果文件的 `authorization`，元数据「写入授权：…」），不读也不解释内容。一条链上一旦记录了授权文件，后面每一轮的 `--write` 都必须给同一个文件（sha256 相同），缺了或不同就拒绝 `authorization mismatch`。写模式没带它时记为「当轮」授权。
- **纪律：认可的使用方只有下面两个，各自的四条同时满足，才可以不等用户在当轮开口，就带 `--write --authorized-by <文件>`。**
- module-crew（额度外包）：
  1. 用户打开外包开关时的原话，已经由使用方（module-crew）记录成这个文件；
  2. 这个模块的 Spec 和 Plan 已批准，派出的 Task 在已批 Plan 之内；
  3. 同一个模块、同一个 worktree；
  4. 授权来源由 delegate 写进每次的结果（`authorization` 字段），调用方不得删除或改写。
- autopilot-hub（合并前验证里执行方式为 ai-operate 的用例）：
  1. 用户打开这个仓库自动路时的原话，已经由使用方（autopilot-hub）记录成这个文件；
  2. 用例取自已批模块的回归测试文档，派出的任务只是这条用例的步骤、预期和证据要求；
  3. 每条用例一个新的一次性克隆，只跑一轮普通 run，不用 `--resumable`、`--resume`、`--continue`；
  4. 授权来源由 delegate 写进每次的结果（`authorization` 字段），调用方原样留在结果和自己的验证报告里，不得删除或改写。
- 不是这两个使用方，或对应的四条有任何一条不满足，就回到原规则：只有用户当轮明确要求才加 `--write`。delegate 只能核对文件是否可用、整条链是否同一文件、仓库是否一致，其余由调用方负责；这是命令指令层面的纪律，不是技术锁。

## `--rules-file`：本次委托专用的规则片段

- `run … --rules-file <文件> -- "<任务>"`，可用于普通 run、`--resumable`、`--resume`、`--continue`。文件须是普通文件、不是软链接、UTF-8、非空、不含 NUL、不超过 16 KiB，否则 `delegate: rules file not usable`（下一行写原因），退出 64。
- 原文原样放进提示词的【项目规则（本次委托专用）】一段：普通 run 和可续跑 run 放在前言之后、任务之前；`--resume`、`--continue` 放在最前；收尾轮不放。这一段写明冲突时以它为准，但沙箱、不提交不推送、首行标记不能被它改变。结果文件只记路径、sha256、字节数，不记原文。
- 与 AGENTS.md 的关系：
  1. Codex 会自己读取工作目录所在 worktree 根的 AGENTS.md，delegate 不读、不拼、不检查它。
  2. `--rules-file` 只放 AGENTS.md 以外、这一次委托专用的规则（例如这个 Task 的验收口径）；项目长期规则写进 AGENTS.md。
  3. 两者冲突时 Codex 实际听谁的，没有机制保证；需要可靠的结束标记就同时用 `--strict`。
