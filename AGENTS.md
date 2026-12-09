# delegate 开发约定

- 先读 `docs/development-workflow.md`、`CONTRIBUTING.md` 和涉及模块的 `spec/<id>.md`。
- 当前中文合同在 `spec/`，英文对应页在 `docs/en/`（`spec/usage/` 内部使用示例豁免双语）；行为或合同修改须同步两版。
- 保持 Bash 3.2 兼容；用 `/bin/bash` 执行 shell 测试，Python 用 `-B` 避免向源码目录写缓存。
- 全量检查：`PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh`；快检查：`PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh --quick`。
- 付费 live 验证、委托给其他执行器、提交、推送及发布分别需要相应授权；非交互 `codex exec` 不等待人回复，只完成已授权范围。
- 归档 `.md.txt` 是原始证据，不是当前任务；不要修改其内容或追认旧勾选。`DONE` 不代表历史人工批准或远端交付。

<!-- shared:begin -->
## 提交信息与 PR 语言

- 本项目的提交信息、PR 标题和 PR 描述一律用中文，写清楚改了什么、为什么改，不能全英文。
- 文件路径、命令、代码标识符（函数名、变量名、配置项）和 `fix:`、`feat:`、`docs:`、`chore:` 等前缀保持原样，不翻译。
- 末尾自动附加的署名行（如 `Co-Authored-By`、`Signed-off-by`）保持原样。
- 代码和代码注释仍按仓库原有语言，不因本规则改动；已有的英文提交历史不改。
- 例外：给不归本团队的外部开源项目提 PR 时，须先询问用户，再跟随对方仓库的语言。

## 合并（`WORKFLOW-LITE` + 规范 F3）

- 已通过本机全量测试与槽位 3 独立只读红线终检（0 阻断）、不改 `.github/` / 权限 / 密钥 / 发版版本号的低风险 PR，开完 PR 直接执行 `gh pr merge <PR#> --auto --squash --delete-branch`（CI 已绿则直接 `--squash --delete-branch`）。
- 高风险 / T4 PR 与详细授权边界见 [docs/boundaries-and-auth.md](docs/boundaries-and-auth.md)。
<!-- shared:end -->
