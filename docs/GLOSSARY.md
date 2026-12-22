# delegate 术语与字典（GLOSSARY）

> 本文件是 `delegate` 术语、接口枚举（对齐 [`plugins/delegate/interface.json`](../plugins/delegate/interface.json) `1.15`）、退出码、环境变量与诊断码的单一字典。
> **最后核对**：2026-12-22（基线提交 `3924d02`）

---

## 1. 后端与厂商映射

| `backend` | `vendor` | 支持 `review` | 支持 `run` / `--write` | 默认模型配置键（`config.json`） |
|---|---|---|---|---|
| `codex` | `openai` | 是 | 是 | `defaults.codex.{model, effort}` |
| `claude-code` | `anthropic` | 是 | 否 | `defaults.claude-code.{model}`（无 `effort`） |
| `agy` | `google` | 是 | 是 | `defaults.agy.{model, effort}` |

- 用户级 `review_backend`（接口 `defaults.reviewBackendKey`，1.14 起）：`codex` \| `claude-code` \| `agy`，仅在 review 省略显式 `--backend` 时生效；未配置为 `codex`。
- 用户级 `review_backend_by_host`（接口 `defaults.reviewBackendByHostKey`，1.15 起）：按 `--author-host` 映射目标后端的可选对象（键和值均为 `codex` \| `claude-code` \| `agy`）；优先级为显式 `--backend` > `review_backend_by_host[--author-host]` > `review_backend` > `codex`。
- `codex` 合法 `effort`：`none` \| `minimal` \| `low` \| `medium` \| `high` \| `xhigh`
- `agy` 合法 `effort`：`low` \| `medium` \| `high` \| `xhigh` \| `max`
- 模型/推理来源标记（`model_source` / `modelSource` / `effortSource`）：`explicit` \| `config` \| `host_default` \| `resumed`

---

## 2. `review` 接口枚举与限制

| 字段 / 概念 | 枚举值 / 约束 | 说明 |
|---|---|---|
| `schema_version` | `1` | 审查报告与内容结构版本 |
| `scope.fingerprint` | `blob-pairs-v1` | 仅 `commits` 模式输出，基于文件 from/to 对象对的 sha256 |
| `findings[].severity` | `blocking` \| `suggestion` | 缺省或不识别的值按 `blocking` 处理 |
| `profile` / 判据 | `default` (`severity-v1`) / `design` (`design-v1`) / `delivery` (`delivery-v2`) | `--profile design` 支持降级标记 |
| `downgraded` | `no_code_evidence` \| `second_round` | `design-v1` 专用降级理由 |
| `recheck` 状态 | `resolved` \| `unresolved` | `--previous-report`（上限 `1 MiB` / `100` 条）逐条核对上一轮阻断 |
| `decisions.dispositions` | `rejected` \| `accepted_tradeoff` \| `deferred` | `--decisions-file`（上限 `32 KiB` / `50` 条，`schema_version: 1`） |
| `reviewer.selection` | `cross_vendor` \| `same_vendor_fallback` \| `explicit` \| `none` | `--backend auto` 优先选异厂商，均不可用时输出 `no_reviewer_available` |
| 建议批量阈值 | `RECOMMENDED_MAX_REVIEW_FILES = 6` | 超过 6 个待审文件时在 `stderr` 与 `--dry-run` 输出切片预警 |
| 内联输入 / 报告上限 | `1 MiB`（`1,048,576` 字节） | Codex / AGY 审查内联 prompt 及子进程输出封顶 |
| 快照安全上限 | 单文件 `<= 2 MiB`、总计 `<= 8 MiB`、wire `<= 16 MiB`、文件数 `<= 256` | 防软链与目录穿越 |

---

## 3. `run` 接口枚举与限制

| 字段 / 概念 | 枚举值 / 约束 | 说明 |
|---|---|---|
| `run.result.schemaVersion`（结果文件顶层字段 `schema`） | `1` | 结果行格式：`delegate: result=<path>`（`interface.json` 声明键为 `schemaVersion`，`<runId>.result.json` 实际顶层键为 `schema: 1`） |
| `result.status` | `done` \| `needs-input` \| `timeout` \| `unmarked` \| `failed` \| `interrupted` \| `unreaped` \| `empty` | 开启 `--strict` 且缺首行 `DONE:` 时判 `unmarked` |
| 首行标记 | `DONE:` / `NEED_USER:` / `TIME_UP:` | 决定状态归类（`run_state.classify()`） |
| 可续跑状态 | `done` \| `needs-input` \| `timeout` | `--continue` 仅接受 `done`；禁止跨后端续跑 |
| `resumeCommand` | `codex resume <sid>` / `agy --conversation <sid>` | 仅可续跑且存在 `session_id` 时输出，经 `shlex.join` 转义 |
| 超时划分公式 | 默认 `540s`；`--timeout` 范围 `541..7200` | `wrapup = min(45, T // 6)`，`main = T - wrapup`，`threshold = max(main - 90, main // 2)` |
| `--authorized-by` | 文件上限 `64 KiB` | 须配合 `--write`，记录并校验整链 `file-sha256-across-chain` 与 `repository` |
| `--rules-file` | 上限 `16,384` 字节 | 放置于 delegate 前言之后 |
| 留存周期 | 日志 `50` 组；链状态 `14` 天 | 位于 `${TMPDIR:-/tmp}/delegate/` |

---

## 4. 退出码表

| 退出码 | 触发场景 |
|---|---|
| `0` | 正常完成（含 `--dry-run` 与 `doctor` 可用） |
| `1` | 通用失败、空答复、`unmarked` 或 `doctor` 读取 `config.json` 无效 |
| `64` | 参数错误、非 Git 目录、递归调用（`DELEGATE_REVIEW_DEPTH != 0`）或默认模型 `config.json` 无效 |
| `124` | 主运行或审查超时（`timeout` / `timed_out`） |
| `125` | 进程中止后直接子进程无法在 `5s` 内回收（`unreaped`） |
| `127` | 后端 CLI 缺失、版本/帮助参数探测失败或环境变量路径非法 |
| `128 + signum` | 被信号中止（如 `HUP=129`、`INT=130`、`TERM=143`，对应 `cancelled` / `interrupted`） |

---

## 5. 关键环境变量

| 变量名 | 说明 |
|---|---|
| `DELEGATE_TIMEOUT_SECONDS` | 缩短默认超时预算（默认 `540s`，仅当 `0 < v <= 540` 时生效） |
| `DELEGATE_CLAUDE_BIN` | 指定 `claude` 可执行文件绝对路径 |
| `DELEGATE_AGY_BIN` | 指定 `agy` 可执行文件绝对路径 |
| `DELEGATE_REVIEW_DEPTH` | 防递归再委托哨兵；子进程启动时统一设为 `1`，非 `0` 直接拒绝 |
| `DELEGATE_FIXTURE_REVIEWERS` | 离线测试专用 JSON，固定 `--backend auto` 各后端可用性探测结果 |
| `CODEX_HOME` | 覆盖 Codex 配置目录（默认 `~/.codex`，仅只读检查 `config.toml`） |
| `XDG_CONFIG_HOME` | 覆盖默认模型配置目录（默认 `~/.config/delegate/config.json`） |
| `TMPDIR` | 覆盖私有日志与快照根目录（默认 `/tmp`） |

---

## 6. 常见固定诊断码

| 诊断码 | 出处 | 含义 |
|---|---|---|
| `agy_cli_missing` / `agy_cli_invalid` | `agy_backend.py` | 找不到 `agy` 或 `DELEGATE_AGY_BIN` 非法 |
| `agy_version_probe_{failed,timeout,unavailable}` / `agy_help_probe_{failed,timeout,unavailable}` / `agy_flags_unsupported` | `agy_backend.py` | AGY CLI 版本/帮助探测失败、超时、不可用或缺少必需参数 |
| `claude_login_refresh_required` | `review_result.py` | Claude 登录令牌可能已过期，需在沙箱外刷新登录 |
| `codex_inline_input_limit` / `agy_inline_input_limit` | `review_execution.py` / `agy_backend.py` | 内联提示词超过 `1 MiB` 上限 |
| `codex_turn_failed` / `codex_output_schema_rejected` | `review_execution.py` | Codex 执行回合失败或拒绝 JSON Schema |
| `decisions_file_unreadable` / `decisions_file_invalid` | `review_decisions.py` | `--decisions-file` 不可读、为软链、超限或结构非法 |
| `previous_report_unreadable` / `previous_report_invalid` / `previous_report_scope_mismatch` | `review_recheck.py` | `--previous-report` 不可读、超 `1 MiB`、不符合合同或范围/历史不匹配 |
| `operation_not_permitted` | `delegate_defaults.py` | 读取用户级 `config.json` 触发沙箱 `EPERM` |
| `no_reviewer_available` | `interface.json` / `reviewer_select.py` | `--backend auto` 所有候选后端均不可用 |
| `structured_result_invalid` / `finding_invalid` | `review_result.py` | 模型返回值不满足 `CONTENT_SCHEMA` 或发现字段约束 |
| `location_not_verified_in_snapshot` | `review_result.py` | 发现引用的行号超出快照范围（自动置 `line: null`；非 `design` profile 下同时令 `verified=False` 并触发 `execution_status: "failed"` 与 `review_incomplete`） |
| `temporary_directory_overlaps_repository` / `log_directory_untrusted` | `review_execution.py` | 临时目录与仓库重叠或权限/属主不可信 |
