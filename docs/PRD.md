# delegate 产品需求文档（PRD）

> **文档状态**：现行真源（对应 `delegate` 插件 `v0.24.1`，对外接口 `interface.json` `1.15`）
> **最后核对**：2026-12-22（基线提交 `3924d02`）

---

## 1. 产品定位与愿景

`delegate` 是面向 Claude Code、Codex 与 Antigravity（AGY）三宿主的**显式委托插件**。它将明确范围的只读审查（支持三后端互调与异厂商优先选择）或已定方案的通用执行任务（Codex / AGY）交给另一执行器运行，隔离过程日志，只向主会话带回结构化审查报告、最终答复与可核对的 Git 改动证据。

在 `haigeerlab` AI Engineering Harness 五槽位流水线中，`delegate` 担任**槽位 3（独立红线终检与多轮复审）**，同时支持完全独立安装使用。

---

## 2. 目标与边界

### 2.1 做什么

- **三后端只读审查（`/delegate:review`）**：支持 `codex`（OpenAI）、`claude-code`（Anthropic）、`agy`（Google）及 `--backend auto --author-host <host>` 异厂商优先选择；返回 `schema_version: 1` 的严格 JSON 报告与私有证据路径。
- **两后端通用执行委托（`/delegate:run`）**：支持 `codex` 与 `agy`，默认只读；显式传入 `--write` 后才允许写入工作目录，并在无论成功、失败或超时时均输出真实 Git 验收块。
- **可续跑长链委托**：支持 `--resumable`、`--resume`、`--continue`（14 天状态保留）、`--timeout <541..7200>`（调用方用宿主后台运行）与 `--authorized-by` 授权链 `sha256` 核验；可续跑结果返回 `resumeCommand` 供终端接管。
- **复审对照与已决取舍透传**：支持 `--previous-report` 逐条对照上一轮 `blocking` 发现，支持 `--decisions-file` 透传作者已拍板的取舍/驳回记录（`rejected` / `accepted_tradeoff` / `deferred`），以及 `--profile design|delivery` 专用审查判据。
- **无模型本地体检（`/delegate:doctor`）**：零模型调用体检各后端 CLI、登录态与可用审查者清单（`--reviewers --json`，schema `delegate.reviewers/v1`）。

### 2.2 绝不做什么

- **不做自动重试、后台编排或队列调度**：超长任务须由宿主后台模式调用，插件不托管后台进程。
- **不替用户 `git commit`、`git push` 或发版**：写模式结束后的提交、回滚与验收由主会话与人负责；失败不会自动回滚。
- **不悄悄自动识别宿主并切换执行者**：显式 `--backend` 优先；review 省略时按用户级 `review_backend_by_host[--author-host]` 或 `review_backend` 选择（未配置为 Codex），显式 `auto` 仍须传入 `--author-host`；禁止跨后端续跑同一会话。
- **不接受非 Git 目录**：`review` 与 `run` 统一拒绝非 Git 目录（`review` 还要求仓库至少已有 1 次提交）。
- **不读取或修改用户全局信任或凭据文件**：不读写凭据内容；Codex `--write` 仅以只读方式探测 `~/.codex/config.toml`，并通过 `-c` 临时注入单次信任。
- **确认闸门不是不可绕过的技术锁**：提示词中的“不提交/不推送/不越界”属于行为指令纪律；真实沙箱边界由对应原版 CLI 与操作系统决定。
- **已退役能力（v0.21.0 起不再提供）**：`srt`/`launchd` 重隔离层、`run_check`（`--check`）、`SessionStart` 冷启动后台探测与旧版 `scripts/release-prepare.sh` 已撤除或退役。

---

## 3. 三宿主与三后端能力矩阵

### 3.1 宿主入口映射

| 宿主 | 暴露入口 | 说明 |
|---|---|---|
| Claude Code | `/delegate:review`、`/delegate:run`、`/delegate:doctor`、`/delegate:help` | 直接调用源命令 |
| Codex | `source-command-review\|run\|doctor\|help` | 由命令文件自动转换生成 Skill（UTF-8 <= 4000 字节） |
| Antigravity（AGY） | 常驻 2 个核心 Skill：`delegate-review`、`delegate-run` | 路由判据与体检帮助按需读取 `plugins/delegate/references/` |

### 3.2 后端支持矩阵（`delegate_capabilities.py`）

| 后端 | 厂商 | `review`（只读） | `run` / `--write` | `resume` / `continue` / `longRun` | 专属选项 |
|---|---|---|---|---|---|
| `codex` | `openai` | 是 | 是 | 是 | `--model`、`--effort` |
| `claude-code` | `anthropic` | 是 | **否（拒绝）** | **否** | `--model`、`--max-turns`、`--max-budget-usd` |
| `agy` | `google` | 是 | 是 | 是 | `--model`、`--effort` |

---

## 4. 核心用户旅程

1. **接入自检**：运行 `/delegate:doctor` 或 `/delegate:doctor --reviewers --json` 核对本机 CLI 与可用审查者。
2. **异厂商独立终检**：运行 `/delegate:review --backend auto --author-host <host> --base main --head HEAD "<审查目标>"`，若仅需轻量返回可加 `--summary-only`（stdout 输出 `<= 3 KiB` 摘要 JSON，完整报告落盘）。
3. **多轮复审与取舍透传**：修复阻断后带 `--previous-report <上轮.report.json>`（及可选 `--decisions-file <decisions.json>`）复审。
4. **受控委托执行**：先只读 `/delegate:run` 摸结构；已定方案且获当轮明确授权时传 `--write`（长任务可加 `--resumable`），核对返回末尾的真实 Git 验收块后验收。

---

## 5. 文档导航

- 架构与隔离边界：[ARCHITECTURE.md](ARCHITECTURE.md)
- 术语、接口枚举、退出码与诊断码字典：[GLOSSARY.md](GLOSSARY.md)
- 状态机与生命周期流转：[FLOWS-AND-STATES.md](FLOWS-AND-STATES.md)
- 架构决策记录（ADR）：[decisions/README.md](decisions/README.md)
- 用户与排障手册：[user-guide.md](user-guide.md)
- 对外接口静态声明：[`plugins/delegate/interface.json`](../plugins/delegate/interface.json)（`1.15`）
