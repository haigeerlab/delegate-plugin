# delegate 状态机与生命周期流转（FLOWS-AND-STATES）

> 本文件描述 `delegate` 三条核心执行流转、守卫条件、超时清理与失败语义。
> **最后核对**：2026-12-22（基线提交 `3924d02`）

---

## 1. `/delegate:review` 只读审查与复审流程

```mermaid
flowchart TD
  Args["解析参数 (review_arguments)<br/>检查互斥/递归哨兵 DELEGATE_REVIEW_DEPTH"] --> Scope["Git 只读采集范围与快照 (review_context)<br/>校验 commits / staged / unstaged / working-tree"]
  Scope --> Warn{"待审文件 > 6?"}
  Warn -- "是" --> EmitWarn["stderr 输出切片预警<br/>(不阻断执行)"]
  Warn -- "否" --> Select
  EmitWarn --> Select{"--backend auto?"}
  Select -- "是" --> Auto["reviewer_select.choose()<br/>异厂商优先 → 同厂商全新会话 → none"]
  Select -- "否" --> Explicit["使用显式后端"]
  Auto --> Avail{"存在可用后端?"}
  Avail -- "否" --> Unrev["输出 no_reviewer_available 报告"]
  Avail -- "是" --> Prep["可选加载 --previous-report & --decisions-file<br/>构造内联 prompt (<= 1 MiB) / 快照"]
  Explicit --> Prep
  Prep --> Run["调用所选后端原生只读边界执行<br/>(Codex / Claude Code / AGY)"]
  Run --> Validate["review_result 严格校验 JSON Schema<br/>核实 1-based 行号 · design-v1 降级"]
  Validate --> Save["落盘 .report.json / .answer / .log<br/>(0600, 保留最近 50 组)"]
  Save --> Out{"--summary-only?"}
  Out -- "是" --> Sum["stdout 仅输出 <= 3 KiB 摘要 JSON"]
  Out -- "否" --> Full["stdout 输出完整报告 JSON"]
```

- **复审范围守卫（`review_recheck.py`）**：
  - `commits` 模式下核对 `paths`、`mode`、`criteria` 与基线；
  - 快照模式（`from == to`）下允许基准前进，但强制校验上一轮提交是当前提交或其祖先（`git merge-base --is-ancestor`，禁用 `replace` 与 lazy fetch）。
- **已决取舍透传（`review_decisions.py`）**：使用 `O_NOFOLLOW` + `fstat` 拒绝软链与非普通文件，校验通过后仅将 `{sha256, count}` 写入报告顶层 `decisions` 字段（不回显路径与原文）。

---

## 2. `/delegate:run` 通用执行、可续跑与超时清理状态机

### 2.1 主流程

1. **前置检查**：校验 `DELEGATE_REVIEW_DEPTH == 0`、拒绝 `claude-code`、拒绝非 Git 目录。
2. **默认模型与授权**：只读加载 `config.json`（优先顺序：显式点名 > `config` > `host_default`；续跑为 `resumed`）。若传 `--write` 与 `--authorized-by`，校验授权文件 `<= 64 KiB` 并记录整链 `sha256` 与仓库身份。
3. **写模式临时信任（Codex）**：运行 `codex_trust.py` 只读探测 `~/.codex/config.toml`；缺失条目时通过 `-c` 传入单次信任。
4. **预算划分（`run_state.deadlines(T)`）**：
   - 默认 `T = 540s`（`DELEGATE_TIMEOUT_SECONDS` 只能缩短）；显式 `--timeout` 可放大至 `541..7200s`（须由宿主后台调用）。
   - `wrapup = min(45, T // 6)`，`main = T - wrapup`，提示词“不再开始新步骤”阈值 `threshold = max(main - 90, main // 2)`。
5. **主运行与状态分类（`run_state.classify()`）**：

| 条件 | 结果状态 | 可 `--resume`? | 可 `--continue`? | 退出码 |
|---|---|---|---|---|
| 首行 `TIME_UP:` 或主运行超时（`124`） | `timeout` | 是（仅 `--resumable` 链） | 否 | `124` |
| `--resumable` 且首行 `NEED_USER:` | `needs-input` | 是 | 否 | `0` |
| 非 `--strict`，或 `--strict` 且首行 `DONE:` | `done` | 否（改用 `--continue`） | 是（仅 `--resumable` 链） | `0` |
| `--strict` 且缺有效首行标记 | `unmarked` | 否 | 否 | 按运行结果 |
| 子进程不可回收（`stop_group` 返回 `False`） | `unreaped` | 否 | 否 | `125` |
| 运行失败 / 中断 / 空答复 | `failed` / `interrupted` / `empty` | 否 | 否 | 非零 |

6. **超时收尾轮**：主运行被中止（`124`）且为可续跑链时，以 `WRAPUP_PROMPT`（仅允许写进度、禁再执行命令）续跑一轮收尾（期限 `wrapup` 秒）。
7. **写模式 Git 验收输出**：执行开始后的**所有退出路径**（含失败、超时、中断）均输出 `baseline HEAD`、`git status --short`、`git diff --stat` 与 `git diff --cached --stat`，**绝不自动回滚**。
8. **终端接管命令**：可续跑链且已捕获 `session_id` 时，结果 JSON 输出 `resumeCommand`（`codex resume <sid>` 或 `agy --conversation <sid>`）。

### 2.2 进程组中止清理时序（`run_codex.py`）

```text
中止/超时触发
  → SIGSTOP 冻结 Codex 主进程组
  → 沿 ppid 链快照全部后代进程 (pgid)
  → 对换了进程组/会话的后代组发送 SIGTERM
  → 对主进程组发送 SIGTERM 并 SIGCONT 解冻
  → 共用最多 2s 宽限期轮询存活状态
  → 对仍存活的残余组发送 SIGKILL
  → 最多等待 5s 回收直接子进程
  → 仍未回收则报告 PID 并退出 125 (UNREAPED_STATUS)
```

---

## 3. `/delegate:doctor` 无模型体检流程

- 不启动任何模型请求，按请求后端执行 CLI 存在性、`--version`、`--help` 参数与认证状态探测。
- 传入 `--reviewers --json` 时，依次无模型探测 `codex`、`claude-code`、`agy` 三个后端，输出 `schema: "delegate.reviewers/v1"`，并在仅有一个可用审查者时附带 `hint` 提示。
