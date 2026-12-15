# Delegate 帮助与环境体检说明

`help` 与 `doctor` 均按需通过 CLI 或斜杠命令（`/delegate:help`、`/delegate:doctor`）触发，不在每轮对话常驻加载。

定位插件根目录（优先 `${PLUGIN_ROOT}`，其次 `${CLAUDE_PLUGIN_ROOT}`，否则若从工作区或源码加载则取本文件上两级目录，或回退 `~/.gemini/config/plugins/delegate`）：

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
```

## 无模型帮助（`/delegate:help`）

```bash
/bin/bash "${DELEGATE_ROOT}/scripts/delegate-exec.sh" --help
```

- 依据共享能力定义输出审查、执行、后端参数与退出码（`64` 参数错误、`127` 条件不足、`124` 超时、`130/143/129` 中断），不启动模型或诊断。
- 常用示例：
  - `review --backend claude-code --paths src/login --model sonnet`
  - `review --backend agy --paths src/login --model gemini-4-carbon-low`
  - `review --base main --head HEAD --previous-report /path/round1.report.json`
  - `run --backend agy --write 按已确认方案修复并运行相关测试`
  - `run --resume <runId> [--write] -- "<用户答复>"`
  - `doctor --backend agy`

## 无模型条件体检（`/delegate:doctor`）

```bash
python3 -B "${DELEGATE_ROOT}/scripts/review_doctor.py" [--backend codex|claude-code|agy]
python3 -B "${DELEGATE_ROOT}/scripts/review_doctor.py" --reviewers [--json]
```

- 最前面列出默认模型配置（`~/.config/delegate/config.json` 或 `$XDG_CONFIG_HOME/delegate/config.json`）；配置无效时照常跑完其余检查并退出 1。
- **Codex 路径**：复用 `hooks/doctor.sh` 刷新本地基础探测与缓存，检查部分全局 `AGENTS.md` 规则。
- **Claude 路径**：只读检查 Mac 本机 `srt`/Node、CLI 版本与参数及原有认证；不调用模型、不安装、不登录、不改全局设置。
- **AGY 路径**：检查 PATH 或 `DELEGATE_AGY_BIN` 指向的 `agy --version` 与 `--help` 非交互必需参数；因 `agy` 无无模型登录探针，认证与额度标为未验证。
- **`--reviewers [--json]`**：一次检查 Codex / Claude Code / AGY 三家，列出可用第二审查者（JSON schema `delegate.reviewers/v1`）；全部不可用时不阻断其它操作，仅提示审查将记为「未审」。除配置无效外，退出 0 表示诊断完成。
