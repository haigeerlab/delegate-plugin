# delegate

简体中文 | [English](README.en.md)

delegate 只做一件事：把定好范围的审查或执行交给另一家执行器（Codex、Claude Code 或 Antigravity / AGY），并返回可核对的结果。它能把审查交给另一家并给出统一的审查报告，把已定方案的执行交给 Codex 或 AGY 并交回 Git 改动证据，支持停下问人后续跑和长任务，不点名时按用户配置的默认模型派。

Claude Code / Codex / Antigravity（AGY）三宿主共享且可三方互调的审查与委托插件：**只读审查**支持 Codex、Claude Code 与 AGY 三个后端（`--backend auto` 优先选异厂商），**通用执行**支持 Codex 与 AGY；默认后端仍为 Codex。接口 1.3+ 的可续跑与续接、长任务、结果文件、完成后检查、事先写入授权和规则片段支持 Codex 与 AGY 两个执行后端；Claude Code 后端只做只读审查。主会话收到最终答复，过程日志留在本机。

四个入口按职责划分：`/delegate:review` 做限定范围的只读审查，`/delegate:run` 执行 Codex 或 AGY 通用任务，`/delegate:doctor` 检查接入条件，`/delegate:help` 说明能力与迁移。Codex 使用对应的 `source-command-*` 技能入口，AGY 使用 `delegate-{review,run,doctor,help,routing}` 技能入口。

验证状态：两个方向（Codex→Claude Code、Claude Code→Codex）的真实审查都有成功记录；正常安装、四个入口的显示、从菜单到脚本的实际执行和无模型预览均已核对；模块已按分层标准完成本地验收。主动诱导模型写入或递归调用、认证刷新、异常的自然 helper 进程等安全场景仍未验证，现有真实记录也只对应各自当时的源码版本。详见[交付与验收记录](docs/verification/2026-10-13-delegate-delivery-status.md)和[分层验收结果](docs/verification/2026-10-14-delegate-layered-acceptance-result.md)。

Claude 后端使用本机已有的 srt，默认从 PATH 解析，也可用 `DELEGATE_SRT_BIN` 指定绝对路径。换模型不保证审查更准确。

主会话负责需求澄清、方案判断与最终验收。Codex 后端只接受 ChatGPT 登录，目的是减少主会话携带的过程上下文；实际使用哪个账号的额度取决于 Codex 登录账号，不保证节省总费用或总 token。

仓库：[haigeerlab/delegate-plugin](https://github.com/haigeerlab/delegate-plugin) · 当前发行：[v0.21.0](https://github.com/haigeerlab/delegate-plugin/releases/tag/v0.21.0) · [文档索引](docs/README.md)

## 目录

- [使用场景与边界](#使用场景与边界)
- [前置条件](#前置条件)
- [快速开始](#快速开始)
- [命令与参数](#命令与参数)
- [输出与验收](#输出与验收)
- [更新与卸载](#更新与卸载)
- [故障排查](#故障排查)
- [架构与文档导航](#架构与文档导航)
- [开发贡献与反馈](#开发贡献与反馈)
- [报告 Bug](#报告-bug)
- [许可](#许可)

## 使用场景与边界

先确认范围，再执行；需要写文件时，用户须在当前轮明确授权。

| 场景 | 用法 |
|---|---|
| 代码审查、找回归、安全审查 | 只读，指定检查范围和报告格式 |
| 跨文件摸结构、梳理调用链 | 只读，指定入口和要回答的问题 |
| 定位 bug、读日志和调用栈 | 只读；需要产生文件或运行会写缓存的测试时，应另行授权写模式 |
| 按明确方案实现单个任务、跑测试到绿 | `--write`，给出可验证的验收目标 |
| 批量重命名、迁移、机械修改 | `--write`，明确文件范围和排除项 |
| 需求澄清、架构取舍、验收结果、改一行 | 留在主会话处理 |

流程：用户明确请求委托 → 主会话确认范围和后端 → 按已有授权执行或确认新提议 → 查看答复与 Git 证据 → 主会话验收。普通“继续”不触发额外委托确认，决策已定不意味着必须委托。

用户直接输入明确的委托命令也构成该任务的执行授权。命令和 skill 要求确认，这是模型指令约束；wrapper（调用脚本）本身没有不可绕过的授权令牌。

支持单次、非交互、同步委托，选择模型与推理档、默认只读、授权后可写、日志隔离、失败诊断和 Git 变更概览。当前两种模式都**只接受 Git 工作区**。

Codex 执行可以续跑和续接：`--resumable` 起头的运行停下问用户或超时后用 `--resume` 续跑，done 之后用 `--continue` 接着派下一个任务，见[可续跑委托](plugins/delegate/README.md#可续跑委托)。插件不托管后台进程：带 `--timeout` 的长任务一律由调用方用宿主的后台模式调用，delegate 不提供后台启动、查询、取消或排队。

插件不提供自动重试、第四后端或团队配额管理；不负责自动提交、推送或发布，也不保证结果正确或模型遵守全部指令。

## 前置条件

| 依赖 | 要求 |
|---|---|
| Claude Code | 支持插件，且可在终端运行 `claude` |
| Codex CLI | 使用 Codex 作为宿主或 `--backend codex` 时需要：可在同一环境的 PATH 中运行 `codex`，使用 ChatGPT 登录 |
| Antigravity（AGY） | 使用 AGY 作为宿主或 `--backend agy` 时需要：本机安装 AGY（`agy` CLI 可运行，可用 `DELEGATE_AGY_BIN` 指定绝对路径） |
| Python 3、Git、Bash | 运行脚本所需；兼容 macOS 自带 Bash 3.2 |
| 业务项目 | Git 工作区；允许已有未提交修改。`/delegate:review` 要求仓库已有提交（HEAD），尚无提交的仓库只能使用 `/delegate:run` |
| Node.js、npm | 使用下方 npm 安装 Codex 的方式时需要 |
| Claude Code 审查后端（可选） | 仅 `--backend claude-code` 需要：macOS、原版 Claude Code ≥2.1.295 且已登录、Node.js ≥22.12.0、已安装的 srt 0.0.79、可用的用户 GUI launchd 域；插件不自动安装或登录 |

Codex 执行路径沿用 v0.4.0 的验证环境：Claude Code 2.1.291、Codex CLI 0.160.0、Python 3.10、Bash 3.2。v0.5.0 的 Claude 审查后端实测 macOS 15.7.3 arm64 与原版 Claude Code 2.1.296。这些是已验证环境，未声明更早版本的最低兼容线，也未验证 Windows 或 Linux。下方快速开始用 `@latest` 安装当时的最新 Codex，不固定到上述版本；实际版本以 `codex --version` 为准。

Codex 后端的认证状态通过 CLI 检查，不以 `auth.json` 是否存在为依据。API key 登录和未知认证状态会被拒绝；执行时清除 `OPENAI_API_KEY`、`CODEX_API_KEY`，并指定 ChatGPT 认证和 OpenAI provider。凭据存储由 Codex CLI 管理，可能使用 `CODEX_HOME` 下的文件或系统钥匙串。[Codex 认证说明](https://learn.chatgpt.com/docs/auth)

Claude 审查后端的 srt 是 npm 包 `@anthropic-ai/sandbox-runtime`，插件不替你安装。需要时在终端安装并核对版本：

```bash
npm install -g @anthropic-ai/sandbox-runtime@0.0.79
srt --version
node --version
claude --version
```

`srt --version` 须输出 `0.0.79`（其他版本会被拒绝），`node --version` 不低于 `v22.12.0`，`claude --version` 不低于 2.1.295。装好后运行 `/delegate:doctor --backend claude-code` 确认。

## 快速开始

### 1. 安装 Codex 并登录（仅 Codex 后端）

只用 `--backend claude-code` 做审查时可跳过本步，按[前置条件](#前置条件)准备 Claude 审查后端依赖即可；`/delegate:run` 和默认的 Codex 审查需要本步。在终端运行：

```bash
npm install -g @openai/codex@latest
codex --version
codex login
codex login status
```

`codex login status` 应显示 `Logged in using ChatGPT`。插件检测到这类明确状态才允许执行。

### 2. 安装插件

在终端运行：

```bash
claude plugin marketplace add haigeerlab/delegate-plugin
claude plugin install delegate@delegate-marketplace
```

本仓库是一个 marketplace，内部插件名为 `delegate`；安装标识是 `delegate@delegate-marketplace`。Antigravity（AGY）可直接安装插件目录：`agy plugin install /path/to/delegate-plugin/plugins/delegate`（或安装到 `~/.gemini/config/plugins/delegate`）。

### 3. 进入业务项目并诊断

把下面路径替换成你的业务 Git 项目，在终端启动新的 Claude Code 会话：

```bash
cd /path/to/your-project
claude
```

在 **Claude Code 会话**中输入：

```text
/delegate:doctor
```

不带参数时检查默认的 Codex 后端；准备使用 Claude 审查后端时改为输入 `/delegate:doctor --backend claude-code`，核对 srt、Node、CLI 版本与已有认证。

Codex 路径的 doctor 会刷新本地安装与登录状态，检查部分中文全局 AGENTS.md 规则。两种后端的 doctor 都不发起模型任务；退出 0 表示诊断完成，应阅读问题数量和文字原因。基础条件可用不等于远端、额度或模型权限已验证。

### 4. 执行首次只读委托

v0.5.0 使用 `/delegate:run`；从 v0.4.0 升级时，旧 `/delegate:delegate` 迁移到 run 或 review。在 Claude Code 会话中输入：

```text
/delegate:run 读取当前项目的 git status --short，解释工作区状态；不要修改文件
```

这个命令会发起真实 Codex 模型请求并消耗登录账号的额度。正常结束后，应看到最终答复、模型/推理档提示、过程日志路径和字节数。未指定模型时显示“配置默认”，不代表 wrapper 已读取到实际模型名称。

有写入需求时，明确授权当前任务后使用 `--write`，并按[输出与验收](#输出与验收)检查真实 diff 和测试结果。Codex 不会替你提交：所有 run 固定 `approval_policy="never"`，越出沙箱的命令（如 worktree 里的 `git commit`、网络访问）直接被拒，提交由你或调用方在核对 diff 后完成。

## 命令与参数

终端中的 `claude plugin ...` 是安装管理命令；下表 `/delegate:...` 是 Claude Code 会话入口。插件使用完整命名空间，以当前宿主加载的命令列表为准。[官方组件说明](https://code.claude.com/docs/en/plugins/components)

Codex 0.162.1 将这四条源命令转换为 skill（0.162.1 是核对此转换时使用的版本，与上文 v0.4.0 执行路径验证的 0.160.0 不同；其他版本的转换名称未核对）：

| Claude Code 入口 | Codex 迁移 skill 名称 |
|---|---|
| `/delegate:review` | `source-command-review` |
| `/delegate:run` | `source-command-run` |
| `/delegate:doctor` | `source-command-doctor` |
| `/delegate:help` | `source-command-help` |

在 Codex 的 skill 选择器中选择 delegate 对应 skill，再提供相同参数；CLI 可用 `/skills` 打开选择器（[官方说明](https://learn.chatgpt.com/docs/developer-commands#use-skills-with-skills)）。Codex 内置 `/review` 是另一个入口，不能据此推断启动了 delegate 后端。两宿主复用相同脚本，不要求显示相同的斜杠别名；以已加载的宿主列表为准。

四个 Codex 转换产物及 Claude Code 2.1.296 的本次源码初始化加载均已核验；后续四入口显示及 S7 菜单到公共脚本、完整 dry-run 已核对，见[实际输出证据](docs/verification/2026-10-14-delegate-s7-output-readback-result.md)。无差错自动 UI 输入仍未验证。下表只描述执行后端是否调用模型；宿主解释命令可能使用主会话模型及额度。

| 入口 | 作用 | 是否调用执行后端模型 |
|---|---|---|
| `/delegate:review` | 明确范围的只读审查，后端 codex/claude-code/agy/auto | 是；dry-run 除外 |
| `/delegate:run` | 已确认任务的 Codex 或 AGY 通用执行（`--backend codex\|agy`） | 是 |
| `/delegate:doctor --backend <后端>` | 无模型体检和能力说明（`codex` / `claude-code` / `agy`） | 否 |
| `/delegate:help` | 读取本地参数/能力帮助 | 否 |

以上为 v0.5.0 入口（分流判据已下沉至 [routing 参考](plugins/delegate/references/routing.md)，由 `delegate-review` 与 `delegate-run` 按需引用）；v0.4.0 的旧 `/delegate:delegate` 已移除。迁移时通用任务使用 run，结构化审查使用 review。旧脚本调用保持有效，源码变更不自动更新安装缓存。

```text
/delegate:review --backend claude-code --paths src/payments --model sonnet
/delegate:review --backend agy --paths src/payments --model gemini-4-carbon-low
/delegate:run --write 按已确认的方案修复空指针；运行相关测试并报告结果
/delegate:run --backend agy --write 按已确认的方案修复空指针；运行相关测试并报告结果
/delegate:run --model <模型 slug> --effort high 梳理登录链路
```

表中从 `--resumable` 到 `--rules-file` 的执行参数适用于 `/delegate:run` 的 Codex 与 AGY 后端；Claude Code 后端只做只读审查，不接受这些参数。各参数的完整用法和授权纪律见 [run 参考](plugins/delegate/references/run.md)。

| 参数 | 约定 |
|---|---|
| 无模式开关 | `read-only` 沙箱 |
| `--write` | `workspace-write` 沙箱；须用户当前轮明确授权；不提交，提交由调用方完成 |
| `--model <slug>` | 按原值传给所选后端；省略则采用 Codex 配置。入口先拒绝语法非法、属于另一后端模型族的值（以及 Claude 的 `opusplan`），退出码 64；未知但语法合法的 slug 由所选 CLI 报错 |
| `--effort <level>` | 透传推理档；合法值取决于模型和 CLI 版本 |
| `--resumable` | 可续跑模式：Codex 可停下问用户（`status=needs-input`），超时后可续跑；见[可续跑委托](plugins/delegate/README.md#可续跑委托) |
| `--resume <runId>` | 带用户原话续跑最近一轮状态为 needs-input 或 timeout 的可续跑运行 |
| `--continue <runId>` | 在 `--resumable` 链上状态为 done 的一轮之后，接着派下一个任务（接口 1.3） |
| `--timeout <秒>` | 把期限放大到 541～7200 秒（默认 540）；带它就须用宿主后台模式调用，见[长任务](plugins/delegate/README.md#长任务) |
| `--strict` | 最终答复首行须是 `DONE:`、`NEED_USER:` 或 `TIME_UP:`，缺标记判 `status=unmarked`、退出 1；见[结果文件](plugins/delegate/README.md#结果文件) |
| `--check "<命令>"` | 运行以 done 结束后，在仓库根不经 shell 执行检查命令，结果写进结果文件；命令只能取自用户批过的项目检查命令 |
| `--authorized-by <文件>` | 须与 `--write` 同用：记录事先写入授权文件的路径和 sha256，整条链须用同一文件；适用条件见[检查与事先写入授权](plugins/delegate/README.md#检查与事先写入授权) |
| `--rules-file <文件>` | 把本次委托专用的规则片段（最多 16 KiB）原样放进提示词，见[规则片段](plugins/delegate/README.md#规则片段) |
| `--` | 终止选项解析，允许任务以 `-` 开头 |
| `--help` / `-h` | wrapper 的本地参数帮助，不依赖 Codex；不是新增会话命令 |

需要直接运行源码脚本时，在**业务 Git 项目目录**执行；任务必须是一个完整、正确引用的参数：

```bash
bash /path/to/delegate-plugin/plugins/delegate/scripts/codex-exec.sh --write "按已确认方案修复并测试"
```

Claude 的 Bash 工具 timeout 设为 `600000` 毫秒。wrapper 的 Codex 执行期限默认为 **540 秒**；`DELEGATE_TIMEOUT_SECONDS` 只能把默认值缩短（正整数，超过 540 按 540，非法或非正值回落 540）。`--timeout <秒>` 可把期限放大到 541～7200 秒，带 `--timeout` 时忽略该环境变量，并且须用宿主后台模式调用、等完成通知（超过 540 秒即须后台，不按 Claude Code 的 Bash 前台上限 600 秒自行判断），见[长任务](plugins/delegate/README.md#长任务)。认证探测每项最多 5 秒。中止（到期或 TERM/INT/HUP）时会先冻结 Codex，再回收它的全部后代进程组，包括换了进程组或会话的 shell 命令；每一步先 TERM、最多等 2 秒再强制终止，清理结果（后代清单、有无残留、残留 PID）输出到 stderr。执行期限不包括前置探测与后置 Git 检查；Codex 正常结束后自己留下的后台进程不保证被回收。

## 双后端只读审查（v0.5.0）

常用范围无需手写 JSON：

```text
/delegate:review --backend codex --base main --head HEAD
/delegate:review --backend claude-code --paths src/payments --changes working-tree --exclude src/payments/generated
/delegate:review --paths src/payments --module payments --spec spec/payments.md --plan tasks/payments/plan.md --dry-run
/delegate:review --context /path/review.json
```

paths/module 默认读取 HEAD，未提交内容须显式 changes；include-untracked 仅 working-tree 可用。固定提交 diff 用 base/head，无 paths 时只选择该 diff 的变更文件。paths/exclude/spec/plan/criterion 可重复且以仓库根为基准，repo 可指定目标工作区。context 与快捷范围参数互斥。dry-run 仅输出范围/摘要/权限预览，不调用模型或检查后端可用性，不给出审查结论。终端使用 `delegate-exec.sh review [选项]`；参数与精确合同见 [claude-review](spec/claude-review.md)。


后端与模型分开选择，宿主不能决定执行者：

```bash
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend claude-code --review-context /path/review.json --model sonnet "审查指定范围"
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend codex --review-context /path/review.json "审查同一范围"
```

Claude 需明确范围，可用 review 的快捷参数或高级 context JSON，仅支持只读，拒绝 `--write` / `--effort`；轮次默认 12，预算可选。两后端使用同一固定上下文、快照和结果合同。当前只支持 Mac 本机路径，要求原版 Claude ≥2.1.295（已核对基线）、Node ≥22.12.0、srt 0.0.79 和可用的用户 GUI launchd 域。当前实测 macOS 15.7.3 arm64；内核接口检查失败时停止，不降级清理。

`claude`、`node`、`srt` 默认从 PATH 解析；已有独立安装可用 `DELEGATE_CLAUDE_BIN`、`DELEGATE_NODE_BIN`、`DELEGATE_SRT_BIN` 指定绝对路径，例如在上述命令前加 `DELEGATE_SRT_BIN=/absolute/existing/srt`。沿用原版 CLI 的本机认证，不复制凭据、不安装/升级/登录、不改全局配置。旧 guest 配置明确拒绝。首版拒绝自定义认证目录、API/provider 环境覆盖及本地管理配置，避免静默切换认证；条件不足不换后端。精确范围/配置/结果见 [claude-review 合同](spec/claude-review.md#可执行-json-示例与配置)。`/delegate:doctor --backend claude-code` 在同一 Mac 只读边界中核实运行依赖、CLI 与已有认证，不调用模型，不受 Codex 认证失败阻挡。

共同报告区分执行状态和审查结论，列出已审/未审及可定位证据。空/坏结果、拒权、达限、部分覆盖均不当作无问题。最终报告与安全诊断日志分别保存到私有 `${TMPDIR:-/tmp}/delegate-review/`，保留最多 50 组；常规返回不包含原始过程。两方向普通真实审查已有成功记录，菜单到公共脚本的实际执行及 dry-run 已验收；主动模型写入/递归、认证刷新、自然异常 helper 和长期稳定性仍未验证。新增真实模型验收须单独授权。

### 自动接管：分流与复审（v0.10.0）

给按审查意见自动返工的调用方（如 autopilot）用，用法与里程碑见[用法草案](spec/usage/auto-takeover-review.md)。

1. **第一轮审查并分流。** `/delegate:review --backend codex --base <PR 基准> --head <PR 头> "<任务与验收标准>"`，把标准输出的 JSON 报告存为 `round1.report.json`。只有 `execution_status=completed` 且有结论时才往下看，否则停下等人。写代码的会话绝不审自己的东西：delegate 的审查总是新起会话；需要自动挑审查者时用 `--backend auto --author-host <主开发>`，优先异厂商、否则同厂商独立会话，都不可用记为「未审」。每条发现的 `severity` 为 `blocking`（以及缺失或不认识的值）就返工；`suggestion` 由调用方决定改不改并留档。判据见 [review-severity](spec/review-severity.md)。
2. **返工后复审。** 同一个 `--base`、新的 `--head`，加 `--previous-report round1.report.json`。上一轮的阻断逐条进 `recheck.items` 标 `resolved` 或 `unresolved`，`findings` 只放新问题；本轮阻断集合为空才算审查没有阻断意见。第三轮把第二轮报告交进来即可，轮次计数和交给人由调用方判断。合同见 [review-recheck](spec/review-recheck.md)。

没有阻断意见也不等于可以合并；要核对复审的是修正后的补丁，比较 `recheck.previous_fingerprint` 与本轮 `scope.fingerprint`。

## 输出与验收

成功时返回 Codex 最终答复、模型/推理档提示、日志路径与字节数。写模式额外返回：

- 基线 HEAD（含尚无提交的仓库）和原有未提交变更数量；
- `git status --short`；
- `git diff --stat` 与 `git diff --cached --stat`。

执行失败、超时、空答复或中断后，**已经开始的写模式任务仍输出 Git 验收块到 stderr**。失败不会自动回滚。统计可能混有用户原有修改，不能区分修改归属；必须查看真实 diff 和测试结果。Git 检查本身失败时按错误输出处理，不能把概览当作完整验收。

过程日志与答复位于 `${TMPDIR:-/tmp}/delegate/`，目录 0700、新文件 0600。完成或失败后尽力保留最近 **50 组** `.log/.answer`；清理失败不改变任务退出码。数量限制不限制单个文件体积。失败回显日志尾部最多 40 行 / 16KiB，并给出完整路径；按需读取少量行，避免把整个日志带回会话。

**留作验收证据。** 这些文件会被轮换清理（过程日志保留最近 50 组，链状态与结果文件保留 14 天），`${TMPDIR}` 也可能被系统清空。要把一次委托留作验收证据，结束后及时把需要的文件复制到项目自己的证据目录：run 复制 `<runId>.result.json`（状态、退出码、改动文件、token）和 `<runId>.answer`（最终答复）；review 保存标准输出的 JSON 报告，或复制 `${TMPDIR:-/tmp}/delegate-review/` 下对应的 `.report.json`。过程日志（`.events.jsonl`、`.log`）可能含源码片段和本机路径，只摘录必要几行，放进公开仓库前先去掉私密内容。delegate 不提供归档命令。

默认只读与可写权限由 Codex 沙箱及宿主配置实现。`workspace-write` 的可写范围可能包括临时目录和额外根目录；“不提交、不推送、不发布、不越范围访问网络”等是行为指令，不能替代 OS 沙箱或宿主权限配置。

**`--write` 不写 Codex 的项目信任。** Codex 在 `workspace-write` 沙箱下第一次进入一个还没有信任级别的仓库时，会往 `~/.codex/config.toml`（设了 `CODEX_HOME` 时为其中的 `config.toml`）追加 `[projects."<仓库路径>"] trust_level = "trusted"`。为避免这一写入，delegate 在写模式运行（含可续跑与续跑）前只读检查该文件：没有本仓库的条目时，传 `-c projects={"<仓库路径>"={trust_level="trusted"}}` 只对本次运行临时信任，不落盘；已有条目（包括你标的 `untrusted`）时不加参数，按你的设置运行。键是 Git 仓库根目录，在 git worktree 里是主仓库路径。读不准时（配置文件读不了或不是 UTF-8、路径含引号或反斜杠、非常规仓库布局）不加参数并在 stderr 提示一行，此时 Codex 仍可能写入一条信任记录。只读运行与审查不加参数。旧版 delegate 运行时留下的信任条目不会被清理，不需要时可手动删除。详见 [write-trust 合同](spec/write-trust.md)。

## 更新与卸载

### 从远程 marketplace 安装

手动更新后启动新会话，使更新后的插件生效：

```bash
claude plugin update delegate@delegate-marketplace
```

修改你本机另一个源码目录不会改变远程安装的缓存副本；远程安装的插件更新还取决于插件版本是否变化。第三方 marketplace 的宿主后台自动更新默认关闭，用户或管理员可以开启。delegate 自身没有自动升级功能；不能把这一点理解为宿主永远不会自动更新。[官方更新说明](https://code.claude.com/docs/en/plugins/host-marketplace)

### 本地源码与开发加载

先克隆仓库，再从**仓库根目录**注册本地 marketplace：

```bash
git clone https://github.com/haigeerlab/delegate-plugin.git
cd delegate-plugin
claude plugin marketplace add "$PWD"
claude plugin install delegate@delegate-marketplace
```

本地 marketplace 指定安装来源，不保证当前会话直接读取该源码。先核对插件登记的 `installPath` 和实际文件；本机验证的安装使用缓存副本，须更新并核对内容后再新开会话或 `/reload-plugins`。仅重载不会刷新旧缓存；同版本 update 也不能证明内容已替换。开发时需要明确加载源码，使用下方 `--plugin-dir`，并核对实际入口。[官方 marketplace 说明](https://code.claude.com/docs/en/plugin-marketplaces)

开发和评估时，也可在业务 Git 项目中显式加载源码插件目录：

```bash
claude --plugin-dir /path/to/delegate-plugin/plugins/delegate
```

已注册同名 marketplace 时，应先检查现有来源；本地加载与远程安装是替代方式，不需要同时安装两份。发行源码由 `v0.21.0` 标签固定，`main` 会继续变化。

### 卸载

在终端运行，然后启动新会话：

```bash
claude plugin uninstall delegate@delegate-marketplace
```

如果也不再使用 marketplace，可继续移除：

```bash
claude plugin marketplace remove delegate-marketplace
```

卸载不会回滚此前的业务文件修改。临时日志和探测缓存位于上文的临时目录中，由本插件的运行清理和系统临时目录策略处理。

## 故障排查

| 症状 | 检查与下一步 |
|---|---|
| 命令找不到 | 检查已加载插件、命名空间和安装来源；更新后启动新会话，开发时可用 `--plugin-dir` |
| Codex 缺失或版本命令失败 | `codex --version`；修复安装与 PATH |
| 未登录、API key 登录或未知认证 | `codex login status`；执行 `codex login` 选择 ChatGPT 登录 |
| 没有自动出现委托提议 | 不是故障：v0.5.0 起不按每轮输入自动提醒，提议只在你明确请求委托时出现。直接说明要委托的任务，或使用 `/delegate:run`、`/delegate:review`；怀疑基础条件有问题时运行 `/delegate:doctor` 刷新缓存并查看报告 |
| 不是 Git 工作区（64） | 进入业务 Git 仓库；没有非 Git 绕过开关 |
| 参数错误（64） | 查 `/delegate:help` 或脚本 `--help`；直接运行脚本时把任务作为一个参数 |
| 超时（124） | 看日志尾部和 Git 状态，核实任务规模；人工决定是否重试 |
| 失败或空答复 | 查错误、日志路径和真实 diff；失败修改不会自动撤销 |
| 停在等待确认 | 检查实际生效的全局/项目 AGENTS.md，给仅用于交互的流程章节注明非交互豁免 |
| review 报缺少范围（64） | 提供 `--paths`、`--base`、`--changes` 或 `--context` 之一；不会自动扫描整个项目。可先加 `--dry-run` 预览解析结果 |
| Claude 后端条件不足（127） | 运行 `/delegate:doctor --backend claude-code`；核对 `claude`、`node`、`srt` 版本（要求与安装命令见[前置条件](#前置条件)），必要时用 `DELEGATE_CLAUDE_BIN`、`DELEGATE_NODE_BIN`、`DELEGATE_SRT_BIN` 指定已有绝对路径。不会自动改用 Codex |
| Claude 后端报 `native_authentication_environment_unverified` | 当前环境设置了自定义认证目录、API key/token、第三方 provider，或指向非官方地址的 `ANTHROPIC_BASE_URL`。用 `env \| cut -d= -f1 \| grep -E '^(ANTHROPIC_\|CLAUDE_)'` 只列出变量名核对（不要直接 `env \| grep`，会把密钥值打到终端；也不要把环境变量输出贴进 Issue），然后在终端里去掉这些变量再运行。Claude Desktop 会话自带的 `ANTHROPIC_BASE_URL=https://api.anthropic.com`（官方默认地址）会被放行，不会触发此错误 |
| Claude 后端报 `macos_required`、`launchd_` 开头或 `macos_process_api_` 开头的诊断 | Claude 后端只支持 macOS，并要在当前用户的 GUI launchd 域里启动临时任务、用内核进程接口核对进程边界。非 macOS 报 `macos_required`；`launchctl` 无法调用、无法观测或启动任务失败（例如在缺少图形登录的 SSH、tmux 等会话中可能出现；具体由哪一项触发未逐一实测）报 `launchd_control_unavailable`、`launchd_observation_unverified` 或 `launchd_start_failed`；内核接口检查失败报 `macos_process_api_unavailable`、`macos_process_api_unverified` 或 `process_identity_unverified`。review 退出 127，`/delegate:doctor --backend claude-code` 显示 `条件不足：<诊断码>`。在已登录图形界面的 Mac 本机终端或 Claude Code 中重试，或改用 `--backend codex`；不会自动回退 |
| Codex 审查报 `codex_inline_input_limit` | 审查输入超过 1 MiB，不会截断或自动分批；用更小的 `--paths` 或加 `--exclude` 分次审查 |
| Codex 审查报 `codex_turn_failed`（可能同时有 `codex_output_schema_rejected`） | Codex 已启动，但这一轮被服务端或 CLI 判为失败；报告只保留固定码，不含错误原文。带 `codex_output_schema_rejected` 表示审查结果 schema 被模型服务拒绝，v0.8.4 及以前就是这种情况（Codex 审查全部失败），升级到 v0.8.5 或更新版本。其他情况核对 `codex login status`、额度与网络后人工决定是否重试 |
| Claude 后端报 `claude_api_tls_untrusted`（常与 `claude_api_server_error` 一起出现） | 沙箱里的 claude 不信任访问 Anthropic API 时拿到的 TLS 证书。常见原因是 Cloudflare WARP、公司代理等会解密 TLS 的网络。v0.8.6 起，delegate 每次运行会自动把系统里管理员或用户**明确设为信任**的证书以只读方式追加给沙箱里的 claude，多数情况下不再出现；仍出现时，先运行 `/delegate:doctor --backend claude-code` 看导出了几张证书，并确认该网络的根证书在「钥匙串访问」里被设为「始终信任」。也可以在该网络的管理设置中把 Anthropic 域名设为不解密，或改用 `--backend codex`。delegate 不会打开 srt 的 trustd 放行，也不扩大网络放行范围 |
| Claude 后端报 `system_trust_export_unavailable`（不影响运行） | 导出系统明确信任的证书失败（`security` 命令失败、超时、输出无法解析，或超过 64 张 / 1 MiB），本次没有追加任何证书，审查照常进行，沙箱只用 CLI 自带的公共根证书。只有在随后还出现 `claude_api_tls_untrusted` 时才需要处理：检查 `/usr/bin/security trust-settings-export -d` 能否正常运行 |
| review 报 `repository_has_no_commits`（127，`--dry-run` 也一样） | 仓库还没有任何提交（没有 HEAD），模型没有启动。`/delegate:review` 要求已有提交，加 `--changes working-tree --include-untracked` 也绕不过；先 `git add` 要审的文件并 `git commit` 一次再审。v0.8.3 及以前同一情况报 `git_probe_failed` |
| review 报 `fingerprint_inputs_inconsistent`（127） | 审两个提交之间的改动时，git 给出的文件条目和要审的文件对不上，为了不输出半截指纹，这次审查没有启动模型。正常情况下不会出现；先确认两个提交都存在、审查期间没有改动仓库，再重试一次。还是这样，请把命令（不含私有路径）报到 Issues |
| review 报 `previous_report_unreadable`、`previous_report_invalid` 或 `previous_report_scope_mismatch`（127） | `--previous-report` 给的上一轮报告读不到或不是 JSON、结构不对或上一轮没有结论、或与本轮范围不同（`--paths`／`--exclude`、基准模式、`commits` 下的 `--base` 要和上一轮一致），模型没有启动。换成上一轮 `/delegate:review` 标准输出保存的 JSON 报告，并用同样的范围参数 |
| review 报 `decisions_file_unreadable` 或 `decisions_file_invalid`（127） | `--decisions-file` 给的 JSON 读不到、是软链/非普通文件、超过 `32 KiB`、含 NUL 字节/重复键/非 UTF-8，或结构不符合 `schema_version: 1`（`decisions` 最多 50 条，每条必填 `topic`、`decision` 取 `rejected`/`accepted_tradeoff`/`deferred`、`reason`），模型没有启动。修正为合法普通 JSON 文件后重试 |
| 复审报 `recheck_invalid` | 模型没有对上一轮的每条阻断发现恰好给一个结论（缺项、重复、编号不对或状态非法），整次审查 `failed`，不算复审通过；可人工决定重试 |
| review 报 `git_probe_failed`（127） | delegate 内部的 git 查询失败，模型没有启动。核对 `--base`／`--head` 是否指向存在的提交，以及仓库本身是否完好 |
| 审查报告为 failed、inconclusive 或部分覆盖 | 查看报告列出的未审范围与原因（权限拒绝、达到轮次或预算上限、输出无效等）；这些都不算审查通过 |

wrapper 退出状态：64=参数/非 Git 工作区；127=CLI/Python 基础条件失败；124=执行超时；129/130/143=HUP/INT/TERM 中断；125=执行进程未能回收（会报告 PID）；空答复为 1，其他执行失败保留其非零状态。review 使用相同的 64/127/124/129/130/143 约定；正常完成退出 0，即使报告了问题也是 0。doctor 始终退出 0，按文字中的问题数量判断。

doctor 会刷新临时缓存，不修改业务文件。它只做部分中文全局规则的启发式检查，不覆盖英文或全部项目级规则，也不验证远端连接、额度、模型权限或 token 是否仍有效。当前运行时诊断和 skill 指令以中文为主；双语文档不改变这些输出。

## 架构与文档导航

| 模块 | 职责 | 实现 |
|---|---|---|
| channel（通道） | 调用、沙箱、进程组期限/清理、答复与日志、Git 证据 | `codex-exec.sh` + `run_codex.py` |
| detection（探测） | 共享基础检查、身份绑定缓存、原子写入、doctor | `backend.py` + `detect.py` + shell 入口 |
| routing（路由） | 显式委托请求的可选判据及确认纪律 | 命令 + `references/routing.md`；旧prompt/route静默兼容 |

v0.5.0 不注册UserPromptSubmit，不按每轮输入自动提醒或探测。SessionStart静默刷新基础条件，doctor按需报告；缓存有效期 8 小时，绑定 CLI 路径、Codex home、插件根目录与版本；未来时间、旧格式、身份变化和坏文件都会失效。缓存不保证当前认证有效，真正执行前总会重新检查登录。

阅读顺序和两种语言的对应页见[文档索引](docs/README.md)。设计见 [DESIGN.md](DESIGN.md)，模块职责见[能力图](spec/CAPABILITY-MAP.md)，精确合同见[通道](spec/channel.md)、[探测](spec/detection.md)和[路由](spec/routing.md)规格。发行变化见 [v0.21.0](docs/releases/v0.21.0.md)、[v0.20.0](docs/releases/v0.20.0.md)、[v0.19.0](docs/releases/v0.19.0.md)、[v0.18.0](docs/releases/v0.18.0.md)、[v0.17.0](docs/releases/v0.17.0.md)、[v0.16.0](docs/releases/v0.16.0.md)、[v0.15.0](docs/releases/v0.15.0.md)、[v0.14.0](docs/releases/v0.14.0.md)、[v0.13.2](docs/releases/v0.13.2.md)、[v0.13.1](docs/releases/v0.13.1.md)、[v0.13.0](docs/releases/v0.13.0.md)、[v0.12.6](docs/releases/v0.12.6.md)、[v0.12.5](docs/releases/v0.12.5.md)、[v0.12.4](docs/releases/v0.12.4.md)、[v0.12.3](docs/releases/v0.12.3.md)、[v0.12.2](docs/releases/v0.12.2.md)、[v0.12.1](docs/releases/v0.12.1.md)、[v0.12.0](docs/releases/v0.12.0.md)、[v0.11.0](docs/releases/v0.11.0.md)、[v0.10.0](docs/releases/v0.10.0.md)、[v0.9.0](docs/releases/v0.9.0.md)、[v0.8.6](docs/releases/v0.8.6.md)、[v0.8.5](docs/releases/v0.8.5.md)、[v0.8.4](docs/releases/v0.8.4.md)、[v0.8.3](docs/releases/v0.8.3.md)、[v0.8.2](docs/releases/v0.8.2.md)、[v0.8.1](docs/releases/v0.8.1.md)、[v0.8.0](docs/releases/v0.8.0.md)、[v0.7.1](docs/releases/v0.7.1.md)、[v0.7.0](docs/releases/v0.7.0.md)、[v0.6.0](docs/releases/v0.6.0.md)、[v0.5.3](docs/releases/v0.5.3.md)、[v0.5.2](docs/releases/v0.5.2.md)、[v0.5.1](docs/releases/v0.5.1.md) 与 [v0.5.0](docs/releases/v0.5.0.md)，后续修改见[未发布记录](docs/releases/unreleased.md)。

## 开发、贡献与反馈

开发流程与两类 AI 项目约定见 [开发流程](docs/development-workflow.md)；当前中文规格使用 `spec/<id>.md`，历史记录与当前维护任务分开。

从**本仓库根目录**运行免费离线验证：

```bash
/bin/bash scripts/validate.sh
```

总入口包含语法、清单必填字段、判决器自检、3 个 shell 产品套、34 个循环注册的 Python 回归套（其中 `reap-fake-endpoint` 在本机没有 codex 时跳过），以及源码发现回归和隔离策略 policy-only 套。v0.15.0 发布验证为 608 项 Python、53 项 shell 和 19 项 eval；实际 OS、宿主与真实模型证据另列，不计作离线通过。免费总验证不发起模型请求；doctor 规则测试已自行配置 CLI 桩、合成登录状态和临时日志，不再依赖外层 Codex 的安装或登录。[F8 实际修复验证](docs/verification/2026-10-08-f8-applied.md)包含无外层 CLI 和外层拒绝登录的结果。

开发约定、单独测试入口、付费 live 验证和双语维护规则见 [贡献指南](CONTRIBUTING.md)。问题和建议统一通过 [GitHub Issues](https://github.com/haigeerlab/delegate-plugin/issues) 反馈，Bug 提交步骤见下节。

## 报告 Bug

遇到插件异常时，请在本仓库的 GitHub Issues 中报告。安全问题不要公开提交，请按[安全政策](SECURITY.md)私下报告。

1. 先[搜索已有问题](https://github.com/haigeerlab/delegate-plugin/issues)，看是否有相同现象或解决方法；已有相同问题时，可补充你的复现信息。
2. 登录 GitHub，打开[新建 Issue](https://github.com/haigeerlab/delegate-plugin/issues/new/choose)，选择“Bug 报告 / Bug report”模板，用一句话概括故障作为标题。
3. 按模板填写能复现问题的信息后提交；不用模板时可复制下方清单。中文或英文均可。

```text
环境：操作系统、插件、Claude Code、Codex CLI、Python 和 Bash 版本
安装方式：远程 marketplace / 本地路径 / --plugin-dir
运行的命令：注明只读或 --write，移除任务中的私密内容
复现步骤：从什么状态开始，依次执行了什么
预期结果：应该发生什么
实际结果：发生了什么，是否每次都能复现
退出状态与错误：保留关键错误原文
/delegate:doctor：相关诊断片段
若涉及写入：Git 状态、是否有原有修改，以及失败后留下了哪些修改
```

版本可通过 `claude --version`、`codex --version` 等命令查看。提交前移除凭据、个人路径和业务源码；不要上传 `auth.json`、API key 或完整过程日志。更多说明见[贡献指南的报告问题章节](CONTRIBUTING.md#报告问题与提出建议)。

## 许可

本项目源码及随附文档采用 [MIT 许可证](LICENSE)，版权声明为 `Copyright (c) 2026 haigeerlab`。允许商业使用、修改和分发，分发时须保留版权声明与许可声明；软件按原样提供，不作担保。此处为中文摘要，以 LICENSE 中的英文标准全文为准。

插件目录内附有同文 [LICENSE](plugins/delegate/LICENSE)，确保单独分发或安装插件时也携带许可。
