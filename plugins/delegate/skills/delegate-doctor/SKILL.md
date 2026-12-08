---
name: delegate-doctor
description: "对 delegate 所选执行后端（Codex、Claude Code 或 AGY）或可用第二审查者执行无模型接入体检。当用户请求运行 doctor、/delegate:doctor、检查 delegate/Codex/Claude Code/AGY 委托条件或查看可用第二审查者时使用。"
---

# Delegate Doctor

按用户选定后端运行无模型体检，默认 Codex；先展示共享能力定义，再检查条件（能力说明不代表已可用）。支持 `codex`、`claude-code` 与 `agy`。

定位插件根目录（优先 `${PLUGIN_ROOT}`，其次 `${CLAUDE_PLUGIN_ROOT}`，否则若从工作区或源码加载则取本文件上两级目录，或回退 `~/.gemini/config/plugins/delegate`）：

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
python3 -B "${DELEGATE_ROOT}/scripts/review_doctor.py" [--backend codex|claude-code|agy]
```

检查可用第二审查者：

```bash
DELEGATE_ROOT="${PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"
[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"
python3 -B "${DELEGATE_ROOT}/scripts/review_doctor.py" --reviewers [--json]
```

- 三条路径最前面都列出默认模型：`~/.config/delegate/config.json`（或 `$XDG_CONFIG_HOME/delegate/config.json`）里三家的模型、推理档及来源；配置无效时照常跑完其余检查，退出 1。
- Codex 路径保留原 `hooks/doctor.sh`：刷新本地基础探测和临时缓存，检查部分中文全局 `AGENTS.md` 规则，不修改业务文件。
- Claude 路径在本机 Mac 的同一只读边界检查已有 `srt`/Node、CLI 版本/参数及原有认证；不调用 Codex 或模型、不安装、不登录、不改全局设置。
- AGY 路径检查 PATH 或 `DELEGATE_AGY_BIN` 指向的 `agy --version` 与 `--help` 非交互必需参数；因 `agy` 无无模型登录探针，认证与额度仍标未验证。
- 除配置无效外，退出 0 表示诊断完成，以文本的问题数量和未验证项为准；不代表远端、额度、模型权限或完整审查可用。
- `--reviewers [--json]` 对 Codex、Claude Code、AGY 三家各做一次无模型检查，列出谁能当第二审查者；仅一家可用时建议再开通一家，全部不可用时说明审查会记为「未审」。不阻止任何操作，退出 0。
