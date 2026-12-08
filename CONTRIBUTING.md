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

开发前阅读 [开发流程与 AI 约定](docs/development-workflow.md)。Codex 使用项目 `AGENTS.md`，Claude Code 使用项目 `CLAUDE.md`；当前中文规格统一放在 `spec/`，模块计划/任务放在 `tasks/<id>/`。历史原文见 [归档索引](docs/archive/pre-spec-guard/README.md)，不能重新作为活动任务执行。

## 修改与验证

保持修改聚焦。行为变更先增加能够复现故障的回归，再修复实现；不要通过削弱断言让测试变绿。修改相关规格与帮助说明，避免文档和实际行为分离。

从**本仓库根目录**运行免费离线总验证：

```bash
/bin/bash scripts/validate.sh
```

总入口检查 JSON/Python/Bash 语法、可执行位、清单必填字段、判决器自检、已注册的 shell 产品套和 Python 回归套。v0.15.0 发布验证为 608 项 Python、53 项 shell 和 19 项 eval（v0.14.0 为 595 项，v0.13.2 为 589 项，v0.13.1 为 589 项，v0.13.0 为 587 项，v0.12.6 为 551 项，v0.12.5 为 551 项，v0.12.4 为 548 项，v0.12.3 为 512 项，v0.12.2 为 506 项，v0.12.1 为 471 项，v0.12.0 为 466 项，v0.11.0 为 432 项，v0.10.0 为 388 项，v0.9.0 为 354 项，v0.8.6 为 343 项，v0.8.5 为 333 项，v0.8.4 为 330 项，v0.8.3、v0.8.2、v0.8.1、v0.8.0 同为 328 项，v0.7.1 为 253 项，v0.7.0 为 247 项，v0.6.0 为 196 项，v0.5.3 为 173 项，v0.5.2 为 166 项，v0.5.1 为 162 项，v0.5.0 为 157 项 Python）；总入口包含 34 个循环注册的 Python 回归套、源码发现回归和隔离策略 policy-only 套，实际 OS/宿主/live 证据另列。v0.4.0 的 52 条产品断言和 17 个 Python 回归仅是历史基线；免费总入口不调用模型；doctor 的四个规则检查通过 run_doctor 显式使用本套受控 CLI、合成登录状态和临时日志，不继承外层安装/认证判据。[本轮实际验证](docs/verification/2026-10-08-f8-applied.md)在无外层 Codex 环境通过整个总套，且无 CLI/外层拒绝登录两种场景的探测套各 19 条通过。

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

## 双语文档维护

- `README.md` 和根目录设计/规格保持中文；`README.en.md`、`CONTRIBUTING.en.md` 和 `docs/en/` 提供英文对应页。
- 先修正中文事实和阅读路径，再同步英文。两版表达可以适应读者，但参数、默认值、退出状态、权限、失败语义和验证范围必须一致。
- 当前维护文档保留双向语言切换；英文导航默认链接英文对应页。源码和历史资料若只有中文或原始语言，应明确说明。
- 文档中的任务示例可以翻译，命令名、选项、环境变量、路径和需要精确匹配的诊断/判决字符串保持原样。
- 历史资料保留原事实和勾选状态，用归档说明指向当前合同；不要把旧设计重写成已经实现的新行为。

修改文档后检查文件链接、章节锚点和代码块，执行 `git diff --check`。双语覆盖表在 [文档索引](docs/README.md)。

## 发版

发版准备由 `scripts/release-prepare.sh` 做到「只差你点头」：在本地新的发版分支上提交一次，不推送、不开 PR、不打标签、不动本机安装。合同见 [release-prepare 规格](spec/release-prepare.md)。

**1. 先写待发行说明。** 平时每个改动在 `docs/releases/unreleased.md` 和英文页的「已归入……」那段之后追加内容。发版前这两份要有：

```text
<!-- release-title: 本次发版的标题 -->

（可选导语）

## 本次的变更小节（一个或多个）

## 影响面

## 验证与已知限制
```

英文页对应 `## Impact` 和 `## Validation and known limitations`。标题行、至少一个变更小节、这两个小节缺一项，脚本报 `release_notes_incomplete` 停下。起因、影响面、验证与限制这些文字由人或调用它的会话写，脚本只搬运。

**2. 预演，再准备。** 先 `git fetch`，在与 `origin/main` 一致的干净工作区运行：

```bash
/bin/bash scripts/release-prepare.sh 0.11.0 --check
```

```bash
/bin/bash scripts/release-prepare.sh 0.11.0
```

`--check` 只检查、不写任何东西。正式运行会切出 `release/v<版本>`，改版本号、生成中英文发行说明、收回待发行说明、更新 README／文档索引／本指南里的当前发行链接与发布验证数字，跑完总验证、两项 `claude plugin validate`、`git diff --check` 和 spec-guard 的 `verify-artifacts` 后提交一次。总验证在 8 核本机约 2 分钟（回归套件并行跑），在 Claude Code 里请用后台方式运行。

**3. 看输出。** 标准输出是一份 JSON（`schema` 为 `delegate.release-prepare/v1`）：退出 0 且 `status` 为 `ready` 才算备好；否则看 `reason`（固定诊断码）和 `checks` 里哪一项、退出码多少。检查失败时脚本会删除本次新建的发版分支、回到原分支，不留提交；同一版本重跑会复用已有的发版提交，分支被别人改过则报 `release_branch_conflict`。

**4. 人来做的七步。** JSON 的 `human_steps` 逐条给出命令和原因：推送并开 PR、合并、在合并提交上打附注标签、`gh release create --verify-tag`、Claude Code 侧升级、Codex 侧改 `ref` 并升级、重开会话与 ⌘Q。delegate 是流水线自己用的插件，这七步都要用户同意。

脚本按固定措辞找要改的句子（`scripts/release_prepare.py` 的 `anchors()`）。改 README、文档索引或本指南里的当前发行、发布验证句子时，同步改那张锚点表和 `scripts/tests/test-release-prepare.py`；措辞对不上时脚本报 `release_docs_anchor_missing` 停下，不会猜着改。

## 提交 Pull Request

使用独立分支提交范围清晰的 PR。说明具体问题、修改后的行为或阅读路径，以及运行过的验证和限制。行为修改、文档同步与必要测试可以一起审查；避免混入无关重构。

提交前确认清单和相关验证通过，检查真实 diff。写模式委托无论成功或失败都可能留下修改，不能仅凭模型自述认定结果正确。

本项目采用 [MIT 许可证](LICENSE)。贡献时请确保所提交内容与该许可兼容，并保留第三方材料必要的版权及许可声明。
