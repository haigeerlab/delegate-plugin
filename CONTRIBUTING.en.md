# Contributing

[简体中文](CONTRIBUTING.md) | English

Thank you for helping improve delegate. Start with the [README](README.en.md), [Design and boundaries (in Chinese)](DESIGN.md), and the [documentation index (in Chinese)](docs/README.md). Historical task records are preserved in Git history and do not override current contracts.

## Reporting issues and suggesting changes

Search existing [GitHub Issues](https://github.com/haigeerlab/delegate-plugin/issues) first. A new report should include:

- Claude Code, Codex CLI, Python, Bash, operating-system, and plugin versions;
- Installation method: remote marketplace, local path, or `--plugin-dir`;
- Minimal reproduction steps, expected and actual behavior, and exit status;
- Relevant `/delegate:doctor` diagnostics and necessary log excerpts;
- Git state for write-mode issues, including whether uncommitted changes existed beforehand.

Share only what is needed to reproduce the issue. Remove credentials, personal paths, proprietary source, and unrelated private material before submitting. Do not upload `auth.json`, API keys, full process logs, or machine identity paths from the cache.

## Development setup

See the [README prerequisites](README.en.md#prerequisites). Validate manifests from this repository's root:

```bash
claude plugin validate .
claude plugin validate ./plugins/delegate
```

Explicitly load the source plugin directory from a target Git project when developing:

```bash
claude --plugin-dir /path/to/delegate-plugin/plugins/delegate
```

An installed version number matching the source version does not prove that source content was loaded. See [Updates and uninstalling](README.en.md#updates-and-uninstalling) for remote caches, local paths, and reloading.

## Project AI and workflow conventions

Read [Development workflow and AI instructions (in Chinese)](docs/development-workflow.md) before development. Codex uses project `AGENTS.md`; Claude Code uses project `CLAUDE.md`. Deep L1 docs, ADRs, and active `spec/<id>.md` files are maintained in Simplified Chinese; historical `tasks/` and archives were removed and remain in Git history.

## Changes and validation

Keep changes focused. For behavior changes, add a regression that reproduces the failure before fixing the implementation; do not weaken assertions to make tests pass. Update affected specifications and help text so documentation remains consistent with behavior.

Run the free offline validation from the **repository root**:

```bash
/bin/bash scripts/validate.sh
```

The entry point checks JSON/Python/Bash syntax, executable permissions, manifest required fields, skill frontmatter, Bash 3.2 compatibility, evaluator self-tests, 3 registered shell product suites, 28 loop-registered Python regression suites, and repository script/manifest regressions. v0.21.0 passed the full offline `scripts/validate.sh` validation (historical baselines: v0.15.0 passed 608 Python, 53 shell and 19 eval cases; v0.14.0: 595 Python … v0.5.0: 157 Python). Actual OS/host/live evidence is separate. The 52 product assertions and 17 Python regressions of v0.4.0 are a historical baseline only. The free aggregate entry point makes no model calls. The four doctor rule checks use run_doctor with this suite's controlled CLI, synthetic login state, and temporary log, rather than inheriting outer installation/authentication state (historical F8 verification logs remain in Git history).

When changing source commands, the free suite also checks Codex 0.162.1's automatic migration size constraint: the generated skill's UTF-8 body and wrapper must total at most 4000 bytes. Oversized commands are skipped without failing installation. Keep entry points concise and detailed development records in documentation. This offline check does not replace actual installation or host usability acceptance.

Syntax discovery excludes only the root `.git` and ignored local `.agent/acceptance` artifacts, so private 0600 installation backups are not treated as executable source. Other `.agent` files, similar directory names, and product source remain checked. Private evidence is verified per batch; all product suites remain enabled. Run `python3 -B scripts/tests/test-validation-discovery.py` for isolated discovery regressions without model calls.

To isolate a failure, run individual suites:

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

Free stubs verify deterministic invocation and process contracts; they do not prove real CLI sandbox or model behavior. The following commands **call models and consume quota**, are excluded from the aggregate validation, and should be run deliberately for a defined verification purpose:

```bash
/bin/bash plugins/delegate/tests/test-channel.sh --live
/bin/bash evals/propose-not-auto.sh
/bin/bash evals/routing-fitness.sh
```

Evaluations explicitly load source with `--plugin-dir`. Exit statuses are 0=PASS, 1=FAIL, and 2=NORUN. routing-fitness accepts only the complete first nonempty line `判断：委托` or `判断：自己做` (delegate or do it in the main session). A single `claude -p` turn cannot establish that interactive sessions always propose delegation when appropriate; global rules may also affect results. See the [routing specification (in Chinese)](spec/routing.md).

Keep Bash 3.2 compatibility: use `${VAR}`, guard empty arrays with `${ARR[@]+"${ARR[@]}"}`, and avoid `cmd | grep -q`. Run shell tests with `/bin/bash` to avoid zsh redirection differences.

## Documentation language boundary

- Public-facing entry docs stay bilingual: `README.md` / `README.en.md`, `CONTRIBUTING.md` / `CONTRIBUTING.en.md`, and `SECURITY.md` / `SECURITY.en.md`.
- Deep internal documentation (`docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/GLOSSARY.md`, `docs/FLOWS-AND-STATES.md`, `docs/decisions/`, `docs/user-guide.md`, `docs/development-workflow.md`, and active `spec/`) is maintained in **Simplified Chinese only**; duplicate English spec mirrors have been retired.
- Options, defaults, exit codes, permissions, failure semantics, and diagnostics must match the source code and `plugins/delegate/interface.json`.
- After editing documentation, check file links, heading anchors, and code fences, and run `git diff --check`. See the [documentation index (in Chinese)](docs/README.md).

## Releasing

> **Current release flow (since v0.21.0)**: Plugin releases go through `autopilot solo-release` (orchestrated by `autopilot-hub` for version bumping, annotated tags, GitHub Releases, and three-host install verification). The legacy `scripts/release-prepare.sh` flow has been retired (preserved in Git history).

1. Update `docs/releases/unreleased.md` with upcoming changes (`CHANGELOG.md` is append-only).
2. Preview via `plugins/autopilot/scripts/cli.py solo-release --repo . --version <X.Y.Z> --json`, then execute with `--execute` and `--confirm-file`.
3. Ensure `docs/releases/v<version>.md` is present (required by CI `release-tag.yml`).

## Submitting a pull request

Use a separate branch and submit a focused PR. Describe the concrete problem, resulting behavior or reading flow, validation performed, and its limitations. Behavior changes, documentation synchronization, and necessary tests can be reviewed together; avoid unrelated refactoring.

Check manifests and relevant validation before submission, and inspect the actual diff. A write-mode delegation can leave changes after either success or failure; the model's own account is not sufficient to verify correctness.

This project uses the [MIT License](LICENSE). Ensure contributions are compatible with it and retain required copyright and license notices for third-party material.
