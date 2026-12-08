# Unreleased changes

[简体中文](../../releases/unreleased.md) | English

<!-- Before a release, add after the "recorded in…" paragraph below, in the format of the "Releasing" section of CONTRIBUTING.en.md: the title comment line, this release's change sections, ## Impact and ## Validation and known limitations; scripts/release-prepare.sh generates the release notes from them. -->

Run-timeout progress keeping (interface 1.2) and write mode no longer writing Codex project trust, both after v0.6.0, are recorded in [v0.7.0 release notes](v0.7.0.md); reclaiming commands started by Codex on abort, after v0.7.0, is recorded in [v0.7.1 release notes](v0.7.1.md); interface 1.3 after v0.7.1 (result file, continue, long tasks, check and write authorization, rules section) is recorded in [v0.8.0 release notes](v0.8.0.md); the documentation catch-up after v0.8.0 is recorded in [v0.8.1 release notes](v0.8.1.md); the run command description fixes after v0.8.1 are recorded in [v0.8.2 release notes](v0.8.2.md). The user documentation fixes after v0.8.2 are recorded in [v0.8.3 release notes](v0.8.3.md). The dedicated diagnostic for repositories without commits after v0.8.3 is recorded in [v0.8.4 release notes](v0.8.4.md). The Codex review schema fix and failure-cause diagnostics after v0.8.4 are recorded in [v0.8.5 release notes](v0.8.5.md). The sandbox certificate trust after v0.8.5 is recorded in [v0.8.6 release notes](v0.8.6.md). The review report patch fingerprint (interface 1.4) after v0.8.6 is recorded in [v0.9.0 release notes](v0.9.0.md). Finding severity and re-review against the previous round (interface 1.5) after v0.9.0 are recorded in [v0.10.0 release notes](v0.10.0.md). Rechecking snapshot reviews (interface 1.6) after v0.10.0 is recorded in [v0.11.0 release notes](v0.11.0.md). Technical design review and second reviewer (interface 1.7) after v0.11.0 is recorded in [v0.12.0 release notes](v0.12.0.md). Reference files no longer need a coverage report after v0.12.0 is recorded in [v0.12.1 release notes](v0.12.1.md). Review failure localization diagnostics after v0.12.1 is recorded in [v0.12.2 release notes](v0.12.2.md). Fix Claude Code backend reviews always failing on macOS after v0.12.2 is recorded in [v0.12.3 release notes](v0.12.3.md). doctor subcommand and Claude Code probe deadline raised after v0.12.3 is recorded in [v0.12.4 release notes](v0.12.4.md). Recovery hint when the Claude login token expires after v0.12.4 is recorded in [v0.12.5 release notes](v0.12.5.md). Review command states the report comes from stdout after v0.12.5 is recorded in [v0.12.6 release notes](v0.12.6.md). Per-backend default model (interface 1.8) after v0.12.6 is recorded in [v0.13.0 release notes](v0.13.0.md). Reviews no longer include untracked files ignored globally after v0.13.0 is recorded in [v0.13.1 release notes](v0.13.1.md). Pre-granted write authorization accepts autopilot-hub after v0.13.1 is recorded in [v0.13.2 release notes](v0.13.2.md). First-version Antigravity (AGY) native plugin support after v0.13.2 is recorded in [v0.14.0 release notes](v0.14.0.md). Unreleased changes after v0.14.0 follow. Historical acceptance records retain their original version/status without retroactive approval.

<!-- release-title: Add --backend agy executor and review backend (three-host mutual delegation, interface 1.9) -->

## Add `--backend agy` executor and review backend

- Added `plugins/delegate/scripts/agy_backend.py` and `agy_run.py` to integrate Antigravity CLI (`agy`) as the third backend: `delegate:review --backend agy` (`--mode plan --sandbox --output-format json --json-schema`, reusing scoped snapshot and `review_result` checks) and `delegate:run --backend agy` (read-only, `--write` with `--mode auto --sandbox`, `--resumable`/`--resume`/`--continue`, `--strict`, `--timeout`, `--check`, `--authorized-by`, `--rules-file`, and `.result.json`).
- Extended `delegate_capabilities.py`, `delegate_model.py` (`gemini-*` and `google.` family handling), `delegate_defaults.py` (`defaults.agy` and `low|medium|high|xhigh|max` effort), `reviewer_select.py` (three-vendor `openai` / `anthropic` / `google` cross-vendor selection), `review_doctor.py` (`--backend agy` and 3-vendor `--reviewers`), and `plugins/delegate/interface.json` (additive bump to `1.9`).
- Updated `scripts/release_prepare.py` to also bump `plugins/delegate/.antigravity-plugin/plugin.json` and include AGY update instructions.
- Updated bilingual READMEs, commands, skills, `spec/agy-backend.md`, `docs/en/SPEC-agy-backend.md`, and capability maps to reflect three-host AGY support.

## Impact

- Additive interface bump to `1.9`; existing Claude Code and Codex behavior remains backward-compatible.
- Cross-backend `--resume` / `--continue` between `codex` and `agy` is rejected with `backend mismatch` (exit 64).

## Validation and known limitations

- Verified via offline `scripts/validate.sh` (including new `test-agy-backend.py`), `claude plugin validate --strict`, `agy plugin validate --json`, and live `agy` CLI acceptance (`doctor`, `review`, read-only `run`, `--write run`, and `--resumable` → `--continue`).
- `agy` CLI exposes no model-free auth probe; `doctor --backend agy` checks CLI availability and required non-interactive flags while auth/quota are validated on actual runs.

