# delegate User & Troubleshooting Guide

[简体中文](../user-guide.md) | English

This guide holds the detailed reference material moved out of the root [README](../../README.en.md): execution options and process-group cleanup, three-backend native boundaries, automatic takeover re-review protocol, Codex write-trust non-persistence, exit statuses and all 20 troubleshooting entries, local source loading, and the bug report template.

## Advanced options & deadline reclamation

Execution options (`--resumable` through `--rules-file`) for `/delegate:run` apply to both Codex and AGY backends (the Claude Code backend is read-only review only); full details are in the [run reference](../../plugins/delegate/references/run.md) (Chinese).

- When invoking source scripts directly, run from the **target Git project** with the task passed as a single quoted argument:
  ```bash
  bash /path/to/delegate-plugin/plugins/delegate/scripts/codex-exec.sh --write "Apply the agreed fix and test it"
  ```
- **Deadlines & process-group cleanup**: The wrapper defaults to **540 seconds** (Claude Bash tool timeout may be set to `600000` ms). `DELEGATE_TIMEOUT_SECONDS` can only shorten the default (positive integer capped at 540). `--timeout <seconds>` lifts the deadline to 541–7200 seconds, ignores that env var, and **must be invoked in the host's background mode**. Auth probes cap at 5 seconds each. On timeout or TERM/INT/HUP abort, delegate freezes Codex, sends TERM to every descendant process group (waiting up to 2s) before force-killing, and reports any survivors to stderr.

## Three-backend read-only review & auto-takeover recheck

All three backends share one fixed context, snapshot, and result contract using native CLI read-only boundaries:
- **Codex**: `read-only` sandbox with `approval_policy="never"`.
- **Claude Code**: official Claude ≥2.1.295, read-only review only (rejects `--write` / `--effort`; 12 turns default, optional budget) via `--safe-mode`, `--restricted`, tool allowlists / `--disallowedTools`, and bounded process groups.
- **Antigravity (AGY)**: `--mode plan --sandbox --output-format json --json-schema`.

`claude` and `agy` resolve from `PATH` or `DELEGATE_CLAUDE_BIN` / `DELEGATE_AGY_BIN`. The Claude backend reuses existing local auth and rejects custom auth dirs, API/provider env overrides, and managed configs. See [SPEC-claude-review](SPEC-claude-review.md) and [SPEC-agy-backend](SPEC-agy-backend.md).

Direct CLI invocation examples:

```bash
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend claude-code --review-context /path/review.json --model sonnet "Review the specified scope"
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend codex --review-context /path/review.json "Review the same scope"
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend agy --review-context /path/review.json "Review the same scope"
```

### Automatic takeover: triage and re-review (v0.10.0+)

For automated rework loops (see [usage draft](../../spec/usage/auto-takeover-review.md)):
1. **First review & triage**: Run `/delegate:review --backend auto --author-host <author> --base <base> --head <head> "<task & criteria>"` and save `round1.report.json` (callers may add `--summary-only` to keep stdout `<=3 KiB` and read the full file via `report_path` on demand). Proceed only when `execution_status=completed` with a conclusion; findings with `severity: blocking` (or missing/unknown) trigger rework per [SPEC-review-severity](SPEC-review-severity.md).
2. **Re-review after rework**: Keep the same `--base`, pass the new `--head`, and attach `--previous-report round1.report.json`. Previous blocking findings move into `recheck.items` (`resolved` / `unresolved`) while `findings` holds new issues only; always verify `recheck.previous_fingerprint` matches the current `scope.fingerprint` per [SPEC-review-recheck](SPEC-review-recheck.md).

## Write mode without persisting Codex project trust

When Codex enters an untrusted repository under `workspace-write`, it normally appends `[projects."<repo>"] trust_level = "trusted"` to `~/.codex/config.toml` (or `$CODEX_HOME/config.toml`). To avoid that side effect, delegate reads the file read-only before every write run: if no entry exists, it passes `-c projects={"<repo>"={trust_level="trusted"}}` for that run only; existing entries (including `untrusted`) are left untouched; in git worktrees the key is the main repo path. If reading fails or the path has quotes/backslashes, no `-c` flag is added and a warning is printed to stderr. See [SPEC-write-trust](SPEC-write-trust.md).

## Local source loading & development cache notes

- **Local marketplace registration**:
  ```bash
  git clone https://github.com/haigeerlab/delegate-plugin.git
  cd delegate-plugin
  claude plugin marketplace add "$PWD"
  claude plugin install delegate@delegate-marketplace
  ```
  Local installs still copy into the host cache; inspect `installPath` and start a new session or `/reload-plugins` after edits.
- **Explicit source loading**: `claude --plugin-dir /path/to/delegate-plugin/plugins/delegate` (use instead of remote install, not alongside it). Tag `v0.22.2` fixes release source while `main` continues evolving.

## Troubleshooting & exit statuses

### Exit status conventions

- `0`: Completed (`review` exits `0` even when reporting findings; `doctor` always exits `0`—inspect issue counts)
- `1`: Empty answer (other execution failures preserve their non-zero code)
- `64`: Invalid arguments or non-Git working tree (including invalid/cross-vendor model slugs)
- `124`: Execution timeout
- `125`: Execution process could not be fully reaped (survivor PIDs printed to stderr)
- `127`: CLI/Python prerequisite or repository precondition failure
- `129` / `130` / `143`: HUP / INT / TERM interruption

### Symptom table

| Symptom | Check & next step |
|---|---|
| Command not found | Verify loaded plugins, namespace, and install source; open a new session or use `--plugin-dir` |
| Codex missing or version fails | Run `codex --version`; fix install and `PATH` |
| Not signed in / API-key / unknown auth | Run `codex login status`, then `codex login` with ChatGPT |
| No automatic delegation proposal | Expected since v0.5.0: proposals appear only when explicitly requested |
| Not a Git working tree (64) | Enter a Git repo; no non-Git bypass exists |
| Invalid arguments (64) | Check `/delegate:help` or `--help`; pass task as one quoted arg when calling scripts directly |
| Timeout (124) | Inspect log tail and Git status; decide manually whether to retry |
| Failure or empty answer | Inspect errors, log path, and actual diffs; edits are never auto-reverted |
| Stalled waiting for confirmation | Inspect global/project `AGENTS.md` and exempt non-interactive runs from interactive workflow prompts |
| `review` missing scope (64) | Pass one of `--paths`, `--base`, `--changes`, or `--context` (use `--dry-run` to preview) |
| Claude / AGY preconditions fail (127) | Run `/delegate:doctor --backend claude-code\|agy`; check binaries/versions or set `DELEGATE_CLAUDE_BIN` / `DELEGATE_AGY_BIN` |
| `native_authentication_environment_unverified` | Inspect variable names only via `env \| cut -d= -f1 \| grep -E '^(ANTHROPIC_\|CLAUDE_)'`; unset custom auth dirs, keys, or non-official `ANTHROPIC_BASE_URL` (Claude Desktop's official URL is allowed) |
| `codex_inline_input_limit` / `agy_inline_input_limit` | Review input exceeds 1 MiB; split scope with narrower `--paths` or `--exclude` |
| `codex_turn_failed` / `codex_output_schema_rejected` | Upgrade to v0.8.5+, check `codex login status`, quota, and network before retrying |
| `repository_has_no_commits` (127) | Repo has no HEAD commit yet; make an initial `git commit` before `/delegate:review` |
| `fingerprint_inputs_inconsistent` (127) | Verify both commits exist and repo stayed idle during review, then retry |
| `previous_report_*` (127) | Use the raw JSON from the prior `/delegate:review` stdout with matching `--paths`/`--exclude`/baseline flags |
| `decisions_file_*` (127) | Verify regular file (not symlink), ≤ 32 KiB, valid UTF-8, no duplicate keys, `schema_version: 1` (≤ 50 items) |
| `recheck_invalid` | Reviewer failed to return one verdict per prior blocking finding; whole run marked `failed` |
| `git_probe_failed` (127) | Check `--base`/`--head` commits exist and Git repo integrity |
| Report is `failed` / `inconclusive` / partial | Review unreviewed paths and limitations; never treat as passing |

> `doctor` refreshes an 8-hour readiness cache (bound to CLI path, Codex home, plugin root, and version) without touching project files; heuristics inspect select Chinese global rules only and do not verify live network or quota.

## Architecture modules & historical baselines

| Module | Responsibility | Implementation |
|---|---|---|
| `channel` | Invocation, sandbox, process-group deadline/cleanup, answers/logs, Git evidence | `codex-exec.sh` + `run_codex.py` |
| `detection` | Shared readiness checks, identity-bound cache, atomic writes, `doctor` | `backend.py` + `detect.py` + shell entries |
| `routing` | Optional criteria and confirmation rules for explicit delegation | Commands + `references/routing.md` |

- **Historical baselines**: Codex execution keeps v0.4.0 verified baselines (Claude Code 2.1.291, Codex CLI 0.160.0, Python 3.10, Bash 3.2; Windows unverified); Codex 0.162.1 caps migrated skill wrappers + bodies at 4000 UTF-8 bytes. Live evidence logs (Chinese): [delivery status](../verification/2026-10-13-delegate-delivery-status.md), [S7 readback](../verification/2026-10-14-delegate-s7-output-readback-result.md), and [F8 verification](../verification/2026-10-08-f8-applied.md).

## Bug report template

Search existing [GitHub Issues](https://github.com/haigeerlab/delegate-plugin/issues) first (report security issues privately via [SECURITY.en.md](../../SECURITY.en.md)). Strip credentials, personal paths, and proprietary source (never upload `auth.json` or full process logs):

```text
Environment: OS, plugin, Claude Code, Codex CLI, Python, and Bash versions
Installation: remote marketplace / local path / --plugin-dir
Command: specify read-only or --write; remove private task content
Reproduction steps: starting state and actions in order
Expected result: what should happen
Actual result: what happened and whether it happens every time
Exit status and error: retain the relevant original error text
/delegate:doctor: relevant diagnostic excerpts
For writes: Git state, pre-existing edits, and changes remaining after failure
```
