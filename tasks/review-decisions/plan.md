# 实施计划：review-decisions

日期：2026-12-15。规格：[spec/review-decisions.md](../../spec/review-decisions.md)；技术方案：[design.md](design.md)；任务清单：[todo.md](todo.md)。

## 架构决定

- **校验与提示词隔离。** 新增独立模块 `review_decisions.py` 负责防软链有界读取、严格 JSON 校验与 SHA-256 溯源；提示词统一经 `review_context.task_prompt()` 在 `Task:` 之前注入 `DECISIONS_INSTRUCTION` 并在 `Review context` 中以 JSON 数据呈现 `decisions`（剔除 `decisions_source` 与本机路径）。
- **三后端共用契约。** `codex`（`review_execution.py`）、`claude-code`（`claude_review.py`）与 `agy`（`agy_backend.py`）均共用 `delegate_cli.py`、`review_context.py` 与 `review_result.base_report()`，确保行为与报告结构 100% 一致。
- **兼容性与门禁。** 不改动 `CONTENT_SCHEMA` 与 `criteria` 名称；不传 `--decisions-file` 或传入空列表时提示词逐字不变。`plugins/delegate/interface.json` 升 `1.11` → `1.12` 属于 T4 路径，PR 不挂 `--auto`。
- **TDD 先红后绿。** 每个行为切片均先写/补失败测试并确认红，再实现最小代码转绿。

## 顺序与依赖

```text
Task 1 (review_decisions.py) → Task 2 (review_context.py + review_result.py + 3后端测试)
→ Task 3 (delegate_cli.py + 端到端/recheck测试) → Task 4 (interface.json 1.12 + validate 注册)
→ Checkpoint 1（report：全量免费验证全绿）→ Task 5（文档、命令与双语同步）
→ Checkpoint 2（gate：独立红线终检 + 人工复审，确认后开 PR 并等待 T4 人工合并）
```

## Task 1：`review_decisions.py` 安全读取与 Schema 校验

**描述：** 先写 `plugins/delegate/tests/test-review-decisions.py` 覆盖 RD-01、RD-02、RD-03（读取防护、32 KiB / 50 条限额、封闭枚举、必填/可选字段边界、空列表、SHA-256 溯源、错误不泄漏路径/原文），确认红后再实现 `plugins/delegate/scripts/review_decisions.py`。

**验收条件：** RD-01、RD-02、RD-03 全部通过。

**验证：** `python3 -B plugins/delegate/tests/test-review-decisions.py`

**依赖：** 无。**文件：** `plugins/delegate/scripts/review_decisions.py`、`plugins/delegate/tests/test-review-decisions.py`。**规模：** M。

## Task 2：提示词隔离、报告留痕与三后端一致

**描述：** 先在 `test-review-context.py`、`test-review-result.py`、`test-review-execution.py`、`test-claude-review.py`、`test-agy-backend.py` 新增失败测试（RD-04、RD-05），确认红后再改 `plugins/delegate/scripts/review_context.py`（`DECISIONS_INSTRUCTION` 与 `task_prompt()`）和 `plugins/delegate/scripts/review_result.py`（`base_report()` 顶层 `decisions`）。

**验收条件：** RD-04（三后端在 `default`/`design`/`delivery` 下提示词均在 `Task:` 前带 `DECISIONS_INSTRUCTION`，省略或空列表时逐字不变）、RD-05（报告顶层 `decisions` 为 `null` 或 `{sha256, count}`）。

**验证：** `python3 -B plugins/delegate/tests/test-review-context.py`、`test-review-result.py`、`test-review-execution.py`、`test-claude-review.py`、`test-agy-backend.py`

**依赖：** Task 1。**文件：** `plugins/delegate/scripts/review_context.py`、`plugins/delegate/scripts/review_result.py` 及上述 5 个测试文件。**规模：** M。

## Task 3：CLI 接入、预览与组合复审

**描述：** 先在 `test-review-cli.py` 与 `test-review-recheck.py` 补全失败测试（RD-06、RD-07、失败退出 127 不启动模型），确认红后再改 `plugins/delegate/scripts/delegate_cli.py`。

**验收条件：** RD-06（首轮独立、配合 `--previous-report`、首轮无次轮有兼容 `check_scope()`）、RD-07（重复/空值/`run` 退出 64、`--dry-run` 含 `decisions_count` 与 `decisions_sha256`）。

**验证：** `python3 -B plugins/delegate/tests/test-review-cli.py`、`test-review-recheck.py`

**依赖：** Task 2。**文件：** `plugins/delegate/scripts/delegate_cli.py`、`plugins/delegate/tests/test-review-cli.py`、`plugins/delegate/tests/test-review-recheck.py`。**规模：** M。

## Task 4：接口 `1.12` 与验证套件注册

**描述：** 先更新 `plugins/delegate/tests/test-interface.py`（`interface == '1.12'`、`review.decisions`、`STABLE_FIELDS` 含 `decisions`）与 `scripts/tests/test-validation-discovery.py`（套件计数 `38` → `39`），确认红后再更新 `plugins/delegate/interface.json` 与 `scripts/validate.sh`。

**验收条件：** RD-08、`test-validation-discovery.py`、`claude plugin validate .`、`claude plugin validate ./plugins/delegate` 全部通过。

**验证：** `python3 -B plugins/delegate/tests/test-interface.py`、`python3 -B scripts/tests/test-validation-discovery.py`、`claude plugin validate .`、`claude plugin validate ./plugins/delegate`

**依赖：** Task 3。**文件：** `plugins/delegate/interface.json`、`plugins/delegate/tests/test-interface.py`、`scripts/validate.sh`、`scripts/tests/test-validation-discovery.py`。**规模：** S。

## Checkpoint 1（report）：免费全量验证全绿

运行 `PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh`、`claude plugin validate .`、`claude plugin validate ./plugins/delegate` 与 `git diff --check`，记录结果至 `todo.md` 后继续。

## Task 5：文档、命令与技能同步

**描述：** 同步更新 `plugins/delegate/commands/review.md`（仅 `argument-hint`，通过 `test-command-migration.py` 4000 字节检查）、`plugins/delegate/skills/delegate-review/SKILL.md`、`plugins/delegate/README.md`、`plugins/delegate/README.en.md`、`README.md`（故障排查表）、`spec/integration-interface.md`、`docs/en/SPEC-integration-interface.md`、`docs/releases/unreleased.md`、`docs/en/releases/unreleased.md`。

**验收条件：** RD-09（`test-command-migration.py`、`check-local-paths.sh`、`git diff --check` 通过），RD-10（全量 `scripts/validate.sh` 绿）。

**验证：** `python3 -B plugins/delegate/tests/test-command-migration.py`、`PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh`、`git diff --check`

**依赖：** Checkpoint 1。**文件：** 上述文档与命令文件。**规模：** S。

## Checkpoint 2（gate）：红线终检与人工确认

1. 派发只读红线终检（明写信任边界与非目标），确认 0 blocking；
2. 向用户交付完整变更摘要、验证实证与 T4 提醒；经用户确认后执行本地提交、推送、开 PR（不挂 `--auto`），等待用户确认放行合并。
