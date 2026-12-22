# Changelog

本文件按 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 的格式只做索引：每个版本一行摘要，
完整说明在 `docs/releases/`（中文）和 `docs/en/releases/`（英文）。版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

待发行的变更写在 [docs/releases/unreleased.md](docs/releases/unreleased.md)（英文 [docs/en/releases/unreleased.md](docs/en/releases/unreleased.md)），发版统一通过 `autopilot solo-release` 归档生成对应版本的发行说明。

## [0.24.1] - 2026-12-23

- 在 `delegate-review/SKILL.md` 补齐最高频的工作区交付终检命令示例（`--repo <dir> --changes working-tree --include-untracked --profile delivery`），避免模型凭记忆误传参数后再补读参考文档；维持 `SKILL.md` 总字节 `<= 3000` 预算。见[中文说明](docs/releases/v0.24.1.md)、[English](docs/en/releases/v0.24.1.md)。

## [0.24.0] - 2026-12-22

- 新增用户级按宿主映射 `review_backend_by_host`（接口 1.15），支持配合 `--author-host` 实现精准双向异厂商审查默认值。见[中文说明](docs/releases/v0.24.0.md)、[English](docs/en/releases/v0.24.0.md)。

## [0.23.0] - 2026-12-22

- 新增用户级 `review_backend`（接口 1.14），三宿主可以共享 AGY 审查默认值；显式后端优先，既有未配置行为兼容。见[中文说明](docs/releases/v0.23.0.md)、[English](docs/en/releases/v0.23.0.md)。

## [0.22.2] - 2026-12-22

- `review` 超过 6 个待审文件时在 `stderr` 及 `--dry-run` 预览输出切片预警（PR `#127`），并升钉 `autopilot-hub` 工作流至 `eb1ccfb`（PR `#126`）。见[中文说明](docs/releases/v0.22.2.md)、[English](docs/en/releases/v0.22.2.md)。

## [0.22.1] - 2026-12-18

- 区分配置读取沙箱 `EPERM`（`operation_not_permitted`）并新增 `review --summary-only` 紧凑摘要输出（PR `#123`）。见[中文说明](docs/releases/v0.22.1.md)、[English](docs/en/releases/v0.22.1.md)。

## [0.22.0] - 2026-12-17

- `/delegate:run` 可续跑会话新增终端接管命令 `resumeCommand` 并将 `interface.json` 升至 `1.13`（PR `#120`），瘦身双语 README 并下沉用户手册（PR `#119`），迁移 CI 矩阵至 `ubuntu-24.04`（PR `#116`）并升级 `autopilot-hub` 钉刺至 `bc9a489`（PR `#121`）。见[中文说明](docs/releases/v0.22.0.md)、[English](docs/en/releases/v0.22.0.md)。

## [0.21.2] - 2026-12-16

- 在 `delivery-v2` 交付终检判据补齐「审查允许交白卷（Zero-Finding Is Valid）」条款并同步双语文档与单元测试（PR `#114`）。见[中文说明](docs/releases/v0.21.2.md)、[English](docs/en/releases/v0.21.2.md)。

## [0.21.1] - 2026-12-16

- 将 `delegate-routing` 下沉为 `references/routing.md` 并将常驻暴露 Skill 收敛至 2 个（PR `#109`），对齐三后端无重隔离双语文档（PR `#110`），退役旧版 `release_prepare` 脚本与夹具（PR `#111`），新增 `CONSTRAINTS.md`（PR `#112`）。见[中文说明](docs/releases/v0.21.1.md)、[English](docs/en/releases/v0.21.1.md)。

## [0.21.0] - 2026-12-16

- 精简常驻 Skill 体积并移除 SessionStart 冷启动探测（PR `#105`），撤除重隔离层与 `run_check` 回归 CLI 原生只读边界（PR `#106`），升级 `autopilot-hub` 工作流钉刺（PR `#107`）。见[中文说明](docs/releases/v0.21.0.md)、[English](docs/en/releases/v0.21.0.md)。

## [0.20.0] - 2026-12-15

- 审查与复审新增 `--decisions-file` 已决取舍透传与防软链校验（接口 1.12）。见[中文说明](docs/releases/v0.20.0.md)、[English](docs/en/releases/v0.20.0.md)。

## [0.19.0] - 2026-12-14

- 交付终检升级至 `delivery-v2` 准则，引入信任边界分层并防过度设计（接口 1.11）。见[中文说明](docs/releases/v0.19.0.md)、[English](docs/en/releases/v0.19.0.md)。

## [0.18.0] - 2026-12-10

- 补齐 Codex 清单（接口 1.10）、修复 `SIGHUP` 继承抖动并新增工具链静态门禁。见[中文说明](docs/releases/v0.18.0.md)、[English](docs/en/releases/v0.18.0.md)。

## [0.17.0] - 2026-12-09

- `review` 新增 `--profile delivery` 交付红线终审模式与仓库文档瘦身。见[中文说明](docs/releases/v0.17.0.md)、[English](docs/en/releases/v0.17.0.md)。

## [0.16.0] - 2026-12-08

- 接入 `autopilot-hub` 自动合并与三宿主本机发版校验。见[中文说明](docs/releases/v0.16.0.md)、[English](docs/en/releases/v0.16.0.md)。

## [0.15.0] - 2026-12-08

- 新增 `--backend agy` 执行与审查后端，实现三宿主全互调与三厂商 `auto` 选审（接口 1.9）。见[中文说明](docs/releases/v0.15.0.md)、[English](docs/en/releases/v0.15.0.md)。

## [0.14.0] - 2026-12-08

- 第一版 Antigravity（AGY）原生插件支持。见[中文说明](docs/releases/v0.14.0.md)、[English](docs/en/releases/v0.14.0.md)。

## [0.13.2] - 2026-11-27

- `--authorized-by` 事先写入授权认可 `autopilot-hub`。见[中文说明](docs/releases/v0.13.2.md)、[English](docs/en/releases/v0.13.2.md)。

## [0.13.1] - 2026-11-26

- 审查不再带进被全局忽略文件忽略的未跟踪文件。见[中文说明](docs/releases/v0.13.1.md)、[English](docs/en/releases/v0.13.1.md)。

## [0.13.0] - 2026-11-26

- 按后端配置默认模型与推理档（接口 1.8）。见[中文说明](docs/releases/v0.13.0.md)、[English](docs/en/releases/v0.13.0.md)。

## [0.12.6] - 2026-11-26

- 审查命令写明报告取 stdout，移除未用检查脚本。见[中文说明](docs/releases/v0.12.6.md)、[English](docs/en/releases/v0.12.6.md)。

## [0.12.5] - 2026-11-26

- Claude 登录令牌过期时给出 `claude_login_refresh_required` 恢复提示。见[中文说明](docs/releases/v0.12.5.md)、[English](docs/en/releases/v0.12.5.md)。

## [0.12.4] - 2026-11-26

- 新增 `delegate-exec.sh doctor` 子命令并将 Claude Code 探测期限放宽到 15 秒。见[中文说明](docs/releases/v0.12.4.md)、[English](docs/en/releases/v0.12.4.md)。

## [0.12.3] - 2026-11-25

- 修复 Claude Code 后端审查在 macOS 上因监督暂存缺模块导致的必然失败。见[中文说明](docs/releases/v0.12.3.md)、[English](docs/en/releases/v0.12.3.md)。

## [0.12.2] - 2026-11-25

- Claude Code 后端审查失败新增 `probe_stage_*` 等定位诊断码。见[中文说明](docs/releases/v0.12.2.md)、[English](docs/en/releases/v0.12.2.md)。

## [0.12.1] - 2026-11-24

- `--spec`/`--plan` 带入的参考文件不再要求审查报告覆盖。见[中文说明](docs/releases/v0.12.1.md)、[English](docs/en/releases/v0.12.1.md)。

## [0.12.0] - 2026-11-24

- 技术方案审查与第二审查者（接口 1.7）。见[中文说明](docs/releases/v0.12.0.md)、[English](docs/en/releases/v0.12.0.md)。

## [0.11.0] - 2026-11-24

- 快照审查的复审（接口 1.6）。见[中文说明](docs/releases/v0.11.0.md)、[English](docs/en/releases/v0.11.0.md)。

## [0.10.0] - 2026-11-22

- 审查发现的严重程度与复审对照上一轮（接口 1.5）。见[中文说明](docs/releases/v0.10.0.md)、[English](docs/en/releases/v0.10.0.md)。

## [0.9.0] - 2026-11-20

- 审查报告新增可复算的补丁指纹（接口 1.4）。见[中文说明](docs/releases/v0.9.0.md)、[English](docs/en/releases/v0.9.0.md)。

## [0.8.6] - 2026-11-18

- Claude 审查后端信任系统明确信任的证书。见[中文说明](docs/releases/v0.8.6.md)、[English](docs/en/releases/v0.8.6.md)。

## [0.8.5] - 2026-11-18

- 修复 Codex 审查全部失败，并说清两类失败原因。见[中文说明](docs/releases/v0.8.5.md)、[English](docs/en/releases/v0.8.5.md)。

## [0.8.4] - 2026-11-04

- 无提交仓库的审查报专用诊断码。见[中文说明](docs/releases/v0.8.4.md)、[English](docs/en/releases/v0.8.4.md)。

## [0.8.3] - 2026-11-04

- 补齐使用者文档缺口。见[中文说明](docs/releases/v0.8.3.md)、[English](docs/en/releases/v0.8.3.md)。

## [0.8.2] - 2026-10-28

- run 命令说明跟上接口 1.3。见[中文说明](docs/releases/v0.8.2.md)、[English](docs/en/releases/v0.8.2.md)。

## [0.8.1] - 2026-10-28

- 文档跟上接口 1.3。见[中文说明](docs/releases/v0.8.1.md)、[English](docs/en/releases/v0.8.1.md)。

## [0.8.0] - 2026-10-27

- 把一个模块整体交给 Codex 做。见[中文说明](docs/releases/v0.8.0.md)、[English](docs/en/releases/v0.8.0.md)。

## [0.7.1] - 2026-10-27

- run 中止时回收 Codex 起的命令。见[中文说明](docs/releases/v0.7.1.md)、[English](docs/en/releases/v0.7.1.md)。

## [0.7.0] - 2026-10-26

- run 超时保留进度，写模式不再改 Codex 用户配置。见[中文说明](docs/releases/v0.7.0.md)、[English](docs/en/releases/v0.7.0.md)。

## [0.6.0] - 2026-10-26

- 可续跑委托，Codex 调用固定不经审批。见[中文说明](docs/releases/v0.6.0.md)、[English](docs/en/releases/v0.6.0.md)。

## [0.5.3] - 2026-10-17

- 发布对外接口说明与审查报告合同。见[中文说明](docs/releases/v0.5.3.md)、[English](docs/en/releases/v0.5.3.md)。

## [0.5.2] - 2026-10-16

- Codex 审查附带行号，修正 README 说明。见[中文说明](docs/releases/v0.5.2.md)、[English](docs/en/releases/v0.5.2.md)。

## [0.5.1] - 2026-10-16

- 修复 Claude Desktop 中 Claude 审查后端被误拒。见[中文说明](docs/releases/v0.5.1.md)、[English](docs/en/releases/v0.5.1.md)。

## [0.5.0] - 2026-10-14

- 双后端只读审查与命令迁移。见[中文说明](docs/releases/v0.5.0.md)、[English](docs/en/releases/v0.5.0.md)。

## [0.4.0] - 2026-10-08

- 早期版本。见[中文说明](docs/releases/v0.4.0.md)、[English](docs/en/releases/v0.4.0.md)。

## [0.3.1] - 2026-08-30

- 历史版本，远端没有对应标签。见[中文说明](docs/releases/v0.3.1.md)、[English](docs/en/releases/v0.3.1.md)。

[Unreleased]: https://github.com/haigeerlab/delegate-plugin/compare/v0.24.1...HEAD
[0.24.1]: https://github.com/haigeerlab/delegate-plugin/compare/v0.24.0...v0.24.1
[0.24.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.23.0...v0.24.0
[0.23.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.22.2...v0.23.0
[0.22.2]: https://github.com/haigeerlab/delegate-plugin/compare/v0.22.1...v0.22.2
[0.22.1]: https://github.com/haigeerlab/delegate-plugin/compare/v0.22.0...v0.22.1
[0.22.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.21.2...v0.22.0
[0.21.2]: https://github.com/haigeerlab/delegate-plugin/compare/v0.21.1...v0.21.2
[0.21.1]: https://github.com/haigeerlab/delegate-plugin/compare/v0.21.0...v0.21.1
[0.21.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.13.2...v0.14.0
[0.13.2]: https://github.com/haigeerlab/delegate-plugin/compare/v0.13.1...v0.13.2
[0.13.1]: https://github.com/haigeerlab/delegate-plugin/compare/v0.13.0...v0.13.1
[0.13.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.12.6...v0.13.0
[0.12.6]: https://github.com/haigeerlab/delegate-plugin/compare/v0.12.5...v0.12.6
[0.12.5]: https://github.com/haigeerlab/delegate-plugin/compare/v0.12.4...v0.12.5
[0.12.4]: https://github.com/haigeerlab/delegate-plugin/compare/v0.12.3...v0.12.4
[0.12.3]: https://github.com/haigeerlab/delegate-plugin/compare/v0.12.2...v0.12.3
[0.12.2]: https://github.com/haigeerlab/delegate-plugin/compare/v0.12.1...v0.12.2
[0.12.1]: https://github.com/haigeerlab/delegate-plugin/compare/v0.12.0...v0.12.1
[0.12.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.8.6...v0.9.0
[0.8.6]: https://github.com/haigeerlab/delegate-plugin/compare/v0.8.5...v0.8.6
[0.8.5]: https://github.com/haigeerlab/delegate-plugin/compare/v0.8.4...v0.8.5
[0.8.4]: https://github.com/haigeerlab/delegate-plugin/compare/v0.8.3...v0.8.4
[0.8.3]: https://github.com/haigeerlab/delegate-plugin/compare/v0.8.2...v0.8.3
[0.8.2]: https://github.com/haigeerlab/delegate-plugin/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/haigeerlab/delegate-plugin/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/haigeerlab/delegate-plugin/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.5.3...v0.6.0
[0.5.3]: https://github.com/haigeerlab/delegate-plugin/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/haigeerlab/delegate-plugin/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/haigeerlab/delegate-plugin/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/haigeerlab/delegate-plugin/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/haigeerlab/delegate-plugin/releases/tag/v0.4.0
[0.3.1]: docs/releases/v0.3.1.md
