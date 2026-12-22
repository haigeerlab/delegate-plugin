# delegate

[简体中文](README.md) | English

**Hand a scoped code review or settled execution task to another executor (Codex, Claude Code, or Antigravity / AGY) and get back structured reports and Git change evidence.** Read-only review supports all three backends (`--backend auto` prefers a cross-vendor reviewer); general execution runs on Codex or AGY. The main session retains design judgment and final verification while process logs remain local.

- Repository: [haigeerlab/delegate-plugin](https://github.com/haigeerlab/delegate-plugin) · Current release: [v0.23.0](https://github.com/haigeerlab/delegate-plugin/releases/tag/v0.23.0) · [User & Troubleshooting Guide (in Chinese)](docs/user-guide.md) · [Documentation Index (in Chinese)](docs/README.md)

## Use cases and boundaries

Establish scope before delegating; writing files requires explicit user authorization in the current turn. Since v0.21.0, each backend uses its CLI's native read-only or restricted sandbox boundary, and AGY exposes **2 slim core skills (`delegate-review`, `delegate-run`)**, loading [routing.md](plugins/delegate/references/routing.md) and [doctor-and-help.md](plugins/delegate/references/doctor-and-help.md) on demand.

| Use case | Recommended approach |
|---|---|
| Code review, regression hunt, security/delivery audit | `/delegate:review` (read-only) with `--paths` or `--base`/`--head` |
| Cross-file exploration, call-chain tracing, log reading | `/delegate:run` in default read-only mode |
| Single settled implementation task or batch mechanical edit | `/delegate:run --write` (requires explicit authorization and acceptance criteria) |
| Requirements, architectural trade-offs, final verification, 1-line edit | Keep in the main session |

| Backend | Capabilities | Native read-only boundary | Best used for |
|---|---|---|---|
| **Codex** (`codex`) | Read-only review + execution (`--write`) | `read-only` sandbox & `approval_policy="never"` | Cross-vendor review or running settled tasks/tests |
| **Claude Code** (`claude-code`) | Read-only review only (rejects `--write`) | `--safe-mode`, `--restricted`, disallowed write tools | Requesting an independent Claude review from Codex or AGY |
| **Antigravity** (`agy`) | Read-only review + execution (`--write`) | `--mode plan --sandbox --output-format json` | Adding Google-model review perspective or execution |

> The plugin provides no automatic retries or team quota management, never runs `git commit` or `push`, and does not guarantee correctness; both modes require a Git working tree (`/delegate:review` requires at least one commit / HEAD).

## Prerequisites

| Dependency | Requirement |
|---|---|
| Claude Code / Codex / AGY | At least one host installed; target backend CLIs available on `PATH` (or via `DELEGATE_CLAUDE_BIN` / `DELEGATE_AGY_BIN`) |
| Backend auth boundaries | Codex requires ChatGPT login (`codex login status` shows `Logged in using ChatGPT`; API keys rejected); Claude review backend requires official Claude ≥2.1.295 signed in |
| Runtime & project | Python 3, Git, Bash (macOS Bash 3.2 compatible); target must be a Git working tree |

## Installation across hosts

| Claude Code | Codex | Antigravity (AGY) |
|---|---|---|
| `claude plugin marketplace add haigeerlab/delegate-plugin` | `codex plugin marketplace add haigeerlab/delegate-plugin --ref v0.23.0` | `agy plugin install <local-clone>/plugins/delegate` |
| `claude plugin install delegate@delegate-marketplace` | `codex plugin add delegate@delegate-marketplace` | Or link/copy `plugins/delegate` to `~/.gemini/config/plugins/delegate` |
| Exposes `/delegate:review`, `/delegate:run`, `/delegate:doctor`, `/delegate:help` | Migrated skills: `source-command-review\|run\|doctor\|help` | Natively exposes `delegate-review` and `delegate-run` |

## 1-minute quick start & example output

**Step 1: Model-free readiness check** (checks default Codex, or pass `--backend claude-code` / `--backend agy`):

```text
/delegate:doctor
```

**Step 2: Run your first cross-vendor read-only review** (or `/delegate:run` for read-only inspection):

```text
/delegate:review --backend auto --author-host claude-code --base main --head HEAD "Audit contract consistency and boundary risks"
```

Completed reviews emit a structured JSON report and private log paths (excerpt below; full contract in [plugins/delegate/README.en.md](plugins/delegate/README.en.md)):

```json
{
  "schema_version": 1,
  "execution_status": "completed",
  "review_outcome": "findings",
  "reviewer": { "vendor": "openai", "backend": "codex", "selection": "cross_vendor" },
  "findings": [{ "severity": "blocking", "title": "...", "file": "src/auth.py", "line": 42 }]
}
```

**Step 3 (optional): Authorize write-mode delegation and verify Git evidence**

```text
/delegate:run --write "Fix the null dereference in src/auth.py using the agreed approach and run tests"
```

After a write-mode run finishes, the output appends a Git verification summary so the main session can inspect real diffs before committing:

```text
baseline HEAD: a1b2c3d (pre-existing dirty files: 0)
git status --short: M src/auth.py
git diff --stat: src/auth.py | 6 ++++--
```

## High-frequency commands & options

| Entry / option | Purpose | Typical example |
|---|---|---|
| `/delegate:review` | Three-backend read-only review (`codex` / `claude-code` / `agy` / `auto`) | `--paths src/payments --changes working-tree --dry-run` |
| `/delegate:run` | Codex or AGY general delegation (read-only by default) | `--backend agy --write "Apply fix and run tests"` |
| `/delegate:doctor` | Model-free check of backend CLI, auth state, and available reviewers | `--reviewers --json` |
| `/delegate:help` | Local usage, exit codes, and migration reference | Run inside session |
| `--resumable` / `--resume` / `--continue` | Multi-turn resumable delegation (Codex and AGY only) | See [Resumable delegation](plugins/delegate/README.en.md#resumable-delegation) |
| `--timeout <541..7200>` | Extend deadline (caller must invoke in host background mode) | See [Long tasks](plugins/delegate/README.en.md#long-tasks) |
| `--previous-report` / `--decisions-file` | Re-review previous blocking items and pass settled decisions | See [User Guide (in Chinese)](docs/user-guide.md) |

## Output and verification

- **Standard & write-mode output**: Returns the final answer, model/effort hints, and log path; `--write` adds baseline HEAD, `git status --short`, `git diff --stat`, and `git diff --cached --stat`. Failures, timeouts, or interrupts **never roll back** edits and still print the Git verification block to stderr.
- **Logs & evidence retention**: `run` logs and result files (`<runId>.result.json`, `<runId>.answer`) live under `${TMPDIR:-/tmp}/delegate/` (retains latest 50 pairs; chain state 14 days); `review` reports live under `${TMPDIR:-/tmp}/delegate-review/`. Copy evidence to your project directory if needed and strip local paths before sharing publicly.
- **No persistent Codex trust writes**: Before `--write`, delegate inspects `~/.codex/config.toml` read-only and passes `-c` for per-run trust without writing to disk. For deadline reclamation, exit codes, and all 20 troubleshooting entries, see the [User & Troubleshooting Guide (in Chinese)](docs/user-guide.md).

## Position in the haigeerlab AI Harness

- **Standalone ready**: Zero runtime dependencies on `spec-guard`, `autopilot`, or `agent-skills`; works independently in any Git repo for cross-vendor reviews.
- **Role in the Harness**: Serves as **Slot 3 (independent red-line audit & re-review)** in the [autopilot-hub](https://github.com/haigeerlab/autopilot-hub) 5-slot pipeline. [kb-plugin](https://github.com/haigeerlab/kb-plugin) also **read-only collects** `delegate` result snapshots at Claude `SessionEnd` into its compile queue.
- **Sibling repositories**: [autopilot-hub](https://github.com/haigeerlab/autopilot-hub) (Governance core) · [kb-plugin](https://github.com/haigeerlab/kb-plugin) (Slots 0/4 vault) · [spec-guard-plugin](https://github.com/haigeerlab/spec-guard-plugin) (Slot 1 multi-module specs) · [agent-relay](https://github.com/haigeerlab/agent-relay) (Low-frequency optional relay). Archived (inactive): [module-crew](https://github.com/haigeerlab/module-crew) and `session-protocol`.

## Updates and uninstalling

- **Updating**: On Claude Code, run `claude plugin update delegate@delegate-marketplace` and start a new session; on Codex, bump `--ref` to the latest release tag and rerun `codex plugin add`; on AGY, rerun `agy plugin install <local-clone>/plugins/delegate`. (Local `--plugin-dir` loading is documented in the [User Guide (in Chinese)](docs/user-guide.md).)
- **Uninstalling**: Run `claude plugin uninstall delegate@delegate-marketplace` (and optionally `claude plugin marketplace remove delegate-marketplace`), `codex plugin remove delegate@delegate-marketplace`, or `agy plugin uninstall delegate`. Uninstalling never reverts project edits.

## Further documentation & contributing

- **Core docs (L1, in Chinese)**: [PRD](docs/PRD.md) · [Architecture](docs/ARCHITECTURE.md) · [Glossary](docs/GLOSSARY.md) · [Flows & States](docs/FLOWS-AND-STATES.md) · [ADRs](docs/decisions/README.md)
- **Advanced options, troubleshooting, exit codes & auto-takeover recheck**: [User & Troubleshooting Guide (in Chinese)](docs/user-guide.md) · [Plugin reference](plugins/delegate/README.en.md) · [Documentation Index (in Chinese)](docs/README.md)
- **Design & contributing**: [Design (in Chinese)](DESIGN.md) · [Contributing](CONTRIBUTING.en.md) · [Security policy](SECURITY.en.md) · [Changelog](CHANGELOG.md) (offline validation: `PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh`)

> **Reader scope note**: End users only need this page, `docs/user-guide.md` (in Chinese), and `plugins/delegate/README.en.md`; deep L1 docs, ADRs, and `spec/` are maintained in Simplified Chinese for contributors.

## License

Source code and documentation are released under the [MIT License](LICENSE) (`Copyright (c) 2026 haigeerlab`), with an identical [LICENSE](plugins/delegate/LICENSE) bundled inside the plugin directory.
