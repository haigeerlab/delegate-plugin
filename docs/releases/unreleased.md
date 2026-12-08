# 未发布变更

简体中文 | [English](../en/releases/unreleased.md)

<!-- 发版前，在下面「已归入……」那段之后按 CONTRIBUTING.md「发版」一节的格式写：标题注释行、本次变更小节、## 影响面、## 验证与已知限制；scripts/release-prepare.sh 据此生成发行说明。 -->

v0.6.0 之后的 run 超时保留进度（接口 1.2）与写模式不再写入 Codex 项目信任已归入 [v0.7.0 版本说明](v0.7.0.md)；v0.7.0 之后的中止时回收 Codex 起的命令已归入 [v0.7.1 版本说明](v0.7.1.md)；v0.7.1 之后的接口 1.3（结果文件、接着派任务、长任务、检查与写入授权、规则片段）已归入 [v0.8.0 版本说明](v0.8.0.md)；v0.8.0 之后的文档补齐已归入 [v0.8.1 版本说明](v0.8.1.md)；v0.8.1 之后的 run 命令说明修正已归入 [v0.8.2 版本说明](v0.8.2.md)。v0.8.2 之后的使用者文档补齐已归入 [v0.8.3 版本说明](v0.8.3.md)。v0.8.3 之后的无提交仓库专用诊断码已归入 [v0.8.4 版本说明](v0.8.4.md)。v0.8.4 之后的 Codex 审查 schema 修复与失败原因诊断已归入 [v0.8.5 版本说明](v0.8.5.md)。v0.8.5 之后的沙箱证书信任已归入 [v0.8.6 版本说明](v0.8.6.md)。v0.8.6 之后的审查报告补丁指纹（接口 1.4）已归入 [v0.9.0 版本说明](v0.9.0.md)。v0.9.0 之后的审查发现严重程度与复审对照上一轮（接口 1.5）已归入 [v0.10.0 版本说明](v0.10.0.md)。v0.10.0 之后的快照审查的复审（接口 1.6）已归入 [v0.11.0 版本说明](v0.11.0.md)。v0.11.0 之后的技术方案审查与第二审查者（接口 1.7）已归入 [v0.12.0 版本说明](v0.12.0.md)。v0.12.0 之后的参考文件不再要求报告覆盖已归入 [v0.12.1 版本说明](v0.12.1.md)。v0.12.1 之后的审查失败定位诊断已归入 [v0.12.2 版本说明](v0.12.2.md)。v0.12.2 之后的修复 Claude Code 后端审查在 macOS 上必然失败已归入 [v0.12.3 版本说明](v0.12.3.md)。v0.12.3 之后的doctor 子命令与 Claude Code 探测期限放宽已归入 [v0.12.4 版本说明](v0.12.4.md)。v0.12.4 之后的Claude 登录令牌过期时给出恢复提示已归入 [v0.12.5 版本说明](v0.12.5.md)。v0.12.5 之后的审查命令写明报告取 stdout已归入 [v0.12.6 版本说明](v0.12.6.md)。v0.12.6 之后的按后端配置默认模型（接口 1.8）已归入 [v0.13.0 版本说明](v0.13.0.md)。v0.13.0 之后的审查不再带进被全局忽略的未跟踪文件已归入 [v0.13.1 版本说明](v0.13.1.md)。v0.13.1 之后的事先写入授权认可 autopilot-hub已归入 [v0.13.2 版本说明](v0.13.2.md)。v0.13.2 之后的第一版 Antigravity（AGY）原生插件支持已归入 [v0.14.0 版本说明](v0.14.0.md)。v0.14.0 之后的未发布变更见下。历史验收记录保留其发生时的版本和状态，不追认历史批准。

<!-- release-title: 新增 --backend agy 执行与审查后端（三宿主全互调，接口 1.9） -->

## 新增 `--backend agy` 执行与审查后端（三宿主全互调）

- 新增 `plugins/delegate/scripts/agy_backend.py` 与 `agy_run.py`，接入 Antigravity CLI（`agy`）作为第三个执行后端：`delegate:review --backend agy`（`--mode plan --sandbox --output-format json --json-schema`，复用 scoped snapshot 与 `review_result` 校验）及 `delegate:run --backend agy`（支持只读、`--write` + `--mode auto --sandbox`、`--resumable` / `--resume` / `--continue`、`--strict`、`--timeout`、`--check`、`--authorized-by`、`--rules-file` 与 `.result.json`）。
- 扩展 `delegate_capabilities.py`、`delegate_model.py`（识别 `gemini-*` 与 `google.` 前缀）、`delegate_defaults.py`（支持 `defaults.agy` 与 `low|medium|high|xhigh|max`）、`reviewer_select.py`（三厂商 `openai` / `anthropic` / `google` 异厂商优先选择）、`review_doctor.py`（支持 `--backend agy` 与三家 `--reviewers`）及 `plugins/delegate/interface.json`（接口升 `1.9`，纯增量）。
- 修复 `scripts/release_prepare.py` 在发版准备时同步更新 `plugins/delegate/.antigravity-plugin/plugin.json` 的版本号并补充 AGY 更新提示。
- 更新中英文 README、命令、skills、`spec/agy-backend.md`、`docs/en/SPEC-agy-backend.md` 与能力图，补全 AGY 三方互调文档。

## 影响面

- 接口升 `1.9`（仅增后端枚举与字段，不破坏 `1.x` 调用方）；Claude Code 与 Codex 既有行为保持兼容。
- 禁止在 `codex` 与 `agy` 之间跨后端 `--resume` / `--continue`（返回 `backend mismatch` 退出 64）。

## 验证与已知限制

- 已通过离线全量验证 `scripts/validate.sh`（含新增 `test-agy-backend.py`）、`claude plugin validate --strict`、`agy plugin validate --json` 与真实 `agy` CLI 活体验收（`doctor`、`review`、只读 `run`、`--write run` 与 `--resumable` → `--continue`）。
- `agy` CLI 无无模型独立登录探针，`doctor --backend agy` 只核对 `agy` 可执行性与非交互标志，认证与额度于真实执行时核验。

