# 规格：agy-backend（Antigravity CLI 执行与审查后端）

简体中文 | [English](../docs/en/SPEC-agy-backend.md)

> **状态更新（`v0.21.0`，PR `#105`/`#106`）**：`--check`（`run_check` / `BACKENDS['agy']['check']`）与 `SessionStart` 冷启动探测（`--agy-session-start`）已于 `v0.21.0` 下线移除，当前三后端（Codex / Claude Code / AGY）均回归 CLI 原生只读/受限沙箱边界。以下保留原规格原文。

## 目标

将 Antigravity CLI（`agy`）接入为 `delegate` 的第三个显式执行后端（`--backend agy`），支持 `review` 只读审查、`run` 通用执行（含 `--write`、续跑、长任务、结果文件、检查与写入授权、规则片段）、`doctor --backend agy` 无模型体检，以及 `--backend auto --author-host ...` 三厂商（`openai` / `anthropic` / `google`）异厂商优先选审，实现 Claude Code、Codex 与 Antigravity（AGY）三方互调；接口升 `1.9`（纯增量）。

## 前置条件与环境变量

- 可执行文件默认从 `PATH` 解析 `agy`；可用 `DELEGATE_AGY_BIN` 指定绝对路径（必须为存在的可执行普通文件，否则 `agy_cli_invalid`，退出 127）。找不到报 `agy_cli_missing`，退出 127。
- 无模型预检（`agy_backend.check_detailed()`）逐项运行 `agy --version` 与 `agy --help`（每项 5 秒超时），核对版本号及必需标志（`--output-format`、`--json-schema`、`--mode`、`--sandbox`、`--conversation`）。因 `agy` 无无模型登录探针，认证与额度只在真实调用时由 `agy` 验证。

## 模型、推理档与默认配置

- `delegate_capabilities.BACKENDS['agy']`：`review`、`run`、`write`、`resume`、`result`、`continue`、`longRun`、`check`、`writeAuthorization`、`rules` 均为 `True`；选项为 `('--model', '--effort')`。
- `delegate_model.py`：识别 `gemini`／`gemini-*`（及 `google.` 前缀）；`codex` 拒绝 `claude` 与 `gemini`；`claude-code` 拒绝 `codex` 与 `gemini`；`agy` 拒绝 `codex`（`--model belongs to the other backend`）与 `opusplan`，允许 `gemini-*`、`claude-*` 与自定义 slug。
- `delegate_defaults.py`：`FIELDS['agy'] = ('model', 'effort')`；`agy` 的 `effort` 允许 `('low', 'medium', 'high', 'xhigh', 'max')`（`codex` 仍保留原 `EFFORTS`）。

## 只读审查（`delegate:review --backend agy`）

- 复用同一套 scoped review 上下文、`inline_prompt`（逐行带行号与 1 MiB 上限，超限报 `agy_inline_input_limit`）、`schema_for_context(context)` 与 `review_result` 校验（含 `--profile design` 与 `--previous-report` 复审）。
- 固定命令：`agy --mode plan --sandbox --output-format json --json-schema <schema.json>`（通过 stdin 传入 prompt；禁止与 `--disable-slash-commands` 混用，避免 `--mode plan` 被忽略）。
- 优先解析 `structured_output`，缺失时尝试将 `response` 作为 JSON 解析；失败保留固定诊断码（如 `agy_turn_failed`、`agy_result_invalid`、`output_limit`、`agy_execution_failed`）。

## 通用执行（`delegate:run --backend agy`）

- 仅在 Git 工作区运行；默认 `--mode plan --sandbox`（只读），显式 `--write`（或认可使用方带 `--authorized-by`）使用 `--mode auto --sandbox` 并输出 Git 验收块（失败不会自动回滚）。
- 完整支持 `--resumable`、`--resume <runId>`、`--continue <runId>`（底层通过 `-r <conversation_id>` 续接）、`--strict`、`--timeout`（541～7200）、`--check`、`--authorized-by`、`--rules-file`。
- 禁止跨后端续跑：`run_state.check_resume(..., backend=...)` 核对 `.state.json` 的 `backend` 字段（缺省视为 `codex`），不匹配返回 `backend mismatch` 并退出 64。
- 用量口径：`agy --output-format json` 每次返回当次 invocations 的用量（`input_tokens`、`output_tokens`、`cache_read_tokens`、`thinking_tokens`）；`run_state` 为 `agy` 记录 `usage.run` 并沿链累加得到 `usage.session`。

## 第二审查者选择（`--backend auto`）

- `reviewer_select.VENDORS = {'codex': 'openai', 'claude-code': 'anthropic', 'agy': 'google'}`。
- 优先按 `VENDORS` 顺序检查所有异厂商候选，首个通过预检即标 `cross_vendor`；仅当全部异厂商不可用才回退同厂商独立会话 `same_vendor_fallback`。
- `review_doctor.py --reviewers [--json]` 列出三家可用状态；仅当可用数量 `>= 2` 时 `hint = null`，`== 1` 时 `add_second_vendor`，`== 0` 时 `no_reviewer_available`。
