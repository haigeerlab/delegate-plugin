# 任务清单：review-decisions

计划：[plan.md](plan.md)；技术方案：[design.md](design.md)；规格：[spec/review-decisions.md](../../spec/review-decisions.md)。

- [x] Task 1：`review_decisions.py` 安全读取与 Schema 校验（TDD 先红后绿）
- [x] Task 2：提示词隔离、报告留痕与三后端一致（TDD 先红后绿）
- [x] Task 3：CLI 接入、预览与组合复审（TDD 先红后绿）
- [x] Task 4：接口 `1.12` 与验证套件注册（T4 路径）
- [x] Checkpoint 1（report）：免费全量验证全绿
- [x] Task 5：文档、命令与技能同步
- [x] Checkpoint 2（gate）：红线终检与人工确认（T4 PR 禁挂 `--auto`）

## 记录

- **2026-12-15（规格与方案起草）：** 已完成分支 `feat/review-decisions` 创建、中英文能力图更新、`spec/review-decisions.md` + `docs/en/SPEC-review-decisions.md` 规格定稿与 `tasks/review-decisions/{design,plan,todo}.md` 编写。
- **2026-12-15（Task 1，先红后绿）：** 新增 `plugins/delegate/tests/test-review-decisions.py`（5 tests 先红：`ModuleNotFoundError`），随后实现 `plugins/delegate/scripts/review_decisions.py`（`os.lstat` + `O_NOFOLLOW | O_NONBLOCK` + `os.fstat`、32 KiB / 50 条上限、禁 NUL/非 UTF-8/重复键/未知键、`decisions_file_unreadable` / `decisions_file_invalid` 固定诊断码），重跑 5 tests 全绿。
- **2026-12-15（Task 2，先红后绿）：** 在 `test-review-context.py`、`test-review-result.py`、`test-review-execution.py`、`test-claude-review.py` 新增失败测试并确认红，随后实现 `review_context.py`（`DECISIONS_INSTRUCTION` 与 `task_prompt()` 条件注入、过滤 `decisions_source`）与 `review_result.py`（`base_report()` 顶层 `decisions` 留痕）。四套分别通过（33 / 54 / 24 / 23 tests OK）。
- **2026-12-15（Task 3，先红后绿）：** 在 `test-review-cli.py`、`test-review-recheck.py`、`test-agy-backend.py` 补充失败测试并确认红，随后在 `delegate_cli.py` 接入 `--decisions-file` 解析、加载与 `--dry-run` 预览字段。三套分别通过（47 / 22 / 14 tests OK）。
- **2026-12-15（Task 4，先红后绿）：** 先更新 `test-interface.py` 与 `scripts/tests/test-validation-discovery.py` 确认红，再更新 `plugins/delegate/interface.json`（`1.11` → `1.12`，新增 `review.decisions`）与 `scripts/validate.sh`（注册 `review-decisions`，共 39 套）。两套分别通过（14 / 7 tests OK）。
- **2026-12-15（Checkpoint 1 & Task 5）：** 同步 `plugins/delegate/commands/review.md`（仅 `argument-hint`）、`plugins/delegate/skills/delegate-review/SKILL.md`、`plugins/delegate/README.md` / `README.en.md`、`README.md` / `README.en.md`、`spec/integration-interface.md` / `docs/en/SPEC-integration-interface.md` 与 `docs/releases/unreleased.md` / `docs/en/releases/unreleased.md`。`test-command-migration.py`（2 tests）、`test-release-prepare.py`（21 tests）、`claude plugin validate`（根与插件目录）与全量 `PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh`（39 套）全部通过，输出 `validate: ok`。
- **2026-12-15（Checkpoint 2）：** 独立只读 `code-reviewer` 红线终检返回 **APPROVE（`0 blocking`，2 条 `suggestion`）**；已采纳补充 `os.O_NONBLOCK` 并重跑全量 `scripts/validate.sh`、`claude plugin validate` 与 `git diff --check` 复核。`plugins/delegate/interface.json` 属 T4 路径，等待用户确认后执行提交、推送与开 PR（禁挂 `--auto`）。
