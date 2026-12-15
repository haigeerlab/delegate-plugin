# Specification: agy-backend (Antigravity CLI Execution and Review Backend)

[简体中文](../../spec/agy-backend.md) | English

> **Status update (`v0.21.0`, PR `#105`/`#106`)**: `--check` (`run_check` / `BACKENDS['agy']['check']`) and `SessionStart` cold-start probing (`--agy-session-start`) were removed in `v0.21.0`; all three backends (Codex / Claude Code / AGY) now rely on native CLI read-only/workspace-restricted sandbox boundaries. Historical text is preserved below.

## Goal

Integrate the Antigravity CLI (`agy`) as the third explicit executor backend (`--backend agy`) for `delegate`, enabling mutual delegation across Claude Code, Codex, and Antigravity (AGY). Supports `review` (read-only), `run` (general execution with `--write`, resume/continue chains, long tasks, result files, `--check`, `--authorized-by`, `--rules-file`), `doctor --backend agy`, and three-vendor `--backend auto` (`openai` / `anthropic` / `google`). Bumps `interface.json` additively to `1.9`.

## Prerequisites and Environment

- Resolves `agy` from `PATH` by default, or an absolute executable regular file via `DELEGATE_AGY_BIN` (invalid override yields `agy_cli_invalid`, exit 127; missing binary yields `agy_cli_missing`, exit 127).
- Model-free preflight (`agy_backend.check_detailed()`) probes `agy --version` and `agy --help` (5s timeout each) to verify required flags (`--output-format`, `--json-schema`, `--mode`, `--sandbox`, `--conversation`). Because `agy` has no model-free auth probe, credentials and quota are verified only on real invocations.

## Models, Reasoning Effort, and Defaults

- `delegate_capabilities.BACKENDS['agy']` enables `review`, `run`, `write`, `resume`, `result`, `continue`, `longRun`, `check`, `writeAuthorization`, and `rules`, with options `('--model', '--effort')`.
- `delegate_model.py` recognizes `gemini` / `gemini-*` (and `google.` namespace); `codex` rejects `claude` and `gemini`; `claude-code` rejects `codex` and `gemini`; `agy` rejects `codex` models and `opusplan`, while allowing `gemini-*`, `claude-*`, and custom slugs.
- `delegate_defaults.py`: `FIELDS['agy'] = ('model', 'effort')`; `agy` allows effort values `('low', 'medium', 'high', 'xhigh', 'max')` (`codex` retains its existing `EFFORTS`).

## Scoped Read-Only Review (`delegate:review --backend agy`)

- Reuses `inline_prompt` (1-based numbered content, 1 MiB cap reporting `agy_inline_input_limit`), `schema_for_context(context)`, and `review_result` validation (including `--profile design` and `--previous-report`).
- Runs `agy --mode plan --sandbox --output-format json --json-schema <schema.json>` passing the prompt on stdin (without `--disable-slash-commands`, which disables `--mode plan`).
- Reads `structured_output` or parses `response` JSON; errors emit fixed diagnostic codes (`agy_turn_failed`, `agy_result_invalid`, `output_limit`, `agy_execution_failed`).

## General Execution (`delegate:run --backend agy`)

- Requires a Git working tree; defaults to `--mode plan --sandbox` (read-only), and uses `--mode auto --sandbox` under explicit `--write` (or `--authorized-by`), emitting the Git acceptance summary (no automatic rollback on failure).
- Supports `--resumable`, `--resume`, `--continue` (via `-r <conversation_id>`), `--strict`, `--timeout` (541–7200s), `--check`, `--authorized-by`, and `--rules-file`.
- Cross-backend `--resume`/`--continue` is rejected with `backend mismatch` (exit 64).
- Usage accounting: `agy --output-format json` reports per-invocation token usage (`input_tokens`, `output_tokens`, `cache_read_tokens`, `thinking_tokens`); `run_state` records per-run usage in `usage.run` and accumulates across the chain for `usage.session`.

## Second-Reviewer Selection (`--backend auto`)

- `reviewer_select.VENDORS = {'codex': 'openai', 'claude-code': 'anthropic', 'agy': 'google'}`.
- Candidate order checks cross-vendor backends first (`cross_vendor` if vendor differs from author), falling back to a fresh same-vendor session (`same_vendor_fallback`) only if all cross-vendor candidates fail preflight.
- `review_doctor.py --reviewers [--json]` reports all three backends and hints `add_second_vendor` when only one vendor is usable.
