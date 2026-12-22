# delegate 架构说明（ARCHITECTURE）

> **设计原则**：`Python >= 3.9` 纯标准库 + `Bash 3.2` 兼容，零第三方运行时依赖。
> **最后核对**：2026-12-22（基线提交 `3924d02`）

---

## 1. 分层与目录拓扑

```text
.claude-plugin/marketplace.json       marketplace 清单
plugins/delegate/
  .claude-plugin/plugin.json          Claude Code 清单
  .codex-plugin/plugin.json           Codex 清单
  .antigravity-plugin/plugin.json     AGY 原生清单
  interface.json                      对外能力与版本声明 (1.13)
  hooks.json / hooks/                 按需探测与 doctor（SessionStart 默认停用）
  commands/                           review / run / doctor / help 入口
  skills/                             常驻 2 核心技能（delegate-review / delegate-run）
  references/                         按需参考（run / review / routing / doctor-and-help）
  scripts/                            核心分派、后端调用、校验与进程管理
  tests/                              离线桩测试与回归套件（3 shell + 28 Python）
scripts/                              仓库验证入口（validate.sh、run_suites.py、check-*.py/sh）
evals/                                行为判决器与按需 live 评估
```

### 1.1 `plugins/delegate/scripts/` 核心模块职责

| 模块 | 职责 |
|---|---|
| `delegate-exec.sh` / `codex-exec.sh` | 公共执行分派入口（`review`/`run`/`doctor`），保留 `codex-exec.sh` 兼容路径 |
| `delegate_cli.py` | `review` 快捷范围参数解析、无模型 `--dry-run` 预览与 `>6` 文件切片预警 |
| `delegate_capabilities.py` | 定义 `codex` / `claude-code` / `agy` 三个显式后端的能力矩阵与允许选项 |
| `delegate_backend.py` / `backend.py` | 公共参数解析、基础 CLI 探测（PATH、版本、Codex ChatGPT 登录态） |
| `delegate_defaults.py` | 只读加载 `${XDG_CONFIG_HOME:-~/.config}/delegate/config.json`（`delegate.config/v1`，上限 `64 KiB`），防软链与 `EPERM` 区分 |
| `reviewer_select.py` | `--backend auto` 纯函数异厂商优先选审（支持 `DELEGATE_FIXTURE_REVIEWERS` 测试注入） |
| `review_context.py` | Git 只读采集、路径校验、防目录穿越/软链快照打包与解包（单文件 `<= 2 MiB`、总计 `<= 8 MiB`、wire `<= 16 MiB`、最多 `256` 文件） |
| `review_fingerprint.py` | `blob-pairs-v1` 跨机一致补丁指纹计算（`commits` 模式） |
| `review_recheck.py` | `--previous-report` 读取、严格校验与范围/祖先历史核对（上限 `1 MiB` / `100` 条） |
| `review_decisions.py` | `--decisions-file` 防软链安全读取与校验（上限 `32 KiB` / `50` 条） |
| `review_execution.py` | 公共审查执行监管、`LIMIT = 1 MiB` 内联提示词与输出封顶、私有报告产物落盘与 50 组清理 |
| `review_result.py` | JSON Schema 构造、模型输出严格校验、快照 1-based 行号核实、`design-v1` 降级与报告渲染 |
| `review_native.py` / `claude_review.py` | Claude Code 原生只读预检与有界进程执行 |
| `agy_backend.py` / `agy_run.py` | AGY CLI 探测、只读审查与通用执行/续跑/超时收尾 |
| `run_codex.py` | Codex 进程组期限控制与后代进程组冻结回收（`SIGSTOP → SIGTERM → SIGCONT → 2s → SIGKILL → 5s`） |
| `run_state.py` / `run_events.py` | 可续跑状态、`resumeCommand` 生成、14 天留存与 50 组日志清理、token 用量差分计算 |
| `codex_trust.py` | `--write` 运行前只读探测 `~/.codex/config.toml`，缺失条目时生成单次 `-c projects={...}` 临时覆盖 |
| `review_doctor.py` | `/delegate:doctor` 与 `--reviewers --json`（`delegate.reviewers/v1`）无模型体检 |

---

## 2. 三后端原生只读边界模型

> v0.21.0 起已全面撤除 `srt` / `launchd` coalition 重隔离层，直接回归对应原版 CLI 原生边界：

| 后端 | 原生边界机制 | 附加约束 |
|---|---|---|
| **Codex** (`codex`) | 只读 `read-only` 沙箱 + `approval_policy="never"`；审查模式附加 `features.shell_tool=false`、`features.apps=false`、`features.plugins=false`、`features.multi_agent=false`、`web_search="disabled"`、`mcp_servers={}` | 删除 `OPENAI_API_KEY` / `CODEX_API_KEY`，强制 ChatGPT 登录；内联提示词上限 `1 MiB` |
| **Claude Code** (`claude-code`) | 原版 `--safe-mode`、`--restricted`、`--strict-mcp-config` 与禁用写工具（`--disallowedTools`） | 仅读取固定快照；独立会话与进程组有界监管（`start_new_session` + `killpg`）；拒绝 `--write` |
| **Antigravity** (`agy`) | `--mode plan --sandbox --output-format json --json-schema` | 依赖探测强制校验 CLI `--help` 含 `--output-format`、`--json-schema`、`--mode`、`--sandbox`、`--conversation`；内联提示词上限 `1 MiB` |

- 所有后端启动子进程时统一注入 `DELEGATE_REVIEW_DEPTH=1`，入口检测到非 `'0'` 即拒绝递归再委托。

---

## 3. 写模式信任、认证与清理机制

1. **Codex 临时信任（`codex_trust.py`）**：
   - 仅当用户 `~/.codex/config.toml`（或 `CODEX_HOME/config.toml`）不存在当前仓库信任条目时，返回 `-c projects={"<root>"={trust_level="trusted"}}` 仅用于本次命令。
   - 若已有条目（包括 `untrusted`）则绝不覆盖；若配置不可读、非 UTF-8 或路径含引号/反斜杠/控制字符，发出警告并跳过覆盖。
2. **进程组冻结与清理（`run_codex.py`）**：
   - 中止时先 `SIGSTOP` 冻结 Codex 进程组 → 沿 `ppid` 链快照后代（支持 `/proc` 与 `ps`）→ 对脱离主组的后代进程组发 `SIGTERM` → 对主组发 `SIGTERM` 并 `SIGCONT` 解冻 → 共用最多 `2s` 宽限后对存活残余发 `SIGKILL` → 最多等待 `5s` 回收直接子进程。
   - 若直接子进程无法回收，报告 PID 并退出 **`125`**（`UNREAPED_STATUS`）。
3. **写模式验收保证**：无论执行成功、失败或超时，均不自动回滚改动，且保证输出 `baseline HEAD`、`git status --short`、`git diff --stat` 与 `git diff --cached --stat`（失败/超时写到 stderr）。

---

## 4. 数据、日志与配置存储边界

| 路径 | 权限与留存策略 | 内容 |
|---|---|---|
| `${TMPDIR:-/tmp}/delegate/` | 目录 `0700`（拒绝软链）；日志保留最近 `50` 组；链状态保留 `14` 天 | `<runId>.result.json`、`<runId>.answer`、`.state.json`、`.events.jsonl`、`.cleanup` 等 |
| `${TMPDIR:-/tmp}/delegate-review/` | 目录 `0700`（校验属主与非软链）；文件 `0600`（`O_NOFOLLOW`）；保留最近 `50` 组 | `<uuid>.report.json`、`<uuid>.answer`、`<uuid>.log` |
| `${XDG_CONFIG_HOME:-~/.config}/delegate/config.json` | 仅只读打开（`O_NOFOLLOW`），上限 `64 KiB` | 按后端配置默认 `model` / `effort`（`delegate.config/v1`） |

- `private_root()` 会校验临时目录不与被审仓库重叠（`temporary_directory_overlaps_repository`）。
- 与 `kb-plugin` 的唯一联动边界：`kb-plugin` 在 `SessionEnd` 仅**只读采集** `delegate` 产出的结果快照，本仓库不反向依赖 `kb-plugin`、`autopilot-hub` 或 `spec-guard`。
