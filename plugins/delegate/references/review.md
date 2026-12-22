# Delegate Review 参考细则

通过 `delegate-exec.sh review` 对明确范围执行只读审查，支持 `codex`、`claude-code`、`agy` 与 `auto`。

定位插件根目录（优先 `${PLUGIN_ROOT}`，其次 `${CLAUDE_PLUGIN_ROOT}`，否则若从工作区或源码加载则取本文件上两级目录，或回退 `~/.gemini/config/plugins/delegate`）：

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" review [选项] -- "<任务>"
```

## 范围与互斥规则

- 常用范围：`--paths <仓库根相对路径>` 可重复，`--exclude`、`--spec`、`--plan`、`--criterion` 可重复；模块加 `--module <名称>`。
- 纯路径/模块默认读取 `HEAD`，排除未提交内容并展示工作区改动；需要工作区版本须明确 `--changes staged|unstaged|working-tree`（仅 `working-tree` 可加 `--include-untracked`）。`--repo` 可指定目标 Git 工作区。
- 固定 diff 用 `--base <提交> [--head <提交>]`（`head` 默认 `HEAD`），不能与 `--changes` 混用。未指定 `--paths` 的 diff 只选该比较的变更文件，不全项目扫描；空比较不启动模型。缺范围先报告，不自行添加 `.`、整个项目或未跟踪文件。
- 高级 `--context <JSON>` 复用严格范围合同，与快捷范围参数互斥。
- `--dry-run` 只做无模型输入预览：列出基准、文件摘要、排除/未审范围、未提交改动策略、权限与停止条件；不检查后端认证、不写审查产物，不代表审查通过。

## 复审、已决取舍与审查档位

- **复审（`--previous-report <JSON>`）**：只接受 delegate 自己产出、已有结论、范围相同的报告；读不到、结构不对或范围对不上都报固定码、退出 127、不启动模型。
- **已决取舍透传（`--decisions-file <JSON>`）**：`schema_version: 1`，限 `32 KiB` / `50` 条，`decision` 为 `rejected`/`accepted_tradeoff`/`deferred`；按不可信数据注入以防重复挑刺，但不能豁免代码实证 `blocking` 缺陷或让未修复的 `recheck` 变为 `resolved`。
- **方案档（`--profile design`）**：按 `design-v1` 审查，阻断须指向 `--spec`/`--plan` 参考文件中存在的行，否则降为 `suggestion`（`no_code_evidence`）；第二轮复审仅核对上一轮。
- **交付终检档（`--profile delivery`）**：按 `delivery-v2` 审查 4 条红线。调用时须在任务或 `--criterion` 中明确「信任边界」与「明确非目标」；低概率边缘阻断以减法/fail-fast 收窄优先，连续 2 轮仍有阻断即停下交人裁决。若核查后无源码或运行实证支撑的缺陷，返回空 `findings`（0 blocking、0 suggestion）属合法健康默认结论，严禁为凑数硬编建议。

## 后端参数与输出纪律

- 省略 `--backend` 时按共享用户配置 `review_backend_by_host[--author-host]` 或 `review_backend` 选择（未配置为 `codex`），支持 `codex`、`claude-code`、`agy`、`auto`（配合 `--author-host codex|claude-code|agy` 优先异厂商）；不混用模型/专属参数，不在失败时换后端。
- 模型用 `--model`。Codex 支持 `--effort`（`none|minimal|low|medium|high|xhigh`）；AGY 支持 `--effort`（`low|medium|high|xhigh|max`）；Claude 拒绝 `--effort`，支持 `--max-turns`（默认 12）/`--max-budget-usd`（客户端估算）。参数错误先失败，不重试。无可靠证据时输出 `unknown`。
- Claude 调用本机 CLI ≥2.1.295 原生只读边界（`--safe-mode` + 只读 `Read` 与进程组清理）；AGY 调用本机 `agy` CLI（可用 `DELEGATE_AGY_BIN` 指定绝对路径）并固定 `--mode plan --sandbox`；均沿用原有认证，拒绝递归 delegate。
- Codex / AGY review 直接接收有限文件内容（带行号）与摘要，序列化输入上限 1 MiB，超限分别报 `codex_inline_input_limit` / `agy_inline_input_limit`，不截断或分批。
- 共同报告由 stdout 输出；退出 0 不等于无缺陷（需核对 `execution_status`、`review_outcome`、触发条件、行号与证据）；结论不授权修改、合并或交付。私有副本只认 stderr 的 `artifacts=` 路径，按需用 `sed -n` 读片段。
