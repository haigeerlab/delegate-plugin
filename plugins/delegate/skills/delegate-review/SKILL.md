---
name: delegate-review
description: "通过 Codex、Claude Code 或 AGY 对明确范围（--paths、--base、--changes、--context 等）执行只读审查。当用户明确请求委托审查、运行 /delegate:review 或使用 delegate 做只读代码/方案审查时使用。"
---

# Delegate Review

用户直接请求本技能或明确命令即授权其明确的审查；模型主动提议后须等待用户明确肯定答复。不要扩展用户范围，也不要重复索取同一范围已有的授权。付费执行和项目规则仍按会话中实际授权判断。支持 Codex、Claude Code 与 Antigravity（AGY）三方互调（含 `--backend agy` 与 `--backend auto`）。

定位插件根目录（优先 `${PLUGIN_ROOT}`，其次 `${CLAUDE_PLUGIN_ROOT}`，否则若从工作区或源码加载则取本文件上两级目录，或回退 `~/.gemini/config/plugins/delegate`）：

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" review [选项] -- "<任务>"
```

- 原样传递明确参数，任务作为完整参数并安全引用；在宿主中将命令超时设为至少 600 秒（如需要）。`--backend` 默认 `codex`，支持 `codex`、`claude-code`、`agy`、`auto`（配合 `--author-host codex|claude-code|agy` 优先异厂商），与主会话宿主无关。不能混用模型/专属参数或在失败时换后端。三个后端的 `review` 都只读，`--write` 明确拒绝，不自动转换为修复。
- 常用范围：`--paths <仓库根相对路径>` 可重复，`--exclude`、`--spec`、`--plan`、`--criterion` 可重复；模块加 `--module <名称>`。纯路径/模块默认读取 `HEAD`，排除未提交内容并展示工作区改动；需要工作区版本必须明确 `--changes staged|unstaged|working-tree`。只有 `working-tree` 可加 `--include-untracked`。`--repo` 可指定目标 Git 工作区。
- 固定 diff 用 `--base <提交> [--head <提交>]`，`head` 默认 `HEAD`；不能与 `changes` 混用。没指定 `paths` 的 diff 只选该比较的变更文件，不全项目扫描；空比较不启动模型。缺范围先报告，不自行添加 `.`、整个项目或未跟踪文件。
- 高级 `--context <JSON>` 复用严格范围合同，与快捷范围参数互斥。`--dry-run` 只做无模型输入预览：列出基准、文件摘要、排除/未审范围、未提交改动策略、权限和停止条件；不检查后端认证、不写审查产物，不代表审查通过。
- 复审用 `--previous-report <上一轮报告 JSON>`：只接受 delegate 自己产出、已有结论、范围相同的报告，读不到、结构不对或范围对不上都报固定码、退出 127、不启动模型。配合或首轮独立传入 `--decisions-file <已决取舍 JSON>`（`schema_version: 1`，限 `32 KiB` / `50` 条，`decision` 为 `rejected`/`accepted_tradeoff`/`deferred`）可透传已拍板取舍，避免重复对已决建议挑刺；其内容按不可信数据隔离，不能豁免代码实证 `blocking` 缺陷或让未修复的 `recheck` 变为 `resolved`。`--profile design` 按技术方案判据 `design-v1` 审查，阻断须指向参考文件（`--spec`/`--plan`）中存在的行；`--profile delivery` 按交付结果、信任边界与 4 条红线（`delivery-v2`）终检，并在复审时只核对上一轮阻断与补丁新引入的明确缺陷。调用 `--profile delivery` 时须在任务描述或 `--criterion` 中明确「信任边界（安全/门禁/持久化红线层 vs 本机单人工具/业务表层）」与「明确非目标（如不做历史非标兼容/自动猜测）」；遇低概率边缘阻断坚持减法/fail-fast 收窄优先，连续 2 轮仍有阻断即停下交人裁决。
- 模型用 `--model`；推理/限制参数按后端验证：Codex 支持 `--effort`（`none|minimal|low|medium|high|xhigh`）；AGY 支持 `--effort`（`low|medium|high|xhigh|max`）；Claude 拒绝 `--effort`，支持 `--max-turns`（默认 12）/`--max-budget-usd`（客户端估算）。参数错误先失败，不重试。无可靠模型或宿主证据时输出 `unknown`。
- Claude 当前仅 Mac 本机 CLI ≥2.1.295、Node ≥22.12.0、`srt` 0.0.79 和可用 GUI launchd 域；AGY 调用本机 `agy` CLI（可用 `DELEGATE_AGY_BIN` 指定绝对路径）并固定 `--mode plan --sandbox`；沿用原有认证，不安装、升级、登录或改全局配置。递归 delegate 被拒绝。
- Codex / AGY review 直接接收已校验有限文件内容（带行号）和摘要，序列化输入上限 1 MiB，超限分别报 `codex_inline_input_limit` / `agy_inline_input_limit`，不截断或分批。
- 返回共同报告（stdout）；退出 0 不等于无缺陷。权限拒绝、空/坏输出、部分覆盖、达限与失败不能当作通过；核对发现的触发条件、行号与证据。结论不授权修改、合并或交付。私有副本只认本次 stderr 的 `artifacts=` 路径，按需用 `sed -n` 读片段。帮助用 `delegate-help`，条件检查用 `delegate-doctor`。
