---
description: delegate 所选后端（Codex / Claude Code / AGY）的无模型接入体检
argument-hint: "[--backend codex|claude-code|agy] | --reviewers [--json]"
allowed-tools: Bash
---

按用户选定后端运行，默认 Codex；先展示共享能力定义，再检查条件，能力说明不代表已可用：

```bash
python3 -B "${CLAUDE_PLUGIN_ROOT}/scripts/review_doctor.py" [--backend codex|claude-code|agy]
```

三条后端路径最前面都列出默认模型：`~/.config/delegate/config.json`（或 `$XDG_CONFIG_HOME/delegate/config.json`）里各家的模型、推理档及来源；配置无效时照常跑完其余检查，退出 1。
Codex 路径保留原 `hooks/doctor.sh`：刷新本地基础探测和临时缓存，检查部分中文全局 AGENTS.md 规则，不修改业务文件。
Claude 路径在本机 Mac 的同一只读边界检查已有 srt/Node、CLI 版本/参数及原有认证；不调用 Codex 或模型、不安装、不登录、不改全局设置。
AGY 路径检查 PATH 或 `DELEGATE_AGY_BIN` 指向的 `agy --version` 与 `--help` 必需参数；因 `agy` 无无模型登录探针，认证与额度仍标未验证。
除配置无效外，退出 0 表示诊断完成，以文本的问题数量和未验证项为准；不代表远端、额度、模型权限或完整审查可用。

`--reviewers [--json]` 对 Codex、Claude Code、AGY 三家各做一次无模型检查，列出谁能当第二审查者；仅一家可用时建议再开通一家，全不可用时说明审查会记为「未审」。不阻止任何操作，退出 0。
