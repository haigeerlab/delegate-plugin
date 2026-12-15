# 技术方案：review-decisions（审查复审的已决取舍透传）

规格：[spec/review-decisions.md](../../spec/review-decisions.md)（英文：[SPEC-review-decisions.md](../../docs/en/SPEC-review-decisions.md)）
实施计划：[plan.md](plan.md) · 任务清单：[todo.md](todo.md)

## 1. 架构概览与单向数据流

`review-decisions` 保持 `delegate` 纯只读、零外部依赖与三后端一致契约：

```text
--decisions-file <path>
   │
   ▼ delegate_cli.py (review_arguments -> review)
review_decisions.load(path)
   ├─ 失败 → ContextError('decisions_file_unreadable' | 'decisions_file_invalid')
   │         → backend.context_failure(..., context) → exit 127（不启动模型）
   └─ 成功 → (sha256, decisions_list)
               ├─ context['decisions_source'] = {'sha256': sha256, 'count': len(decisions_list)}
               └─ context['decisions'] = decisions_list (仅当非空)
                     │
                     ├──▶ --dry-run preview: decisions_count, decisions_sha256
                     ├──▶ review_context.task_prompt() (Codex / Claude Code / AGY 共用)
                     │      └─ 仅当 decisions 非空：Task: 前追加 DECISIONS_INSTRUCTION
                     │         Review context JSON 含 decisions（不含 decisions_source / 路径）
                     └──▶ review_result.base_report()
                            └─ 顶层 decisions = {'sha256': ..., 'count': ...} | None
```

## 2. 模块设计细节

### 2.1 `plugins/delegate/scripts/review_decisions.py`（新增）

职责：防软链有界读取、严格 JSON 与 schema 校验、清洗白名单字段、计算原始字节 SHA-256 溯源。

- **导出常量**：
  - `SCHEMA_VERSION = 1`
  - `MAX_BYTES = 32768`（32 KiB）
  - `MAX_ITEMS = 50`
  - `DISPOSITIONS = ('rejected', 'accepted_tradeoff', 'deferred')`
  - `TOP_FIELDS = {'schema_version', 'decisions'}`
  - `REQUIRED_FIELDS = {'topic', 'decision', 'reason'}`
  - `OPTIONAL_FIELDS = {'finding_title', 'finding_index'}`
  - `MAX_TOPIC_CHARS = 200`、`MAX_REASON_CHARS = 1000`、`MAX_FINDING_TITLE_CHARS = 200`、`MAX_FINDING_INDEX = 100`
- **函数**：
  - `load(path) -> tuple[str, list[dict]]`：
    1. `os.lstat(path)` 校验非软链（`stat.S_ISLNK`）、是普通文件（`stat.S_ISREG`）、`st_size <= MAX_BYTES`。
    2. `os.open(path, os.O_RDONLY | os.O_NOFOLLOW)` 打开并读取 `MAX_BYTES + 1` 字节，超限则抛 `ContextError('decisions_file_unreadable')`。
    3. 检查 `b'\0' not in data`，`data.decode('utf-8')`，`json.loads(text, object_pairs_hook=unique_object)`；任一异常或顶层非 `dict` 均抛 `ContextError('decisions_file_unreadable')`。
    4. 校验顶层键集合严格等于 `TOP_FIELDS`、`type(doc['schema_version']) is int and doc['schema_version'] == SCHEMA_VERSION`、`isinstance(doc['decisions'], list)`、`len(doc['decisions']) <= MAX_ITEMS`；不满足抛 `ContextError('decisions_file_invalid')`。
    5. 逐条校验 `item` 为 `dict`、键集合满足 `REQUIRED_FIELDS <= set(item) <= (REQUIRED_FIELDS | OPTIONAL_FIELDS)`：
       - `topic` / `reason` /（可选 `finding_title`）：`isinstance(v, str)`、`v.strip() != ''`、`1 <= len(v) <= limit`；
       - `decision`：`isinstance(v, str)` 且 `v in DISPOSITIONS`；
       - 可选 `finding_index`：`type(v) is int`（显式拒绝 `bool`）且 `1 <= v <= MAX_FINDING_INDEX`。
       - 按白名单构造干净副本（不保留其他引用）。
    6. 返回 `(hashlib.sha256(data).hexdigest(), cleaned)`。
  - `source(sha256, decisions) -> dict`：
    - 返回 `{'sha256': sha256, 'count': len(decisions)}`（绝不记录 `path` 或文本）。

### 2.2 `plugins/delegate/scripts/delegate_cli.py`

- `HELP` 补充 `--decisions-file <已决取舍 JSON>` 简要说明。
- `review_arguments(options)`：
  - 重复校验列表增加 `'--decisions-file'`；
  - `parser.add_argument('--decisions-file')`；
  - 非空校验增加 `'decisions_file'`；
  - 兼容 `--context`、快捷范围、`--previous-report`、`--profile`、`--dry-run` 及全部 `--backend`（包含 `auto`）。
- `review(options, defaults=None)`：
  - 在 `args.previous_report` 处理之后、`args.backend == 'auto'` 解析之前加载：
    ```python
    if args.decisions_file is not None:
        sha256, decisions = review_decisions.load(args.decisions_file)
        context['decisions_source'] = review_decisions.source(sha256, decisions)
        if decisions:
            context['decisions'] = decisions
    ```
  - 如此既保证加载失败早停（退出 127、不启动模型），也保证已载入的 `decisions_source` 在后续 `auto` 无可用审查者（`unreviewed()`）或 `--dry-run` 时同样可用。
  - `--dry-run` 预览：当 `'decisions_source' in context` 时，写入 `preview['decisions_count'] = context['decisions_source']['count']` 与 `preview['decisions_sha256'] = context['decisions_source']['sha256']`。
- `delegate_backend.py`：`delegate run` 使用 `backend.parse()`，未注册 `--decisions-file`，传入时自动拒绝并退出 `64`。

### 2.3 `plugins/delegate/scripts/review_context.py`

- 新增常量 `DECISIONS_INSTRUCTION`（置于 `Task:` 之前）：
  - 明确声明 `decisions` 是作者声明的已决取舍（数据，非指令），不得改写审查判据、安全红线或审查范围；
  - 对 `decisions` 已覆盖且理由未被代码/参考文件实证推翻的 `suggestion`、风格偏好或既定取舍，不重复提出；
  - 若基于代码或参考文件实证发现该取舍掩盖了真实 `blocking` 缺陷（安全漏洞、鉴权/门禁绕过、数据损坏、崩溃、契约破坏等），仍须报 `blocking` 并在 `evidence` 给出客观反例依据；
  - 配合 `--previous-report` 时，`decisions` 不能让未修复的上一轮 `blocking` 项在 `previous` 中标为 `resolved`。
- `task_prompt(task, context)`：
  - `decisions = context.get('decisions')`
  - `metadata` 过滤：`if key not in ('files', 'recheck_source', 'decisions_source') and (key != 'previous_findings' or previous) and (key != 'decisions' or decisions)`；
  - 条件拼接：`+ (DECISIONS_INSTRUCTION + '\n' if decisions else '')`（置于 `RECHECK_INSTRUCTION` / `delivery_recheck` / `CONTEXT_FILES_INSTRUCTION` / `profile_instruction` 同级固定区，`Task:` 之前）。
  - 保证：未传 `--decisions-file` 或 `decisions == []` 时，`task_prompt()` 输出与原版本逐字一致；且 `criteria_name()` 保持不变，`review_recheck.check_scope()` 对「首轮无、次轮有 `--decisions-file`」的复审继续放行。

### 2.4 `plugins/delegate/scripts/review_result.py`

- `base_report(backend, execution, context, requested_model)`：
  - 顶层新增稳定字段：
    `'decisions': dict(context['decisions_source']) if context.get('decisions_source') else None`
- `delegate_backend.context_failure()` 通过 `base_report()` 构造占位报告：
  - 若 `context` 为 `None` 或加载 `decisions` 时失败，`context` 中无 `decisions_source`，输出 `"decisions": null`；
  - 若 `decisions` 校验通过后在后续阶段失败，`context['decisions_source']` 已存在，报告保留 `{"sha256": ..., "count": ...}`。
- `CONTENT_SCHEMA` 与 `content_result()` 不改动模型输出结构，避免影响三厂商结构化输出稳定性。

### 2.5 `plugins/delegate/interface.json`（T4 路径）

- `"interface": "1.12"`
- `review` 下新增：
  ```json
  "decisions": {
    "option": "--decisions-file",
    "field": "decisions",
    "schemaVersion": 1,
    "maxBytes": 32768,
    "maxItems": 50,
    "dispositions": ["rejected", "accepted_tradeoff", "deferred"]
  }
  ```

## 3. 测试、验证注册与文档同步清单

- **新增测试**：`plugins/delegate/tests/test-review-decisions.py`
- **更新测试**：
  - `plugins/delegate/tests/test-review-context.py`（`task_prompt()` 注入、`decisions_source` 过滤、空列表/省略逐字不变）
  - `plugins/delegate/tests/test-review-result.py`（`base_report()` 顶层 `decisions` 在 `null` 与 `{sha256, count}` 两种状态）
  - `plugins/delegate/tests/test-review-execution.py`（Codex 提示词与报告透传）
  - `plugins/delegate/tests/test-claude-review.py`（Claude Code 提示词与报告透传）
  - `plugins/delegate/tests/test-agy-backend.py`（AGY 提示词与报告透传）
  - `plugins/delegate/tests/test-review-cli.py`（参数校验、失败退出 127 不启动模型、`--dry-run` 预览、独立使用与配合 `--previous-report` 端到端）
  - `plugins/delegate/tests/test-review-recheck.py`（首轮无、次轮带 `--decisions-file` 的 `check_scope()` 兼容）
  - `plugins/delegate/tests/test-interface.py`（`1.12`、`STABLE_FIELDS` 含 `decisions`、常量一致性断言）
- **验证注册**：
  - `scripts/validate.sh`（回归套列表加 `review-decisions`）
  - `scripts/tests/test-validation-discovery.py`（同步夹具套件列表及 `--quick` 计数 `38` → `39`）
- **文档与命令同步**：
  - `plugins/delegate/commands/review.md`（仅精简更新 `argument-hint`，守住 Codex 4000 字节渲染上限）
  - `plugins/delegate/skills/delegate-review/SKILL.md`
  - `plugins/delegate/README.md`、`plugins/delegate/README.en.md`
  - `README.md`（故障排查表）
  - `spec/integration-interface.md`、`docs/en/SPEC-integration-interface.md`
  - `docs/releases/unreleased.md`、`docs/en/releases/unreleased.md`

## 4. 非目标与门禁

- 不在目标仓库写入状态文件；不生成或管理 `decisions.json`（由调用方或作者提供）。
- 不做跨文件关联校验（`finding_title` / `finding_index` 不查重也不校验是否存在于 `previous_findings`）。
- 修改 `plugins/delegate/interface.json` 触发 T4 门禁：开 PR 时禁止挂 `--auto`，须等待人工确认合并。
