# AGENTS.md

- 项目简介：delegate 跨后端只读审查与受控执行委托插件（Bash 3.2 + Python 3.9+ 标准库；提交/PR 中文，中文合同 `spec/` 与英文 `docs/en/` 同步）。
- 检查命令：全量 `PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh`，快检查加 `--quick`；Python 用 `-B`。
- 规格与任务：`spec/CAPABILITY-MAP.md`、`spec/<id>.md`、`tasks/<id>/`（详见 `docs/development-workflow.md`）。
- 红线：禁止直推 `main`；改动 `.github/`、版本清单、权限、密钥或 `.agent/config.json` 属于 T4，禁止自动合并，须人工确认。
- 隐私与授权：公开仓严禁提交本机路径、用户名或明文密钥；付费 live 验证与外部委托另需显式授权。
