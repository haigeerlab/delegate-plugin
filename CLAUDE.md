# delegate 开发约定

- 开发流程与验收规矩见 [docs/development-workflow.md](docs/development-workflow.md)（按需阅读，不默认常驻内联）。
- 能力图 `spec/CAPABILITY-MAP.md`，模块合同 `spec/<id>.md`（`spec/usage/` 内部使用示例豁免双语），隔离 `tasks/<id>/{plan,todo}.md`（以 `.agent/config.json` 为准）。
- 保持 Bash 3.2 兼容；用 `/bin/bash` 执行 shell 测试，Python 用 `-B` 避免写缓存。
- 全量检查：`PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh`；快检查：`PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh --quick`。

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
