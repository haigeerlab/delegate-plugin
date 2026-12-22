# 能力图：delegate

> **状态更新（`v0.21.0`，PR `#105`/`#106`）**：已精简常驻 Skill（保留核心 Skill）并撤除 `SessionStart` 冷启动探测、`srt`/`launchd` 重隔离层与 `--check`（`run_check`），三后端（Codex / Claude Code / AGY）均回归 CLI 原生只读/受限工作区沙箱。已退役规格 `run-check` 与 `release-prepare` 已随文档标准化清理（历史留存于 Git）。以下能力表保留各模块历史演进记录。

## 目标

当前实现将已定方案的执行与查证交给 Codex CLI，隔离过程日志，并返回最终答复与写模式 Git 证据。独立 marketplace；产品运行不依赖 Spec Guard 或 agent-skills。

2026-10-09 已确认可选 Claude Code 只读审查后端，见 [claude-review](claude-review.md)。review/run、快捷范围与无模型预览已随 v0.5.0 发布，两宿主安装已核对。两方向真实审查已有成功记录，模块已按分层标准完成验收；主动模型越界和完整异常场景仍未验证，详见[版本说明](../docs/releases/v0.5.0.md)。

2026-10-08 按已确认的项目接入范围规范化文件布局。早期历史原文与验证记录已随文档标准化清理（完整留存于 Git 历史）。本次确认不追认早期模块的人工审批。

## 模块

| Module id | Responsibility | Depends on |
|---|---|---|
| channel | 调用参数、只读/写沙箱、进程组期限与清理、日志隔离、Git 证据 | — |
| detection | CLI 基础检查、身份绑定缓存、原子写入、静默降级、doctor | — |
| routing | 显式委托请求的可选判据与确认纪律，不自动注入提醒 | channel, detection |
| claude-review | 为 delegate 增加显式后端选择、Claude Code 只读审查和统一审查结果，保持现有 Codex 行为兼容 | channel, detection, routing |
| integration-interface | 发布静态 interface.json 声明对外能力与接口版本，并把审查报告 schema_version 1 写成对外兼容合同 | claude-review |
| run-resume | 为 run 增加显式开启的可续跑模式：返回 runId 与结束状态 done/needs-input，并以 --resume 带用户答复续跑原 Codex 会话；接口升 1.1 只增字段 | channel, integration-interface |
| run-timeout | run 超时保留进度：所有 run 加提示词时间预算，可续跑 run 被中止后再续跑一轮只读收尾，取不到进度时走不靠模型的兜底；结束状态新增 timeout（退出 124），可续跑 run 超时后可 --resume；修 killpg EPERM；接口升 1.2 只增字段 | channel, integration-interface, run-resume |
| write-trust | --write 运行不再让 Codex 往用户 ~/.codex/config.toml 写项目信任：用户配置里没有本仓库信任条目时用 -c 内联表临时覆盖为 trusted，已有条目（含 untrusted）不动，读不准时不覆盖并提示 | channel, run-resume |
| run-result | run 改用 --json 调 Codex，每次写 JSON 结果文件（状态、命令与退出码、改动文件、标记原文、本次与整链 token、耗时），加 --strict 缺首行标记判 unmarked；会话 ID 改从 thread_id 取；接口升 1.3 只增字段 | channel, run-timeout |
| run-continue | --continue <runId> 在 done 之后接着派下一个 Task，只接受 --resumable 起头的链，沿用续跑的仓库、写模式、占位校验；链上状态与结果文件改按 14 天保留，不受 50 组日志清理挤掉 | run-resume, run-result |
| run-longrun | --timeout <秒> 只放大期限（541～7200），调用方用宿主后台模式调用，delegate 不托管后台进程；主运行、收尾轮与阈值沿用 run-timeout 公式，中止清理沿用 0.7.1 的后代进程组回收 | run-timeout, run-result |
| run-check | --check 在运行以 done 结束后按参数列表、不经 shell 执行使用方给的检查命令（运算符规则照抄 module-crew S30），结果写进结果文件；--authorized-by 记录事先写入授权的来源文件与 sha256，整链一致 | run-result |
| run-rules | --rules-file 把本次委托专用的规则片段原样放在 delegate 前言之后，冲突时以片段为准（安全边界除外），路径与 sha256 写进结果文件；不读也不拼 AGENTS.md | run-result |
| review-fingerprint | 审查报告新增与本机 git 配置和版本无关的补丁指纹 scope.fingerprint（被审文件 from/to 对象编号对的 sha256），只在 commits 模式输出，算法写进 interface.json 供使用方在别的机器复算；diff_sha256 不变；接口升 1.4 只增字段 | claude-review, integration-interface |
| review-severity | 审查报告每条发现新增 severity（blocking 或 suggestion），由审查模型按写进提示词的判据标注，两个后端共用同一结构与校验；调用方缺字段或不认识的值按 blocking；接口升 1.5 只增字段 | claude-review, integration-interface |
| review-recheck | --previous-report 接受 delegate 上一轮的审查报告，把其中 blocking 发现交给本轮模型，报告逐条给出已解决或未解决并另列新发现；两个后端都支持；范围对不上时报固定诊断码不做对照；两轮计数与交人由调用方判断 | review-severity |
| review-snapshot-recheck | 快照审查（--paths/--spec/--plan，from=to）返工后可带 --previous-report 复审：两轮都是快照时只比 paths 与 mode，基准可前进但须在同一历史上；提示词说明 context_files 只用于核实引用、不提发现；接口升 1.6 只增字段 | review-recheck |
| design-review-criteria | review 新增 --profile design（判据 design-v1）审技术方案：阻断须指向快照里非技术方案文件的真实行号，否则降为建议并标 downgraded=no_code_evidence；带 --previous-report 的第二轮只核对上一轮，新发现一律为建议；不带该参数时行为与判据不变 | review-snapshot-recheck |
| reviewer-selection | review 新增 --backend auto 与 --author-host：按本机无模型检查优先选异厂商审查者，不可用时回退同厂商全新会话，都不可用时出「未审」报告（no_reviewer_available）；报告新增顶层 reviewer {vendor, backend, same_vendor, selection}；doctor 列出可用审查者并在只有一家时提示；接口升 1.7 只增字段 | design-review-criteria, detection |
| default-model | 用户级配置 ~/.config/delegate/config.json 按后端给 review/run 设默认模型与推理强度；接口 1.14 增加可选 `review_backend`，接口 1.15 增加可选 `review_backend_by_host`（按 `--author-host` 映射目标审查后端），仅 review 未点名时使用：优先级为每次点名 > 配置 > 宿主默认；--backend auto 选中哪家用哪家的默认；续跑沿用原会话；配置错硬失败；审查报告、结果文件与 doctor 标明实际模型及来源；接口升 1.8 只增字段 | reviewer-selection, run-result, detection |
| release-prepare | 仓库脚本 scripts/release-prepare.sh <版本> [--check] 无人值守地把发版准备做到本地发版分支上的一次提交：改版本号、从待发行说明生成发行说明、更新当前发行链接与测试数量、跑全部免费检查，输出带提交 SHA 的 JSON 汇总和必须由人执行的命令；不推送、不开 PR、不打标签、不动本机安装 | integration-interface |
| validate-speed | 仓库免费总验证提速：scripts/validate.sh 的回归套件按核数并行跑（每套独立临时目录、输出按清单顺序整段打印、末尾列最慢套件），新增 --quick 只跑本分支改动涉及的套件、对应不上退回全量，超时类测试去掉真等待；不删测试、不改产品行为、不动 CI | release-prepare |
| agy-backend | 新增 --backend agy 执行与审查后端：接入 Antigravity CLI（agy）实现三宿主（Claude Code / Codex / AGY）全互调的 review（plan+sandbox）与 run（只读 / --write / 续跑 / 结果文件 / 检查与授权），--backend auto 扩展至三厂商（google / openai / anthropic），release_prepare.py 同步 .antigravity-plugin/plugin.json；接口升 1.9 只增字段 | channel, detection, reviewer-selection, run-result, release-prepare |
| review-decisions | review 新增 --decisions-file <JSON>（schema_version: 1）透传作者已决取舍/驳回记录（最多 32 KiB / 50 条，封闭枚举 rejected/accepted_tradeoff/deferred），支持首轮独立传入或配合 --previous-report 复审；三后端共用严格结构与防软链校验、不可信数据隔离提示词（不重复挑刺但不豁免实证阻断与 recheck）；报告顶层新增 decisions {sha256, count} \| null 溯源；接口升 1.12 只增字段 | review-recheck, design-review-criteria, integration-interface |

Build order: channel → detection → routing → claude-review → integration-interface → run-resume → run-timeout → write-trust → run-result → run-continue → run-longrun → run-check → run-rules → review-fingerprint → review-severity → review-recheck → review-snapshot-recheck → design-review-criteria → reviewer-selection → default-model → release-prepare → validate-speed → agy-backend → review-decisions

channel 与 detection 共用 `backend.py`，该共享代码不是独立模块依赖。routing 按显式请求结合 detection 体检，授权后使用 channel；构建顺序保留既有实施顺序，不新增运行职责。

```text
backend.py → codex-exec.sh → run_codex.py → codex exec
     ↓
detect.py ← detect.sh / doctor.sh
     ↓ detection.json → doctor
explicit request → delegate-routing skill → review/run
```

- channel 不决定“什么任务该派”，且每次实时复查基础认证。
- detection 不发模型请求；只检查本地条件，不保证远端/额度。
- routing 不调用 Codex，不做关键词分类；决策交给模型解释，授权交给用户。
- 移除 routing 后，channel 仍能手动调用；共用 backend 不依赖 hook 缓存。
- doctor 属于 detection，按需刷新与检查中文全局规则，临时缓存写入不触及业务项目。
- 写模式不要求干净工作区；原有修改数量和 staged/unstaged 统计必须可见，不能自动回滚。
- 默认只读、写入须当前轮明确授权；命令指令的确认纪律不能被当作不可绕过技术锁。

既有合同与验证详见 [channel](channel.md)、[detection](detection.md)、[routing](routing.md)；新增模块按 [claude-review](claude-review.md) 单独追踪。不新增非 Git 支持、后台编排、提交/推送/发布或自动升级安装缓存。
