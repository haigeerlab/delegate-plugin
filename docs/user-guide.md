# delegate 用户与排障手册

简体中文 | [English](en/user-guide.md)

本手册承接根目录 [README](../README.md) 下沉的进阶细节，包含执行参数与进程组回收、三后端原生边界、自动接管两轮复审协议、Codex 写模式信任防污染原理、20 条故障排查与退出码全表、本地源码加载与 Bug 报告模板。

## 进阶参数与超时进程回收

`/delegate:run` 的执行参数（`--resumable` 到 `--rules-file`）同时适用于 Codex 与 AGY 后端（Claude Code 后端只做只读审查）；完整参考见 [run 参考](../plugins/delegate/references/run.md)。

- 直接运行源码脚本时在**业务 Git 项目目录**执行，任务必须作为单个完整参数传入：
  ```bash
  bash /path/to/delegate-plugin/plugins/delegate/scripts/codex-exec.sh --write "按已确认方案修复并测试"
  ```
- **超时与进程回收**：wrapper 默认执行期限 **540 秒**（Claude Bash tool timeout 可设为 `600000` ms）；`DELEGATE_TIMEOUT_SECONDS` 仅能缩短默认期限（正整数，超过 540 按 540，非法回落 540）。`--timeout <秒>` 可放大到 541～7200 秒并忽略该环境变量，且**必须以宿主后台模式调用**（超过 540 秒即须后台）。认证探测每项最多 5 秒。到期或收到 TERM/INT/HUP 中止时，先冻结 Codex，再逐个向后代进程组发 TERM（最多等 2 秒）后强杀，并将残留清单输出到 stderr（不含前置探测与后置 Git 检查）。

## 三后端只读审查与自动接管复审

三家后端共用同一上下文、快照与结果合同，各自回归对应 CLI 的原生只读边界：
- **Codex**：`read-only` 沙箱与 `approval_policy="never"`；
- **Claude Code**：原版 Claude ≥2.1.295，仅只读审查（拒绝 `--write` / `--effort`，默认 12 轮、可选预算），通过原生 `--safe-mode`、`--restricted`、工具白名单 / `--disallowedTools` 与进程组有界执行；
- **Antigravity（AGY）**：`--mode plan --sandbox --output-format json --json-schema`。

`claude` 与 `agy` 默认从 `PATH` 解析，也可通过 `DELEGATE_CLAUDE_BIN`、`DELEGATE_AGY_BIN` 指定绝对路径。Claude 路径沿用原版 CLI 本机认证，拒绝自定义认证目录、API/provider 环境覆盖及本地管理配置。详参 [claude-review 合同](../spec/claude-review.md) 与 [AGY 后端合同](../spec/agy-backend.md)。

直接调用终端底层脚本示例：

```bash
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend claude-code --review-context /path/review.json --model sonnet "审查指定范围"
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend codex --review-context /path/review.json "审查同一范围"
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend agy --review-context /path/review.json "审查同一范围"
```

### 自动接管：分流与复审（v0.10.0+）

供自动返工调用方使用（详参 [auto-takeover-review.md](../spec/usage/auto-takeover-review.md)）：
1. **第一轮审查并分流**：运行 `/delegate:review --backend auto --author-host <主开发> --base <基准> --head <头> "<任务与验收标准>"` 保存 `round1.report.json`（调用方若需避免大报告灌入会话上下文，可追加 `--summary-only` 仅收 `<=3 KiB` 摘要并通过 `report_path` 按需读取全量文件）。仅当 `execution_status=completed` 且有结论时向下看；`severity` 为 `blocking`（及缺失或未知值）须返工，判据见 [review-severity](../spec/review-severity.md)。
2. **返工后复审**：使用同一 `--base`、新的 `--head` 并传入 `--previous-report round1.report.json`。上一轮阻断逐条进 `recheck.items` 标 `resolved` 或 `unresolved`，`findings` 仅放新问题；须同时核对 `recheck.previous_fingerprint` 与本轮 `scope.fingerprint` 一致。合同见 [review-recheck](../spec/review-recheck.md)。

## 写模式与 Codex 项目信任防污染

Codex 在 `workspace-write` 沙箱第一次进入未登记信任的仓库时，会往 `~/.codex/config.toml`（或 `$CODEX_HOME/config.toml`）追加 `[projects."<仓库路径>"] trust_level = "trusted"`。为避免污染配置，delegate 在写模式前只读检查该文件：无条目时通过 `-c projects={"<仓库路径>"={trust_level="trusted"}}` 仅对本次运行临时信任；已有条目（含 `untrusted`）时原样按用户设置运行；在 git worktree 里键为主仓库路径。读不准时（非 UTF-8、路径含引号/反斜杠等）不加参数并在 stderr 提示。详参 [write-trust 合同](../spec/write-trust.md)。

## 本地源码加载与缓存注意

- **本地注册 marketplace**：
  ```bash
  git clone https://github.com/haigeerlab/delegate-plugin.git
  cd delegate-plugin
  claude plugin marketplace add "$PWD"
  claude plugin install delegate@delegate-marketplace
  ```
  本地验证安装通常使用缓存副本，改源码后须更新并核对 `installPath` 再开新会话或 `/reload-plugins`。
- **开发调试显式加载源码**：`claude --plugin-dir /path/to/delegate-plugin/plugins/delegate`（与远程安装二选一即可）。发行源码由 `v0.22.2` 标签固定，`main` 持续演进。

## 故障排查与退出码

### 退出状态约定

- `0`：正常完成（`review` 即使报出 `findings` 也退出 `0`；`doctor` 始终退出 `0`，按诊断数量判断）
- `1`：空答复（或其他执行失败保留原非零状态）
- `64`：参数错误或非 Git 工作区（含模型名语法非法或跨后端模型族混用）
- `124`：执行超时
- `125`：执行进程未能完整回收（stderr 会报告残留 PID）
- `127`：CLI / Python 基础条件或仓库前置条件失败
- `129` / `130` / `143`：HUP / INT / TERM 中断

### 常见症状对照表

| 症状 | 检查与下一步 |
|---|---|
| 命令找不到 | 检查已加载插件、命名空间和安装来源；更新后启动新会话，开发时可用 `--plugin-dir` |
| Codex 缺失或版本命令失败 | `codex --version`；修复安装与 `PATH` |
| 未登录、API key 登录或未知认证 | `codex login status`；执行 `codex login` 选择 ChatGPT 登录 |
| 没有自动出现委托提议 | 非故障：v0.5.0 起仅在你明确请求委托时出现；直接输入任务或 `/delegate:run` / `review` |
| 不是 Git 工作区（64） | 进入业务 Git 仓库；无非 Git 绕过开关 |
| 参数错误（64） | 查 `/delegate:help` 或脚本 `--help`；直跑脚本时把任务作为单个参数 |
| 超时（124） | 看日志尾部和 Git 状态，核实任务规模；人工决定是否重试 |
| 失败或空答复 | 查错误、日志路径和真实 diff；失败修改不会自动撤销 |
| 停在等待确认 | 检查全局/项目 `AGENTS.md`，为仅交互流程章节注明非交互豁免 |
| `review` 报缺少范围（64） | 提供 `--paths`、`--base`、`--changes` 或 `--context` 之一；可用 `--dry-run` 预览 |
| Claude / AGY 后端条件不足（127） | 运行 `/delegate:doctor --backend claude-code\|agy`；核对版本、权限或设置 `DELEGATE_CLAUDE_BIN` / `DELEGATE_AGY_BIN` |
| Claude 后端报 `native_authentication_environment_unverified` | 用 `env \| cut -d= -f1 \| grep -E '^(ANTHROPIC_\|CLAUDE_)'` 仅列变量名核对，去掉自定义认证目录/API key/非官方 `ANTHROPIC_BASE_URL` 后重试（桌面端官方默认地址自动放行） |
| `codex_inline_input_limit` / `agy_inline_input_limit` | 审查输入超 1 MiB 且不自动截断；缩小 `--paths` 或加 `--exclude` 分批审查 |
| `codex_turn_failed` / `codex_output_schema_rejected` | 升级至 v0.8.5+，核对 `codex login status`、额度与网络后人工决定是否重试 |
| `repository_has_no_commits`（127） | 仓库尚无任何提交（无 HEAD）；`git commit` 一次再使用 `/delegate:review` |
| `fingerprint_inputs_inconsistent`（127） | 确认两个提交都存在且审查期间未改动仓库后重试 |
| `previous_report_*`（127） | 改用上一轮 `/delegate:review` 标准输出 JSON 并保持 `--paths`/`--exclude`/基准参数一致 |
| `decisions_file_*`（127） | 核对文件非软链、≤ 32 KiB、合法 UTF-8、无重复键且符合 `schema_version: 1`（≤ 50 条） |
| `recheck_invalid` | 模型未对上一轮每条阻断恰好给出一条裁决，整次判 `failed`，人工决定重试 |
| `git_probe_failed`（127） | 核对 `--base`/`--head` 提交存在且 Git 仓库完好 |
| 审查报告为 `failed` / `inconclusive` / 部分覆盖 | 查看未审范围与原因（拒权、达限、输出无效等）；一律不视作通过 |

> `doctor` 刷新 8 小时临时缓存（绑定 CLI 路径、Codex home、插件根与版本），不改业务文件；仅对部分中文全局规则做启发式检查，不验证远端连接或额度。

## 架构模块与历史验证基线

| 模块 | 职责 | 实现 |
|---|---|---|
| `channel` | 调用、沙箱、进程组期限/清理、答复与日志、Git 证据 | `codex-exec.sh` + `run_codex.py` |
| `detection` | 共享基础检查、身份绑定缓存、原子写入、`doctor` | `backend.py` + `detect.py` + shell 入口 |
| `routing` | 显式委托请求的可选判据及确认纪律 | 命令 + `references/routing.md` |

- **历史已验证环境备注**：Codex 执行路径沿用 v0.4.0 验证基线（Claude Code 2.1.291、Codex CLI 0.160.0、Python 3.10、Bash 3.2，未验证 Windows）；Codex 0.162.1 源命令迁移生成 skill 的 UTF-8 体积上限为 4000 字节。真实双方向审查及 S7/F8 验证证据见 [交付状态](verification/2026-10-13-delegate-delivery-status.md)、[S7 输出回读](verification/2026-10-14-delegate-s7-output-readback-result.md) 与 [F8 验证](verification/2026-10-08-f8-applied.md)。

## 报告 Bug 模板

遇到问题请先搜索 [GitHub Issues](https://github.com/haigeerlab/delegate-plugin/issues)（安全漏洞请按 [SECURITY.md](../SECURITY.md) 私下报告），提交时请移除凭据、个人路径与业务源码（勿传 `auth.json` 或完整过程日志）：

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
