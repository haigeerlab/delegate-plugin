# 未发布变更

简体中文 | [English](../en/releases/unreleased.md)

<!-- 发版前，在下面「已归入……」那段之后按 CONTRIBUTING.md「发版」一节的格式写：标题注释行、本次变更小节、## 影响面、## 验证与已知限制；scripts/release-prepare.sh 据此生成发行说明。 -->

v0.6.0 之后的 run 超时保留进度（接口 1.2）与写模式不再写入 Codex 项目信任已归入 [v0.7.0 版本说明](v0.7.0.md)；v0.7.0 之后的中止时回收 Codex 起的命令已归入 [v0.7.1 版本说明](v0.7.1.md)；v0.7.1 之后的接口 1.3（结果文件、接着派任务、长任务、检查与写入授权、规则片段）已归入 [v0.8.0 版本说明](v0.8.0.md)；v0.8.0 之后的文档补齐已归入 [v0.8.1 版本说明](v0.8.1.md)；v0.8.1 之后的 run 命令说明修正已归入 [v0.8.2 版本说明](v0.8.2.md)。v0.8.2 之后的使用者文档补齐已归入 [v0.8.3 版本说明](v0.8.3.md)。v0.8.3 之后的无提交仓库专用诊断码已归入 [v0.8.4 版本说明](v0.8.4.md)。v0.8.4 之后的 Codex 审查 schema 修复与失败原因诊断已归入 [v0.8.5 版本说明](v0.8.5.md)。v0.8.5 之后的沙箱证书信任已归入 [v0.8.6 版本说明](v0.8.6.md)。v0.8.6 之后的审查报告补丁指纹（接口 1.4）已归入 [v0.9.0 版本说明](v0.9.0.md)。v0.9.0 之后的审查发现严重程度与复审对照上一轮（接口 1.5）已归入 [v0.10.0 版本说明](v0.10.0.md)。v0.10.0 之后的快照审查的复审（接口 1.6）已归入 [v0.11.0 版本说明](v0.11.0.md)。v0.11.0 之后的技术方案审查与第二审查者（接口 1.7）已归入 [v0.12.0 版本说明](v0.12.0.md)。v0.12.0 之后的参考文件不再要求报告覆盖已归入 [v0.12.1 版本说明](v0.12.1.md)。v0.12.1 之后的审查失败定位诊断已归入 [v0.12.2 版本说明](v0.12.2.md)。v0.12.2 之后的修复 Claude Code 后端审查在 macOS 上必然失败已归入 [v0.12.3 版本说明](v0.12.3.md)。v0.12.3 之后的doctor 子命令与 Claude Code 探测期限放宽已归入 [v0.12.4 版本说明](v0.12.4.md)。v0.12.4 之后的Claude 登录令牌过期时给出恢复提示已归入 [v0.12.5 版本说明](v0.12.5.md)。v0.12.5 之后的审查命令写明报告取 stdout已归入 [v0.12.6 版本说明](v0.12.6.md)。v0.12.6 之后的按后端配置默认模型（接口 1.8）已归入 [v0.13.0 版本说明](v0.13.0.md)。v0.13.0 之后的审查不再带进被全局忽略的未跟踪文件已归入 [v0.13.1 版本说明](v0.13.1.md)。v0.13.1 之后的事先写入授权认可 autopilot-hub已归入 [v0.13.2 版本说明](v0.13.2.md)。v0.13.2 之后的第一版 Antigravity（AGY）原生插件支持已归入 [v0.14.0 版本说明](v0.14.0.md)。v0.14.0 之后的新增 --backend agy 执行与审查后端（三宿主全互调，接口 1.9）已归入 [v0.15.0 版本说明](v0.15.0.md)。v0.15.0 之后的接入 autopilot-hub 自动合并与三宿主本机发版校验已归入 [v0.16.0 版本说明](v0.16.0.md)。v0.16.0 之后的 `--profile delivery` 交付红线终审与仓库维护瘦身已归入 [v0.17.0 版本说明](v0.17.0.md)。v0.17.0 之后的外接交付登记、Codex 清单与三宿主稳健运行及工具链 CI 门禁已归入 [v0.18.0 版本说明](v0.18.0.md)；v0.18.0 之后的 `delivery-v2` 防过度设计终检与接口 1.11 升级已归入 [v0.19.0 版本说明](v0.19.0.md)。v0.19.0 之后的未发布变更见下。历史验收记录保留其发生时的版本和状态，不追认历史批准。

<!-- release-title: 审查复审支持 --decisions-file 已决取舍透传（接口 1.12） -->

## 接口 1.12 与 `--decisions-file` 已决取舍透传

- **新增 `--decisions-file <JSON>`**：`/delegate:review` 新增 `--decisions-file` 参数（支持 `codex`、`claude-code`、`agy` 与 `--backend auto`），既可首轮独立传入也可配合 `--previous-report` 复审；`delegate run` 拒绝该参数。
- **防软链与不可信数据隔离**：新增 `review_decisions.py` 执行 `os.lstat` + `O_NOFOLLOW` + `fstat` 有界读取（上限 `32 KiB` / `50` 条）、禁 NUL/重复键/未知键、`decision` 封闭枚举（`rejected` / `accepted_tradeoff` / `deferred`），失败输出固定码 `decisions_file_unreadable` / `decisions_file_invalid` 并退出 `127`。提示词仅在非空时在 `Task:` 前注入 `DECISIONS_INSTRUCTION`，明确为不可信数据且不豁免代码实证 `blocking` 缺陷或未修复 `recheck`。
- **报告溯源与接口 `1.12`**：审查报告（`schema_version: 1`）顶层新增稳定字段 `decisions`（`null` 或 `{sha256, count}`），`--dry-run` 预览新增 `decisions_count` 与 `decisions_sha256`；`plugins/delegate/interface.json` 纯增量升级至 `1.12`。

## 影响面

- `/delegate:review`、`/delegate:run`、`/delegate:doctor`、`/delegate:help` 及三宿主互调完全向后兼容；不传 `--decisions-file`（或列表为空）时，三种 profile（`default`/`design`/`delivery`）提示词与原行为不变。

## 验证与已知限制

- 已通过离线全量验证 `scripts/validate.sh`（含 `test-review-decisions.py`、`test-review-context.py`、`test-review-result.py`、`test-review-execution.py`、`test-claude-review.py`、`test-agy-backend.py`、`test-review-cli.py`、`test-interface.py`）、`claude plugin validate` 与 `git diff --check`；真实模型在三厂商下遵循 `DECISIONS_INSTRUCTION` 的实跑准确率待试点阶段观察。
