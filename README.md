# delegate

简体中文 | [English](README.en.md)

**把定好范围的代码审查或已定方案的执行任务交给另一家执行器（Codex、Claude Code 或 Antigravity / AGY），返回可核对的审查报告与 Git 改动证据。** 只读审查支持三后端互调（`--backend auto` 优先选异厂商），通用执行支持 Codex 与 AGY；主会话始终掌握方案判断与最终验收，过程日志留在本机。

- 仓库：[haigeerlab/delegate-plugin](https://github.com/haigeerlab/delegate-plugin) · 当前发行：[v0.24.0](https://github.com/haigeerlab/delegate-plugin/releases/tag/v0.24.0) · [用户与排障手册](docs/user-guide.md) · [文档索引](docs/README.md)

## 使用场景与边界

先确认范围再委托；需要写文件时，须在当前轮明确授权。v0.21.0 起各后端回归各自 CLI 原生只读/受限沙箱边界，常驻暴露 **2 个核心技能（`delegate-review`、`delegate-run`）**，路由判据与体检帮助按需读取 [routing.md](plugins/delegate/references/routing.md) 与 [doctor-and-help.md](plugins/delegate/references/doctor-and-help.md)。

| 场景 | 建议做法 |
|---|---|
| 代码审查、找回归、安全/交付终检 | 使用 `/delegate:review`（只读），指定 `--paths` 或 `--base`/`--head` |
| 跨文件摸结构、梳理调用链、读日志 | 默认只读运行 `/delegate:run` |
| 按已定方案实现单个任务、批量机械修改 | `/delegate:run --write`（须当前轮明确授权并附验收标准） |
| 需求澄清、架构取舍、最终验收、改一行 | 留在主会话处理；不适合委托 |

| 后端 | 支持能力 | 原生只读边界 | 适用场景 |
|---|---|---|---|
| **Codex** (`codex`) | 只读审查 + 通用执行（`--write`） | `read-only` 沙箱与 `approval_policy="never"` | 需要另一厂商审查或执行已定方案并跑单测 |
| **Claude Code** (`claude-code`) | 仅只读审查（拒绝 `--write`） | 原生 `--safe-mode`、`--restricted` 与禁用写工具 | 从 Codex 或 AGY 发起 Claude 独立只读审查 |
| **Antigravity** (`agy`) | 只读审查 + 通用执行（`--write`） | `--mode plan --sandbox --output-format json` | 在多厂商体系中引入 Google 模型视角审查或执行 |

> 插件不提供自动重试或团队配额管理，不替你 `git commit` / `push`，也不保证换模型后结果必然正确；两种模式均要求目标是 Git 工作区（`/delegate:review` 要求仓库已有至少 1 次提交）。

## 前置条件

| 依赖 | 要求 |
|---|---|
| Claude Code / Codex / AGY | 至少一个宿主已安装；按需使用的被调后端 CLI 须在 `PATH`（可用 `DELEGATE_CLAUDE_BIN` / `DELEGATE_AGY_BIN` 指定） |
| 后端认证边界 | Codex 仅接受 ChatGPT 登录（`codex login status` 为 `Logged in using ChatGPT`，拒绝 API key）；Claude 审查后端需原版 ≥2.1.295 且已登录 |
| 运行环境与项目 | Python 3、Git、Bash（兼容 macOS Bash 3.2）；目标为 Git 工作区 |

## 三宿主安装

| Claude Code | Codex | Antigravity（AGY） |
|---|---|---|
| `claude plugin marketplace add haigeerlab/delegate-plugin` | `codex plugin marketplace add haigeerlab/delegate-plugin --ref v0.24.0` | `agy plugin install <本地克隆>/plugins/delegate` |
| `claude plugin install delegate@delegate-marketplace` | `codex plugin add delegate@delegate-marketplace` | 或链接／复制到 `~/.gemini/config/plugins/delegate` |
| 使用 `/delegate:review`、`/delegate:run`、`/delegate:doctor`、`/delegate:help` | 对应转换 skill：`source-command-review\|run\|doctor\|help` | 常驻暴露 `delegate-review` 与 `delegate-run` |

## 1 分钟快速上手与真实输出

**第一步：无模型自检**（检查默认 Codex 后端，或加 `--backend claude-code` / `--backend agy`）：

```text
/delegate:doctor
```

**第二步：发起首次异厂商只读审查**（或用 `/delegate:run` 做只读调研）：

```text
/delegate:review --backend auto --author-host claude-code --base main --head HEAD "审查本次变更的契约一致性与边界风险"
```

成功返回结构化 JSON 报告与私有证据路径（仅摘录关键字段，完整合同见 [plugins/delegate/README.md](plugins/delegate/README.md)）：

```json
{
  "schema_version": 1,
  "execution_status": "completed",
  "review_outcome": "findings",
  "reviewer": { "vendor": "openai", "backend": "codex", "selection": "cross_vendor" },
  "findings": [{ "severity": "blocking", "title": "...", "file": "src/auth.py", "line": 42 }]
}
```

**第三步（可选）：授权写模式委托执行并核对 Git 证据**

```text
/delegate:run --write "按已确认方案修复 src/auth.py 空指针；运行相关测试并报告结果"
```

写模式结束后，返回末尾会附带真实 Git 验收块，主会话须核对真实 diff 后再决定是否提交：

```text
baseline HEAD: a1b2c3d (pre-existing dirty files: 0)
git status --short: M src/auth.py
git diff --stat: src/auth.py | 6 ++++--
```

## 高频命令与参数速查

| 入口 / 参数 | 作用 | 常用示例 |
|---|---|---|
| `/delegate:review` | 三后端只读审查（`codex` / `claude-code` / `agy` / `auto`） | `--paths src/payments --changes working-tree --dry-run` |
| `/delegate:run` | Codex 或 AGY 通用委托（默认只读） | `--backend agy --write "按方案修复并运行单测"` |
| `/delegate:doctor` | 无模型体检对应后端 CLI、登录态与可用审查者 | `--reviewers --json` |
| `/delegate:help` | 读取本地参数、退出码与迁移说明 | 在会话中直接输入 |
| `--resumable` / `--resume` / `--continue` | 可续跑长链任务（仅 Codex 与 AGY） | 详参 [可续跑委托](plugins/delegate/README.md#可续跑委托) |
| `--timeout <541..7200>` | 放大执行期限（须由宿主后台模式调用） | 详参 [长任务](plugins/delegate/README.md#长任务) |
| `--previous-report` / `--decisions-file` | 复审对照上一轮阻断与透传已决取舍 | 详参 [用户手册](docs/user-guide.md) |

## 输出与验收

- **常规与写模式返回**：返回最终答复、模型/推理档提示及日志路径；`--write` 额外输出基线 HEAD、`git status --short`、`git diff --stat` 与 `git diff --cached --stat`。失败、超时或中断时**不会自动回滚**已写改动，仍会输出 Git 验收块到 stderr。
- **日志与证据留存**：`run` 过程日志与结果文件（`<runId>.result.json`、`<runId>.answer`）位于 `${TMPDIR:-/tmp}/delegate/`（保留最近 50 组，状态保留 14 天）；`review` 报告位于 `${TMPDIR:-/tmp}/delegate-review/`。如需归档请复制到项目证据目录（放进公开仓前务必清理路径与敏感内容）。
- **不污染 Codex 全局信任**：`--write` 运行前只读检查 `~/.codex/config.toml`，对未登记项目仅通过 `-c` 临时信任本次运行，不落盘写入；底层原理、超时进程组回收与 20 条故障排查见 [用户与排障手册](docs/user-guide.md)。

## 在 haigeerlab AI Harness 中的联动

- **可单独安装使用**：不依赖 `spec-guard`、`autopilot` 或 `agent-skills`，单装即可在任意 Git 仓库做异厂商只读审查。
- **在 Harness 中的位置**：担任 [autopilot-hub](https://github.com/haigeerlab/autopilot-hub) 5 槽位流水线的**槽位 3（独立红线终检与多轮复审）**；同时 [kb-plugin](https://github.com/haigeerlab/kb-plugin) 会在 `SessionEnd` **只读采集** `delegate` 的结果快照进入知识整理队列。
- **同生态兄弟仓**：[autopilot-hub](https://github.com/haigeerlab/autopilot-hub)（治理中枢） · [kb-plugin](https://github.com/haigeerlab/kb-plugin)（槽位 0/4 知识库） · [spec-guard-plugin](https://github.com/haigeerlab/spec-guard-plugin)（槽位 1 多模块契约） · [agent-relay](https://github.com/haigeerlab/agent-relay)（低频可选跨会话信箱）。历史归档仓（不接新活）：[module-crew](https://github.com/haigeerlab/module-crew) 与 `session-protocol`。

## 更新与卸载

- **更新**：Claude Code 运行 `claude plugin update delegate@delegate-marketplace` 后新开会话；Codex 更新 `--ref` 到最新 tag 后重跑 `codex plugin add`；AGY 重新执行 `agy plugin install <本地克隆>/plugins/delegate`。（源码调试与 `--plugin-dir` 见 [用户手册](docs/user-guide.md)。）
- **卸载**：Claude Code 运行 `claude plugin uninstall delegate@delegate-marketplace`（按需 `claude plugin marketplace remove delegate-marketplace`）；Codex 运行 `codex plugin remove delegate@delegate-marketplace`；AGY 运行 `agy plugin uninstall delegate`。卸载不会回滚此前的业务文件改动。

## 进阶文档与开发参与

- **核心真源（L1）**：[产品需求文档（PRD）](docs/PRD.md) · [架构说明](docs/ARCHITECTURE.md) · [术语与字典](docs/GLOSSARY.md) · [状态机与流转](docs/FLOWS-AND-STATES.md) · [架构决策记录（ADR）](docs/decisions/README.md)
- **用户进阶、故障排查、退出码与自动复审协议**：[用户与排障手册](docs/user-guide.md) · [插件本体参考](plugins/delegate/README.md) · [文档总索引](docs/README.md)
- **设计与开发贡献**：[设计与边界](DESIGN.md) · [贡献指南](CONTRIBUTING.md) · [安全政策](SECURITY.md) · [版本记录](CHANGELOG.md)（本地离线全量验证：`PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh`）

> **使用者导航提示**：使用者只需看本页、`docs/user-guide.md` 与 `plugins/delegate/README.md`；仓内 `docs/{PRD,ARCHITECTURE,GLOSSARY,FLOWS-AND-STATES}.md`、`docs/decisions/` 与 `spec/` 面向维护与开发。

## 许可

本项目源码及随附文档采用 [MIT 许可证](LICENSE)（`Copyright (c) 2026 haigeerlab`），插件目录内附同文 [LICENSE](plugins/delegate/LICENSE)。此处为中文摘要，以 LICENSE 英文原文为准。
