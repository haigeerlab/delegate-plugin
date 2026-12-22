# 贡献指南

简体中文 | [English](CONTRIBUTING.en.md)

感谢你帮助改进 delegate。先阅读 [README](README.md)、[设计与边界](DESIGN.md)和涉及模块的[当前规格](docs/README.md)。历史任务记录用于理解背景，不覆盖当前合同。

## 报告问题与提出建议

先搜索 [GitHub Issues](https://github.com/haigeerlab/delegate-plugin/issues) 中已有的问题。新问题请包含：

- Claude Code、Codex CLI、Python、Bash、操作系统和插件版本；
- 安装方式（远程 marketplace、本地路径或 `--plugin-dir`）；
- 最小复现步骤、预期行为、实际行为和退出状态；
- `/delegate:doctor` 的相关诊断及必要的日志片段；
- 写模式问题的 Git 状态，说明是否有原有未提交修改。

只提供复现所需的信息。提交前移除凭据、个人路径、业务源码和其他无关私密内容；不要上传 `auth.json`、API key、完整过程日志或缓存中的本机身份路径。

## 开发准备

安装依赖见 [README 前置条件](README.md#前置条件)。从本仓库根目录检查清单：

```bash
claude plugin validate .
claude plugin validate ./plugins/delegate
```

开发加载要在业务 Git 项目中显式使用源码插件目录：

```bash
claude --plugin-dir /path/to/delegate-plugin/plugins/delegate
```

不要以安装版本号相同推断源码内容已加载。远程缓存、本地路径和重载方式见 [更新与卸载](README.md#更新与卸载)。

## 项目 AI 与流程约定

开发前阅读 [开发流程与 AI 约定](docs/development-workflow.md)。Codex 使用项目 `AGENTS.md`，Claude Code 使用项目 `CLAUDE.md`；仓内深度 L1 文档、ADR 与活跃 `spec/<id>.md` 统一使用简体中文，历史 `tasks/` 与早期归档已随文档标准化清理（完整历史留存于 Git）。

## 修改与验证

保持修改聚焦。行为变更先增加能够复现故障的回归，再修复实现；不要通过削弱断言让测试变绿。修改相关规格与帮助说明，避免文档和实际行为分离。

从**本仓库根目录**运行免费离线总验证：

```bash
/bin/bash scripts/validate.sh
```

总入口检查 JSON/Python/Bash 语法、可执行位、清单必填字段、Skill frontmatter、Bash 3.2 兼容、判决器自检、已注册的 3 个 shell 产品套和 28 个循环注册的 Python 回归套，以及仓库脚本与清单一致性回归。v0.21.0 已通过 `scripts/validate.sh` 离线全量验证（历史基线：v0.15.0 为 608 项 Python、53 项 shell 和 19 项 eval；v0.14.0 为 595 项……v0.5.0 为 157 项 Python）；实际 OS/宿主/live 证据另列。v0.4.0 的 52 条产品断言和 17 个 Python 回归仅是历史基线；免费总入口不调用模型；doctor 的四个规则检查通过 run_doctor 显式使用本套受控 CLI、合成登录状态和临时日志，不继承外层安装/认证判据（早期 F8 实测记录已留存于 Git 历史）。

文件语法发现仅排除根目录 `.git` 和已忽略的本机私有 `.agent/acceptance` 验收产物，避免把 0600 安装备份当作可执行源码；不忽略其他 `.agent` 文件、相似目录名或产品源码。私有证据按相应批次另行核对，产品套全部保留。发现规则回归为 `python3 -B scripts/tests/test-validation-discovery.py`，使用隔离夹具，不调用模型。

修改源命令时，免费总套还检查 Codex 0.162.1 的自动迁移大小约束：生成 skill 的 UTF-8 正文和包装合计不能超过 4000 字节，超限会被跳过而不使安装失败。命令入口保持简洁，详细开发记录放在文档中；该离线检查不代替真实安装或宿主体验验收。

需要定位失败时可单独运行：

```bash
/bin/bash plugins/delegate/tests/test-channel.sh
/bin/bash plugins/delegate/tests/test-detection.sh
/bin/bash plugins/delegate/tests/test-routing.sh
python3 -B plugins/delegate/tests/test-backend.py
python3 -B plugins/delegate/tests/test-channel-regressions.py
python3 -B plugins/delegate/tests/test-command-migration.py
/bin/bash evals/propose-not-auto.sh --scaffold-only
/bin/bash evals/routing-fitness.sh --scaffold-only
```

免费桩只能验证确定性调用和进程合同，不能证明真实 CLI 沙箱或模型行为。以下命令**会调用模型并消耗额度**，不进入总验证，按明确的验证目的主动执行：

```bash
/bin/bash plugins/delegate/tests/test-channel.sh --live
/bin/bash evals/propose-not-auto.sh
/bin/bash evals/routing-fitness.sh
```

eval 显式用 `--plugin-dir` 加载源码；退出 0=PASS、1=FAIL、2=NORUN。routing-fitness 只接受首个非空行的完整“判断：委托”或“判断：自己做”。`claude -p` 单轮不能证明交互式“该提议时总会提议”，全局规则仍可能影响结果。更多细节见 [路由规格](spec/routing.md)。

保持 Bash 3.2 兼容：变量用 `${VAR}`，空数组用 `${ARR[@]+"${ARR[@]}"}` 守卫，不使用 `cmd | grep -q`。测试入口用 `/bin/bash`，避免 zsh 重定向行为影响结果。

## 文档语言边界

- 对外门面保留双语：`README.md` / `README.en.md`、`CONTRIBUTING.md` / `CONTRIBUTING.en.md`、`SECURITY.md` / `SECURITY.en.md`。
- 仓内深度文档（`docs/PRD.md`、`docs/ARCHITECTURE.md`、`docs/GLOSSARY.md`、`docs/FLOWS-AND-STATES.md`、`docs/decisions/`、`docs/user-guide.md`、`docs/development-workflow.md` 与活跃 `spec/`）统一**单语简体中文**，不再维护双份 Spec 镜像。
- 文档中的参数、默认值、退出状态、权限、失败语义和诊断码须与源码及 `plugins/delegate/interface.json` 保持一致。
- 修改文档后检查文件链接、章节锚点和代码块，执行 `git diff --check`。文档索引见 [docs/README.md](docs/README.md)。

## 发版

> **现行发版入口（v0.21.0 起）**：插件发版统一走 `autopilot solo-release`（由 `autopilot-hub` 统一编排版本递增、附注 Tag、Release 与三宿主安装验证）。历史 `scripts/release-prepare.sh` 流程已退役（完整历史留存于 Git）。

1. 先在 `docs/releases/unreleased.md` 补充待发行说明（`CHANGELOG.md` 只追加不重写旧记录）。
2. 通过 `autopilot-hub` 提供的 `plugins/autopilot/scripts/cli.py solo-release --repo . --version <X.Y.Z> --json` 预览，确认后加 `--execute` 与 `--confirm-file` 执行。
3. 发版完成后确认 `docs/releases/v<版本>.md` 存在（CI `release-tag.yml` 读取该文件生成 Release 说明）。

## 提交 Pull Request

使用独立分支提交范围清晰的 PR。说明具体问题、修改后的行为或阅读路径，以及运行过的验证和限制。行为修改、文档同步与必要测试可以一起审查；避免混入无关重构。

提交前确认清单和相关验证通过，检查真实 diff。写模式委托无论成功或失败都可能留下修改，不能仅凭模型自述认定结果正确。

本项目采用 [MIT 许可证](LICENSE)。贡献时请确保所提交内容与该许可兼容，并保留第三方材料必要的版权及许可声明。
