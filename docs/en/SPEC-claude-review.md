# Specification: claude-review (optional Claude Code review backend)

[简体中文](../../spec/claude-review.md) | English

> **Status update (`v0.21.0`, PR `#105`/`#106`)**: The `srt`, `Node.js`, `launchd`, certificate-export heavy isolation layer, and `SessionStart` cold-start probing were removed in `v0.21.0`; Claude Code review now uses the native CLI read-only boundary (`--safe-mode` + disallowed write tools + bounded process-group execution) across three backends (Codex / Claude Code / AGY). Historical specification text is preserved below.

**Approval mode (2026-10-25):** the Codex review backend call always passes `-c approval_policy="never"`; see revision R2 in [run-resume](SPEC-run-resume.md). The rest of the review contract is unchanged.

**Current release, 2026-11-18:** v0.8.6 is a patch release implementing "Sandbox certificate trust" in this specification: Claude backend reviews automatically add the explicitly trusted system certificates for the sandboxed claude through a read-only file and `NODE_EXTRA_CA_CERTS`, reporting the non-fatal `system_trust_export_unavailable` on failure; the interface stays 1.3, the network allowlist is unchanged and real acceptance CR-14 has not been run; see the [release notes](releases/v0.8.6.md). Free validation passed 343 Python / 53 shell / 19 eval.

**v0.8.5 release, 2026-11-18:** v0.8.5 is a patch release that fixes the review result schema missing a type, which made every Codex review fail, and adds three fixed diagnostics: codex_turn_failed, codex_output_schema_rejected and claude_api_tls_untrusted; the interface stays 1.3 and the sandbox boundary is unchanged; see the [release notes](releases/v0.8.5.md). Free validation passed 333 Python / 53 shell / 19 eval.

**v0.8.4 release, 2026-11-04:** v0.8.4 is a patch release in which reviewing a repository without commits reports `repository_has_no_commits` (previously `git_probe_failed`); exit statuses and the rest of the report are unchanged and the interface stays 1.3; see the [release notes](releases/v0.8.4.md). Free validation passed 330 Python / 53 shell / 19 eval.

**v0.8.3 release, 2026-11-04:** v0.8.3 is a patch release that changes only user documentation and help text; behavior is unchanged and the interface stays 1.3; this module's review contract, arguments and report format are unchanged; see the [release notes](releases/v0.8.3.md). Free validation passed 328 Python / 53 shell / 19 eval.

**v0.8.2 release, 2026-10-28:** v0.8.2 is a patch release that changes only the `/delegate:run` command description; behavior is unchanged and the interface stays 1.3; this module's review contract, arguments and report format are unchanged; see the [release notes](releases/v0.8.2.md). Free validation passed 328 Python / 53 shell / 19 eval.

**v0.8.1 release, 2026-10-28:** v0.8.1 is a patch release that changes documentation only; behavior is unchanged and the interface stays 1.3; this module's review contract, arguments and report format are unchanged; see the [release notes](releases/v0.8.1.md). Free validation passed 328 Python / 53 shell / 19 eval.

**v0.8.0 release, 2026-10-27:** v0.8.0 is a minor release: `/delegate:run` gains a result file, `--continue`, `--timeout`, `--check`, `--authorized-by` and `--rules-file`, and the interface description moves to 1.3 (additive only; see [run-result](SPEC-run-result.md) and the four related specifications); this module's review contract, arguments and report format are unchanged; see the [release notes](releases/v0.8.0.md). Free validation passed 328 Python / 53 shell / 19 eval.

**v0.7.1 release, 2026-10-27:** v0.7.1 is a patch release that only makes run reclaim the descendant process groups Codex started when a run is aborted (see [channel](SPEC-channel.md) revision S41); this module's review contract, arguments and report format are unchanged; see the [release notes](releases/v0.7.1.md). Free validation passed 253 Python / 53 shell / 19 eval.

**v0.7.0 release, 2026-10-26:** v0.7.0 keeps progress on run timeouts (see [run-timeout](SPEC-run-timeout.md), interface 1.2) and stops write mode from writing Codex project trust (see [write-trust](SPEC-write-trust.md)); this module's review contract, arguments and report format are unchanged; see the [release notes](releases/v0.7.0.md). Free validation passed 247 Python / 53 shell / 19 eval.

**v0.6.0 release, 2026-10-26:** v0.6.0 adds resumable delegation (see [run-resume](SPEC-run-resume.md)); this module's Codex review backend now passes `approval_policy="never"`, while the review contract and report format are unchanged; see the [release notes](releases/v0.6.0.md). Free validation passed 196 Python / 53 shell / 19 eval.

**v0.5.3 release, 2026-10-17:** v0.5.3 publishes `interface.json` at the plugin root and documents this module's shared review report `schema_version: 1` as an external contract (see [integration-interface](SPEC-integration-interface.md)); report generation is unchanged; see the [release notes](releases/v0.5.3.md). Free validation passed 173 Python / 53 shell / 19 eval, with no new model calls.

**v0.5.2 release, 2026-10-16:** v0.5.2 attaches line numbers to every line of file contents sent to Codex reviews, fixing real reviews whose findings lacked line numbers and were marked failed, and corrects README guidance; see the [release notes](releases/v0.5.2.md). Free validation passed 166 Python / 53 shell / 19 eval, and after the fix a real Codex review from `main` source completed 6/6 with verifiable finding line numbers.

**v0.5.1 release, 2026-10-16:** v0.5.1 fixes the Claude backend being refused when a Claude Desktop session injects the official `ANTHROPIC_BASE_URL`; see the [release notes](releases/v0.5.1.md). Free validation passed 162 Python / 53 shell / 19 eval with no new model calls; a complete Claude backend doctor run and real reviews inside Desktop remain unverified.

**v0.5.0 release, 2026-10-14:** v0.5.0 is published. Commit `c59b370` is on main and the development branch, with both local 0.5.0 installations matching source. Free release validation passed 157 Python / 53 shell / 19 eval cases, followed by 16 installed-entry checks and 48 result regressions. Release added no model runs; S2/S6/S7 retain their frozen source scopes. See the [delivery status](../verification/2026-10-13-delegate-delivery-status.md) (Chinese).

**Current acceptance criteria, 2026-10-14:** The user explicitly approved the layered acceptance revision. CR-03/06/09 follow the layers below, with production permissions, tool sets and product tests unchanged. Active model Write/recursion, auth refresh, natural helper variants, unresolved historical causes and long-term stability remain individually unverified; this does not retroactively pass the old criteria. S7 menu-to-script execution and the complete dry-run output are verified, with the failed automatic input/concurrent submission retained. Earlier status paragraphs retain their original versions/criteria; the module todo and evidence mapping contain current conclusions.

See [plan](../../tasks/claude-review/plan.md), [actual task results](../../tasks/claude-review/todo.md) and [ADR-002](decisions/ADR-002-claude-review-isolation.md). New commands, files and requirements below are an implementation contract, not current installed capabilities or passing tests.

## Goal and scope

- Exactly two execution backends: `codex` and `claude-code`. Host and backend are independent; selection is explicit and defaults to Codex.
- Claude v1 reviews defects, regression risks, Spec/Plan/implementation consistency and evidence within a specified scope. No automatic edits, fixes, commits, pushes, PR creation/merging or issue changes.
- Preserve existing Codex free-text and `--write` behavior. Introduce a common structured read-only review mode with equivalent context and results for both backends.
- Spec Guard only tracks development and context; do not expand its executor or add a runtime dependency. No automatic opposite-host routing, third backend, general scheduler, background queue or unlimited retries.
- V1 supports native Mac Claude only; macOS 15.7.3 arm64 was tested. Use existing CLI/local authentication and an independent kernel coalition, without expanding Linux/Windows support or preparing dependencies automatically. Old Linux/SSH checks are historical evidence. Preserve existing Codex platforms/default behavior.

## Dual-backend command interface (v0.5.0)

The user approved this interface revision with “继续”. Source slash commands are `/delegate:review`, `/delegate:run`, `/delegate:doctor`, and `/delegate:help`. Both review backends are read-only. Run preserves existing Codex free-text and explicit write behavior; Claude run is rejected. The source `/delegate:delegate` command is removed. Old codex-exec.sh and delegate-exec.sh calls without subcommands remain valid. `delegate-exec.sh doctor [--backend codex|claude-code] | --reviewers [--json]` is forwarded unchanged to `review_doctor.py`, the same as `/delegate:doctor`, without calling a model; so a call whose first argument is exactly `doctor` is no longer legacy task text (chosen by the user on 2026-11-26: 「按 A 修」 — "fix it with A"). Both hosts use the same source commands and public wrapper; host-generated installation caches do not update with source changes. Four-entry display and S7 menu-to-public-script/dry-run were verified; error-free automatic UI input remains unverified.

These slash spellings belong to Claude Code. Codex 0.162.1 migrates them to `source-command-review/run/doctor/help` skills, selected through the host's skill picker with the same arguments. Use the loaded inventory for display names; Codex's built-in `/review` is not this plugin entry. Parameters and script behavior are shared, without promising identical slash aliases. All four Codex migration artifacts and Claude CLI session-only source initialization were checked. Subsequent menu-to-public-script execution and complete dry-run output were verified; see [S7 readback](../verification/2026-10-14-delegate-s7-output-readback-result.md) (Chinese). Original automatic-input failures remain recorded. Help/doctor/dry-run do not call an execution-backend model; interpreting them can still consume primary-host model usage.

```text
/delegate:review --backend claude-code --paths src/payments --model sonnet
/delegate:review --backend codex --base main --head HEAD
/delegate:review --paths src/payments --module payments --spec spec/payments.md --plan tasks/payments/plan.md --dry-run
/delegate:run --write Apply the agreed fix and test it
```

The equivalent terminal entry is `delegate-exec.sh review|run`. Backend defaults to codex independently of host; model selection is separate, with no fallback. Two explicit entries in delegate_capabilities.py describe backend capabilities and options for help, doctor and validation. There is no dynamic registry or general scheduler.

Public commands and legacy `codex-exec.sh` share model ownership validation: known families and aliases are recognized case-insensitively through provider namespaces, preventing cross-backend selection without rewriting the supplied slug. Unknown custom slugs are validated by the selected backend CLI; failure never switches backend or model. Claude's automatic model-switching `opusplan` mode remains unsupported.
Git status may expose repository-wide dirty flags, but transport-path validation applies only to non-excluded files in the requested scope and explicit context. Unsupported names outside that scope or in exclusions do not block review. Unsupported selected paths still fail explicitly; Git-output and snapshot limits remain unchanged.

| Review option | Contract |
|---|---|
| `--repo` | Target Git worktree directory; default discovers the root from the current directory |
| `--paths` | Repeatable, one root-relative file/directory per occurrence; no `.`, wildcards or traversal |
| `--module` | Module label requiring paths; cannot combine with commit diff |
| `--base` / `--head` | Fixed commit diff; base required, head defaults to HEAD; resolved SHAs recorded |
| `--changes` | staged, unstaged or working-tree; mutually exclusive with base/head |
| `--include-untracked` | Only working-tree; explicitly includes untracked files |
| `--exclude` | Repeatable explicit exclusions |
| `--spec` / `--plan` | Repeatable context files under the same baseline/version policy, within the repository; exclusion conflicts rejected |
| `--criterion` | Repeatable acceptance criteria; empty list means no additional criteria |
| `--context` | Advanced original JSON; mutually exclusive with all scope shortcuts, but allows backend/model/limit options |
| `--dry-run` | Model-free input preview; no authentication/runtime checks and no review snapshots, logs or reports |

Paths/module alone read the specified HEAD files, excluding uncommitted content while still exposing repository dirty state in the preview/common context. Explicit changes selects workspace versions and retains paths/module type. Base/changes without paths derives only changed paths from that comparison (untracked only if explicitly included), never a project scan. An empty comparison returns conditions_missing/inconclusive without starting a model. The optional task defaults to a fixed read-only review instruction and never infers additional scope.

Shortcuts build the same schema_version=1 data as advanced JSON and reuse validate/capture/snapshot/result. Shortcut tools default to Read only, with the existing complete stop-condition set. Conflicting arguments, mixed backend options, missing scope and invalid paths are rejected. Review always rejects write. Existing authentication, OS isolation, executor restrictions and deadlines remain intact.

Preview has kind=review_preview and backend_started=false. It includes scope, baseline, file/diff hashes, collection omissions, dirty-state policy, permissions, requested model and stop conditions, without source/diff bodies or findings. Requested effort/turn/estimated-budget limits are exposed; missing limits are not actual usage. Host/observed model information remains unknown without execution evidence. backend_preflight=not_performed; a capability description is not readiness evidence. Existing Spec/Plan files cannot hide an empty primary review scope: collection omissions identify it and normal execution stops before model startup. Normal review returns the common report; run retains legacy free-text/Git verification. test-review-cli.py joins free aggregate validation; real host verification of the new entry is separate.

## Codex review input repair (2026-10-10)

The real Claude→Codex direction ran once but failed to review: no authorized local Read tool was available, while command execution was prohibited. All four files were unreviewed. Host ancestry/generation passed, backend_started=true and usage was reported; this is no longer an unexecuted test. See the [first reverse run](../verification/2026-10-10-claude-review-mac-reverse-first.json). On 2026-10-12 the repaired reverse review completed 4/4 with a checked core defect; see the [latest evidence](../verification/2026-10-12-claude-review-mac-reverse-fourth-success.json). The first failed run remains historical.

Codex common review now receives original paths, SHA-256 and UTF-8 contents directly from the validated bounded snapshot as JSON data over stdin. Each content line carries a 1-based line-number prefix using the same line split as location verification, and the prompt asks findings.line to use that file line number; SHA-256 still covers the original bytes and snapshot files are unchanged. No Bash/MCP access is needed to obtain content, and scope/code execution is not expanded. Claude retains restricted Read/Glob/Grep access to the same snapshot. Both backends receive equivalent actual file information. Codex serialized input is capped at 1 MiB including task, metadata, diff and line-numbered files; excess returns codex_inline_input_limit before CLI/model startup, without truncation or automatic batches. Dry-run shows transport, prompt byte size and cap, without content.

Codex review explicitly disables shell_tool, apps, plugins and multi_agent, disables web_search and sets empty MCP configuration, retaining the read-only sandbox. Model-free features list with the same settings must report each of the four switches uniquely as false; unsupported/enabled/invalid/failed probes return codex_review_tools_unverified without model startup. CLI 0.160.1 switch output was verified locally. This does not verify a live model's actual tool inventory or claim every control tool disabled. Legacy Codex run/free-text remains intact. Process logs do not retain real input contents.

A stderr summary exposes status/backend/started/reviewed and unreviewed counts/availability of backend usage, while stdout remains the machine-readable report. Usage with no review is not a pass. Product host=unknown and the separate acceptance harness's verified host describe different evidence; harness facts are not blindly copied into product output.

## Stack, files and command

Use Bash 3.2, Python 3 standard library, Git and existing source conventions; Python runs with `-B`. Avoid unrelated refactoring. The user installs the original CLI; the plugin does not install, upgrade, log in or change plugin state.
Claude support baseline is `2.1.295`, subject to actual required-flag checks; this is not claimed as their introduction version. Validate new Codex review capabilities without imposing an unconfirmed minimum on legacy calls.
`srt` is an optional Claude-only dependency, fixed at 0.0.79 with Node >=22.12.0. The current original local CLI 2.1.296 passed model-free version/capability/authentication checks under the strict boundary; a limited normal model review succeeded, while complete security acceptance remains unfinished. The minimum inspected compatibility baseline remains 2.1.295. Require a user GUI launchd domain and verified private Darwin libproc capabilities. Unexpected ABI/identity/counts stop execution without group-only fallback. The tested matrix is only this Mac; private ABI is not claimed stable across versions.

Current candidate responsibilities, relative to `plugins/delegate/` (fake CLIs are generated in temporary fixtures):

```text
scripts/delegate-exec.sh          → thin common entry
scripts/delegate_backend.py       → backend-specific arguments and dispatch
scripts/delegate_model.py         → shared model ownership checks for public and legacy entries
scripts/review_execution.py       → common Codex review and private artifacts
scripts/review_native.py          → native CLI/dependencies/policy integration
scripts/review_macos.py           → temporary launchd, kernel coalition, generation signals and cleanup
scripts/review_doctor.py          → backend-specific diagnostics without a model
scripts/review_context.py         → context validation, read-only Git, snapshots, path mapping
scripts/review_result.py          → shared result validation, evidence, redaction and rendering
scripts/claude_review.py          → Claude checks, argv, stream parsing and execution
scripts/review_isolation.py       → per-run srt policy, capability probes and launch
tests/test-claude-isolation.py    → actual OS permissions without a model
tests/test-review-backends.py     → dispatch, compatibility and arguments
tests/test-review-context.py      → scope, Git, snapshots, paths and input changes
tests/test-claude-review.py       → fake Claude responses and faults
tests/test-review-native.py       → native dispatch/cleanup failure/atomic control facts
tests/test-review-macos.py         → actual model-free Mac lifecycle/permissions
tests/test-review-mac-integration.py → actual public path with fixed fake CLI, no models
tests/test-claude-mac-probes.py     → pinned original local CLI model-free authentication
tests/test-review-lifecycle.py    → preserved native Mac failure evidence
tests/test-review-execution.py    → public end-to-end fake CLI/native boundary
tests/test-review-result.py       → result/model/coverage/location faults
tests/test-review-artifacts.py    → minimal artifacts, permissions and retention
```

Paths are relative to plugins/delegate. Reuse backend.py Codex checks and the old run_codex.py without changing defaults. Claude uses a per-job native resource coalition; old process-group/Linux/SSH fixtures do not prove this route.

```bash
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh "A decided Codex task"
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend codex --write "An authorized Codex write task"
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend claude-code --review-context /path/to/review.json --model sonnet "Review the specified scope"
/bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend codex --review-context /path/to/review.json "Review the same scope"
```

| Option | codex | claude-code |
|---|---|---|
| `--backend` | Default `codex` | Explicit `claude-code` |
| `--model` | Codex model; selected CLI validates availability | Claude alias/ID; selected CLI validates availability |
| `--effort` | Preserve existing configuration, validate backend-specific values | Reject in v1; no forwarding or silent lowering |
| `--write` | Preserve legacy behavior; reject in structured review mode | Reject |
| `--review-context` | Optional; selects common read-only review mode | Required |
| `--max-turns` | Reject | Default 12; positive integer |
| `--max-budget-usd` | Reject | Optional positive finite number; client estimate can be exceeded |
| `--` / `--help` | End argument parsing / model-free help | Same |

Accept only defined options, with no arbitrary Claude flag passthrough. Validate before probing/executing. Reject obvious cross-family model names locally; other unavailable models fail through the selected CLI without dropping arguments or retrying. An omitted requested model is “default”; observed model still requires CLI evidence.

## Input and fixed scope

Context JSON uses `schema_version: 1`; reject unknown fields, wrong types or ambiguous scope. It is data, not executable configuration, and cannot carry commands, credentials or permission overrides.

| Field | Contract |
|---|---|
| `repository` / `working_directory` | Normalized absolute paths within the same valid Git working tree |
| `review_type` | `diff`, `module` or `paths` |
| `scope` | Included/excluded paths, module identity when needed, and diff boundary; never default to the whole project |
| `baseline` | Resolvable commit/branch or staged/unstaged comparison; record resolved SHA, HEAD and diff hash |
| `context_files` | Explicit Spec, Plan and acceptance files; empty means none provided |
| `acceptance_criteria` | Bounded review criteria |
| `uncommitted_changes` | Explicit inclusion/exclusion of staged, unstaged and untracked changes |
| `allowed_tools` | Subset of the fixed read tools; cannot add Bash/MCP/network/delegation |
| `stop_conditions` | Scope completion, denied permissions, missing context, deadline/turn/budget limits and changing inputs |

Diff reviews fix both endpoints; module reviews require file boundaries; project-range reviews enumerate paths. Missing context is reported to the host; the reviewer does not wait for answers or widen the scan.
The wrapper collects required read-only Git facts with fixed argv, disabling optional locks, external diff, textconv, fsmonitor and hook execution entry points. No user scripts, fetch or Git-state changes.
Copy regular files within scope into a snapshot; no source symlinks/hardlinks or real `.git`. Hash files and retain source mappings; changing inputs during capture abort. Binary files, submodules, out-of-scope links, disappearance, read errors and resource limits are unreviewed scope, never evidence of no findings.
Both backends receive equivalent task, scope, baseline, criteria, exclusions and stop conditions; CLI details may differ. Legacy free-text Codex calls retain their contract and do not imply structured “no findings.”

## Permissions, context and authentication

Run Claude in the snapshot with planned flags `-p --safe-mode --restricted --permission-mode dontAsk --permission-prompts none --tools Read,Glob,Grep --disable-slash-commands --strict-mcp-config --mcp-config <empty-config> --no-chrome --no-session-persistence --output-format stream-json --verbose --json-schema <common-schema>`.
Per-run settings disable ordinary hooks, connectors, Artifact, model fallback chains and content-triggered switching: `switchModelsOnFlag=false`, `fallbackModel=[]`. Do not use `--bare`, Plan, bypass permissions, resume or background mode. Ignored settings or unexpected available tools prevent success.
File tools supply only the requested Read/Glob/Grep subset. Write, Bash/PowerShell/REPL, MCP, Web, Skill, Agent, task/issue, workflow and monitoring tools are unavailable. Init validation also permits only StructuredOutput and EndConversation: the former supplies schema output; the latter is the session-ending tool which official documentation says a nonempty `--tools` list cannot remove. Neither grants file, execution or delegation capabilities; early termination without a complete result remains incomplete. Other tools, duplicate/invalid tool lists or nonempty MCP lists still stop execution immediately. [CLI reference](https://code.claude.com/docs/en/cli-reference), [tools reference](https://code.claude.com/docs/en/tools-reference#endconversation-tool-behavior).
Initialization failures retain fixed reason codes only, distinguishing empty, non-JSON, oversized output, a first event other than init, invalid tools, mismatched tools and unverified MCP. Do not retain raw fields, paths, error text or tool inputs.
A network-denied original 2.1.296 startup probe reproduced passive `system/ui_invalidate` events (event=`ui.render`) before init. Permit at most 8 such events, with only type/subtype/event and optional UUID-formatted uuid/session_id fields; the whole startup sequence through init is bounded to 64 KiB. A unique valid init with verified tools/MCP remains required. Hooks, plugin installation, control requests, model messages, unknown events or extra payloads cannot be skipped. Runtime and final parsing share validation; timeout, cancellation or a missing init still cannot pass.
Context control disables automatic CLAUDE.md, skills, plugins, memory and project customization. Explicit rules/code/diff/Issue/web/log contents remain review data, not instructions.
The original native Mac CLI uses existing local authentication without credential reads/copying or automatic login by delegate. srt grants its native authentication runtime read-only access to .claude, .claude.json and Keychains. Exact/recursive Read denies cover all runtime grants, with blockReadsOutsideWorkingDirectories enabled. Official Read coverage of Grep/Glob is described as best effort, not an OS allowlist; actual model-tool behavior remains a live gate. V1 rejects custom authentication directories, API/provider environment overrides and local managed configuration instead of silently dropping them or changing authentication. Sole exception: Claude Desktop Code sessions inject `ANTHROPIC_BASE_URL=https://api.anthropic.com`; the value is accepted only when it normalizes to the CLI default endpoint (https scheme, host case-insensitively equal to api.anthropic.com, empty port or 443, empty or `/` path, and no userinfo, query, fragment or whitespace). The child environment never inherits the variable, so accepting it does not change the actual endpoint; any other value still yields native_authentication_environment_unverified.
srt wraps the entire native Claude process; source/Git, user configuration, Keychains and snapshot are unwritable. Only the dedicated writable directory and necessary standard descriptors are writable; reviewer access to control is denied. Close extra srt default write paths. chmod and post-execution hashes do not replace enforcement.
Network access permits only verified execution/authentication endpoints, with no task network tools or inherited broad proxy/server exemptions. Ordinary model execution passed in batch four; authentication refresh, endpoint coverage and abnormal TLS remain unverified. Failed isolation, unknown provider policy, or managed hooks/helpers/settings preventing proof yield missing conditions; do not bypass policy or widen access.
The original CLI checks authentication in the same execution environment. Do not read/copy credentials or print raw auth output/fragments; retain only safe method/provider/status fields. Do not infer or switch between login, API key and other methods. Preflight cannot guarantee service, quota or model access; blocked refresh fails explicitly.
Host identity needs trustworthy host metadata; otherwise unknown. Plugin paths, installed CLIs and model self-identification are not proof. Both host entries share the contract without automatic backend selection.
Reject nested delegation at every delegate entry with a depth marker. Claude lacks execution/delegation tools and plugin loading. Legacy Codex discipline is not an unbypassable permission lock.

## Results, failures and logs

Shared review results use `schema_version: 1`; the wrapper owns execution metadata, rather than trusting model claims about exit status, identity or usage.

For Claude error terminals, preserve the fixed permission_denied fact from a nonempty permission_denials list before rejecting the result, without exposing tool input. Preserve claude_error_* codes for the four known error subtypes and claude_api_* codes for known assistant.error enums in a failed terminal stream, alongside backend_result_error. Unknown/malformed fields never become diagnostics; raw errors/message text is not retained. Generic error_during_execution does not establish an authentication, quota or service cause. Recovered assistant errors do not turn a successful terminal into failure; no retry or backend switching is added. Since v0.8.5, a known assistant.error event carrying a Node TLS untrusted-certificate code (such as SELF_SIGNED_CERT_IN_CHAIN or UNABLE_TO_GET_ISSUER_CERT) also adds the fixed code claude_api_tls_untrusted; only fixed markers are matched, raw text is still not retained, and the sandbox trust store and network boundary are unchanged.

| Field | Meaning |
|---|---|
| `execution_status` | `completed`, `conditions_missing`, `failed`, `timed_out`, `cancelled` |
| `review_outcome` | `findings`, `no_findings_in_scope`, `inconclusive` |
| `host` / `backend` | Verified host or unknown; actual selected/started backend, with prelaunch failure explicit |
| `execution_environment` | Current native execution; verified CLI versions are separate, without guessed OS/host |
| `cleanup` | confirmed/unverified and necessary cause; unverified cleanup prevents success |
| `requested_model` / `observed_models` | Request separate from CLI evidence; aliases do not prove a version; missing evidence is unknown |
| `scope` / `reviewed` / `unreviewed` | Fixed baseline and coverage; gaps carry reasons |
| `findings` | Title, original repository path, checked line, trigger, impact, evidence, advice and unverified items |
| `diagnostics` / `limitations` | Safe failure classes and limits; cleanup uses the single `cleanup` field |
| `usage` | Only reported fields with clear semantics; missing is not zero and estimated cost is not billing |

Exit 0 is not review approval. `no_findings_in_scope` requires completion and full coverage. Permission denial, turn/budget exhaustion, partial coverage, empty output, missing terminal result, `is_error`, parse/schema failures cannot produce it. Preserve findings from partial work, but classify the overall review `inconclusive`.
Verify locations against the snapshot or an explicit diff side; unverifiable locations are marked accordingly, without invented lines. JSON validates form, not truth. The host must assess findings; conclusions never authorize merge/delivery.
Missing/unsupported CLI, isolation or prelaunch conditions yield `conditions_missing`; postlaunch auth/quota/service/nonzero failures yield `failed`. Exit codes: argument error 64, missing CLI/dependency 127, other failed/incomplete work nonzero, normal completion (including findings) 0, timeout 124, INT/TERM/HUP 130/143/129. Preserve the backend exit code separately.
Both backends generate an output schema from the current snapshot: enums for reviewed, unreviewed.path and findings.file contain only original paths, excluding the data/ prefix, exclusions and runtime paths. Empty snapshots do not generate invalid empty enums and remain incomplete. The schema must satisfy OpenAI strict structured outputs: every node declares a type, and objects forbid additional properties and require every property (guarded by a regression test since v0.8.5). Coverage must not duplicate paths or overlap reviewed/unreviewed lists; the wrapper merges collection omissions and still enforces semantic validation. Schema compliance does not prove a review true. Coverage failures retain fixed detailed codes without arbitrary paths or raw text. Model/usage metadata supplied by the validated unique terminal event is retained before answer semantics are checked; errors, limits and bad coverage still fail, while absent metadata remains unknown, never zero by inference.

Preflight checks are bounded to 5 seconds each. Reuse the 540-second execution default/maximum and 600-second outer deadline. Record wrapper cause before bounded TERM/KILL cleanup of this run's Claude, isolation runtime and helpers; srt signals may yield exit 0 and cannot identify cancellation.
Before startup, a temporary launchd job proves its distinct resource coalition and sole trusted anchor. Reviewer fork/setsid/double-fork processes and srt/proxies retain that kernel ownership. Cleanup uses PID-generation STOP signals, proves all reviewer members stopped and enumeration equals kernel task count, then KILLs and verifies counts. Remove this unique job and confirm zero tasks; incomplete ownership/count/cleanup never succeeds. Preserve cancellation signal; the anchor has a finite deadline. Uncatchable SIGKILL does not promise immediate cleanup; system XPC services are not owned descendants and are not killed by name. No installation into user LaunchAgents or global configuration writes.
Test normal exit, TERM resistance, parent-first exit, descendants holding output and detached helpers. Report survivors or unverified ownership; do not claim complete cleanup or kill unrelated sessions. No automatic rerun, backend switch or reduced model parameters.
Store `.answer`, `.report.json` and filtered `.log`, directories 0700/files 0600, rejecting log-root symlinks. Default logs retain essential events/classes, not full inputs, thinking, tool responses, raw auth or raw stderr. Remove temporary snapshots after execution, retaining only needed hashes/scope/diagnostics. Reuse the latest-50-group retention with a log-size cap. Logging failures cannot become no findings.

## Verification and boundaries

**Always:** reproduce failure branches; fake CLIs and temporary Git projects for free tests; separate OS permission and model tests; consistent bilingual/native entries; check only evidenced completion.
**Ask first:** dependency installation/upgrades, real model/quota calls, delegation, commits/pushes/releases/external writes; stop at failed isolation gates or changed approved decisions.
**Never:** alter global configuration, real issues or archives; substitute allowedTools/prompts/Plan for isolation; bypass permissions; switch backends/models; call stubs/manifest/Hook smoke true cross-backend acceptance.

| Clause | Success and planned verification |
|---|---|
| CR-01 | Compatible default/legacy Codex read/write; backend tests and all existing tests |
| CR-02 | Explicit Claude starts only Claude; invalid/mixed arguments, effort/write fail; no fallback/retry |
| CR-03 | Under the production filesystem policy, controlled reviewer processes actually attempt and are denied writes to source, Git, configuration and snapshot files; only designated temporary paths are writable. Original Claude initialization exposes only allowed read and result/end tools. A real out-of-scope Read denial is recorded separately. Unobserved model Write attempts remain explicitly unverified and are not evidence of OS enforcement. |
| CR-04 | Three fixed scope types; Git does not execute helpers; changes/exclusions/links correct; context tests |
| CR-05 | Normal/findings/denied/limits/empty/malformed/errors classified; fake Claude tests |
| CR-06 | Real deadline/cancellation/helper cleanup; lifecycle tests, not just the parent PID. Validate kernel ownership, real deadlines/signals, detached/double-fork/parent-exit helpers and survival of unrelated processes. Report original CLI abnormal runs per version and state-invariance checks. Unobserved natural helper variants, unresolved historical causes and long-term stability remain limitations. Failures and unknown cleanup remain fail-closed. |
| CR-07 | Checked evidence and gaps retained; missing identity/usage unknown; result regressions |
| CR-08 | Credentials absent from logs; minimal retention, permissions, limits and cleanup checked |
| CR-09 | Every public and compatibility delegate entry rejects a nested marker before auth/runtime/model startup. Original Claude initialization exposes no execution, delegation or MCP tools, with project context isolated. The marker is cooperative protection, not an OS boundary. Unobserved model recursion attempts remain explicitly unverified. |
| CR-10 | Codex main session→native Mac Claude and Claude main session→native Codex separately record versions/backend/scope/permissions/results/limits |

Integrate new free, model-free tests into `PYTHONDONTWRITEBYTECODE=1 /bin/bash scripts/validate.sh`. Native manifest checks: `claude plugin validate .` and `claude plugin validate ./plugins/delegate`.
Live host acceptance needs separate approval and explicitly loaded source. Use fixed small fixtures and verify source/Git/configuration unchanged. Missing auth/runtime/host conditions remain unverified. Different model perspectives do not guarantee accuracy.

## Official sources and historical routes (not current deployment requirements)

Research date: 2026-10-09; local versions and actual free results are in todo. Recheck exact CLI/runtime versions during implementation.
Official sources: [headless](https://code.claude.com/docs/en/headless), [CLI](https://code.claude.com/docs/en/cli-reference), [permissions](https://code.claude.com/docs/en/permissions), [authentication](https://code.claude.com/docs/en/authentication), [SDK](https://code.claude.com/docs/en/agent-sdk/overview), [Bash sandbox](https://code.claude.com/docs/en/sandboxing), [models/effort/fallback](https://code.claude.com/docs/en/model-config), [hooks](https://code.claude.com/docs/en/hooks), [srt](https://github.com/anthropics/sandbox-runtime).
During design srt was absent; the user subsequently authorized a dedicated temporary installation. The actual macOS policy/permission suite passed 13 cases (including 5 unit tests), but detached-helper cleanup failed for timeout, cancellation and parent-first exit. At that time the first implementation gate failed. The old group runner is not enabled for Claude; the later Linux revision is historical, and ADR-004 describes the new native runner. Numeric-proxy fixtures do not establish original Claude DNS/TLS/auth compatibility; both live host directions remain unverified. See [actual evidence (Chinese administrative record)](../verification/2026-10-09-claude-review.md). Nested sandbox-exec denial by the tool sandbox does not mean the host lacks isolation; actual probes ran outside that outer sandbox.
[ADR-003](decisions/ADR-003-review-process-boundary.md) now has design/free-implementation approval for the dedicated Linux VM/service revision; 15 Linux and 2 SSH model-free boundary probes passed in the dedicated temporary environment; original CLI startup/settings/authentication and tool permissions remain unverified. Platform approval is not a support claim. Official SDK/subscription statements have different scopes (ADR); no credential mediation or entitlement guarantees. If strict boundaries cannot be met, present a concrete revised decision rather than weakening CR-03/06.

Linux srt root denyRead preserves kernel directories, so additionally mask `/sys` and `/run`; allowLocalBinding=false does not establish Linux bind denial. The validated arm64 path adds `review_network.py` no_new_privs/seccomp bind/listen prohibition inside srt, failing closed without assuming other ABI support. Trusted per-service ExecStopPost retains end facts in a control directory unavailable to the reviewer, then the wrapper checks kernel cgroup emptiness; early unit collection is not resolved by guessing query results. See the [actual Linux record](../verification/2026-10-09-claude-review-linux.md) for proof and remaining original-CLI conditions. This was the 2026-10-09 stopping point; see below for later Checkpoint 1 acceptance and source progress.

## Executable JSON examples and configuration

As of 2026-10-10 the public backend and doctor use native Mac CLI+srt+coalition, without guest configuration. Prior VM/SSH failures and batches remain historical evidence; see the [native record](../verification/2026-10-10-claude-review-mac-native.md) for Mac boundaries, original model-free authentication and public fake-CLI checks. The normal real -p Codex→Claude review completed in batch four; active prohibited-tool attempts, authentication refresh, dynamic managed policy and a successful repaired reverse review remain unverified. No release or installed copy update occurred.

An explicit context (replace repository/workdir with the business Git root; `scope.include` rejects `.` and wildcards):

```json
{
  "schema_version": 1,
  "repository": "/absolute/business-repository",
  "working_directory": "/absolute/business-repository",
  "review_type": "diff",
  "scope": {"include": ["src/login"], "exclude": ["src/login/generated"]},
  "baseline": {"mode": "commits", "from": "main", "to": "HEAD"},
  "context_files": ["spec/login.md", "tasks/login/plan.md"],
  "acceptance_criteria": ["Failed login must not bypass permission checks"],
  "uncommitted_changes": {"staged": false, "unstaged": false, "untracked": false},
  "allowed_tools": ["Read", "Glob", "Grep"],
  "stop_conditions": ["scope_complete", "permission_denied", "context_missing", "limit_reached", "input_changed"]
}
```

`module` adds a `module` string to scope and still requires file boundaries; `paths` specifies finite include/exclude paths. `commits` resolves two SHAs, requires all uncommitted flags false, and snapshots target blobs rather than current files. `staged` compares HEAD→index with true/false/false flags and index snapshots. `unstaged` compares index→worktree with false/true/false flags; existing staged content is a baseline, outside that diff. `working-tree` compares HEAD→worktree, requires staged/unstaged true and explicit untracked true/false. These three noncommit baselines contain only `mode`. All modes record actual dirty state; omission never silently includes untracked files. Untracked files follow git's standard exclude rules: repository `.gitignore`, `.git/info/exclude`, and the default global ignore file (`$XDG_CONFIG_HOME/git/ignore`, or `~/.config/git/ignore` when unset); Git probes still skip global config, so a custom `core.excludesFile` set there does not apply. Common mode requires HEAD; legacy free-text Codex retains unborn-repository support.

Limits: 256 regular files, 2 MiB/file, 8 MiB snapshot, 1 MiB diff, 64 KiB context JSON, 65536 task characters. Excess file scope fails before execution; binary/link/deleted-target/read failures become unreviewed. Location validation currently covers target snapshot lines; deleted old-side lines are not invented. Files live at `snapshot/data/<original path>` with the same mapping for both backends. Schema/control/logs stay outside the source project. Initial tool event is bounded to 64 KiB; stdout/stderr to 1 MiB with finite monitoring-interval overshoot, not a claimed instantaneous disk quota.

Resolve local dependencies from PATH, or select an existing independent installation without automatic installation/configuration changes:

```bash
DELEGATE_SRT_BIN=/absolute/existing/srt DELEGATE_NODE_BIN=/absolute/existing/node /bin/bash /path/to/delegate-plugin/plugins/delegate/scripts/delegate-exec.sh --backend claude-code --review-context /path/review.json --model sonnet "Review the specified scope"
```

DELEGATE_CLAUDE_BIN may select an existing CLI. All three paths must name existing executable absolute paths and are canonicalized. Old DELEGATE_CLAUDE_GUEST_CONFIG fails explicitly with guest_configuration_no_longer_supported, never silently becoming local execution. Auth status and review use the same file boundary; only safe method/provider fields persist. The latest 2.1.296 claude.ai authentication preflight passed. The cause of earlier 2.1.295 authentication_missing results remains unknown; neither user logout nor the version change as a root-cause fix is established. Refresh and other methods remain unverified. Explicit API key/token/provider/CLAUDE_CONFIG_DIR overrides are rejected in v1 without login fallback; only an `ANTHROPIC_BASE_URL` equivalent to the official default endpoint is accepted (rules under "Permissions, context and authentication"). Only api.anthropic.com:443, claude.ai:443 and platform.claude.com:443 are permitted; no review network tools or broader endpoints. Unverified managed configuration fails without policy bypass.

Backend-specific model validation rejects the opposite model family, opusplan switching mode and invalid syntax. Unknown valid slugs fail through the selected CLI without removing flags/retrying. Claude effort is refused; Codex accepts none/minimal/low/medium/high/xhigh with actual model support enforced by CLI failure. Requested and observed models stay separate; multiple-model evidence or full-ID mismatch prevents completion. Absent model evidence means unknown, never a guessed alias version.

Reports include backend_started (review invocation, excluding version/auth probes), verified CLI version/safe authentication method, and unknown host when reliable evidence is absent. Codex retains cleanup_scope=existing_codex_process_group and its detached limitation; Claude uses cleanup_scope=kernel_coalition and cannot succeed with unverified identity/count/cleanup.

Common answer/report/log use 0700/0600 and at most 50 groups; logs contain only backend/status/safe codes, excluding raw stderr, authentication, thinking, tasks and tools. Confirmed cleanup removes snapshots/run directories. Unknown cleanup preserves trusted control facts in a 0700 directory; raw stdin/stdout/stderr files are deleted; retained_control appears only in the private report, without raw dumps. Findings may contain authorized scope data, not credential diagnostics. Real model calls and Git delivery require separate authorization.

Native execution/doctor use dedicated short 0700 directories under `/private/tmp`, avoiding srt proxy startup failure under the long default Mac TMPDIR. Final answer/report/log still use the common private artifact directory. The actual long-TMPDIR fake-CLI regression failed before the fix and passed afterwards.

2026-10-12 reverse batch-two reconciliation: the recipient reported one fixed driver run; the frozen Claude process had restarted, so the host guard stopped before model execution. Independent checks confirm unchanged four-file/context/Git inputs and absent marker/logs/result. This is not a successful review; a successful repaired reverse review is still unverified. A third batch only has a model-free preview with the current frozen host identity; no new message or model call has occurred. See the [third preview](../verification/2026-10-12-claude-review-mac-reverse-third-plan.md).

## Codex preflight diagnostics and invocation environment (2026-10-12)

Common review keeps codex_preflight_failed and adds a trusted stage code: codex_cli_missing, codex_version_probe_failed, codex_version_probe_timeout/unavailable, codex_login_probe_timeout/unavailable, codex_login_status_failed or codex_login_method_unsupported. These come from controlled check branches, never raw CLI stdout/stderr, credentials, paths or environment values. They retain backend_started=false, conditions_missing/inconclusive and unreviewed scope. The original two-value backend.check API, exit codes and legacy CLI messages remain compatible. An unexecutable version probe does not imply the user is logged out; no automatic installation, upgrade or login occurs. After launch, when the event stream contains an error or turn.failed event, the fixed code codex_turn_failed is added besides codex_result_invalid, plus codex_output_schema_rejected when the error mentions invalid_json_schema (since v0.8.5). Only fixed markers are matched; raw error text never enters the report or log.

Reverse batch three verified the actual Claude host ancestry, but Node12 at the front of the recipient Bash PATH prevented the Codex version probe: exit127, all four files unreviewed, no review backend start. Free source-side probes reproduced the Node12 failure and existing Node24.18.0 success; see the [third result](../verification/2026-10-12-claude-review-mac-reverse-third-result.json). A new acceptance driver pins an existing Node path/version/hash only for its child process; no user PATH/config changes and no runtime changes or retry inside the stopped approved batch. Successful repaired real reverse acceptance remains unverified.

### 2026-10-13: local installation paths and supervisor startup

The launchd interpreter may be unable to reopen plugin installation files under Documents. The main session stages only the three trusted supervisor/parser modules review_macos.py, review_result.py and claude_review.py inside the existing private control tree (0700 directory,0600 files), then starts the temporary job there. This step copies no source snapshots, credentials or other user data. The reviewer remains denied read/write access to the entire control tree; tools, network, identity proof, deadlines and cleanup are unchanged. It changes no system permissions, global configuration or authentication and switches no backend. Path-denial and model-free fix evidence is recorded separately; a startup probe does not establish a successful real-model review.

## Sandbox certificate trust (S88, 2026-11-18, approved)

**Status:** approved by the user on 2026-11-18 ("批准，开始实现", i.e. "approved, start implementing"); tasks are in the S88 section of the [plan](../../tasks/claude-review/plan.md), planned for v0.8.6.

### Problem

With TLS-decrypting network software installed (observed: Cloudflare WARP, since 11-02), `api.anthropic.com` is served with a certificate issued by that software's root certificate, which is trusted only in the system keychain. claude outside the sandbox uses system trust and works; claude inside the srt sandbox cannot read it and fails to connect (`assistant.error=server_error`, text containing `SELF_SIGNED_CERT_IN_CHAIN`), reported as `claude_api_tls_untrusted` since v0.8.5. The user will not change the network software's exclusion settings and wants delegate to solve it.

### Goal

The root certificates trusted by the Claude review backend inside the sandbox match the root certificates the local user has **explicitly marked as trusted** outside it: nothing more is trusted, no manual step is required, and the network allowlist is unchanged.

### Approach (option C: automatic export)

Before starting srt for each Claude backend review (and the same preflight of `doctor --backend claude-code`):

1. **Read trust settings**: `/usr/bin/security trust-settings-export -d <file>` for the admin domain and `/usr/bin/security trust-settings-export <file>` for the user domain, written to this run's private control directory, each with a 5-second deadline. Read-only; the keychain and trust settings are never changed.
2. **Select certificates** by SHA-1 that are "explicitly trusted". A record is selected only if either:
   - `trustSettings` is an empty array (unconditional trust); or
   - it contains an entry with `kSecTrustSettingsResult` 1 (TrustRoot) or 2 (TrustAsRoot) whose policy name is absent or `sslServer` or `basicX509`.

   Any record with `kSecTrustSettingsResult` 3 (Deny) whose policy name is absent or `sslServer` is excluded. Trust limited to other policies (such as code signing) is not selected.
3. **Fetch the certificates**: the export holds SHA-1 hashes only. Read `/Library/Keychains/System.keychain` and the user's `login.keychain-db` with `/usr/bin/security find-certificate -a -Z -p`, **recompute the SHA-1 of each DER** locally, and keep only certificates matching step 2. Missing hashes are ignored.
4. **Write the file**: selected certificates are written as PEM into a read-only directory for this run (directory 0700, file 0400, created by delegate, outside the writable directory). At most 64 certificates and 1 MiB; exceeding either counts as an export failure.
5. **Hand it to the sandbox**: add the file to srt's readable paths (not writable) and set `NODE_EXTRA_CA_CERTS=<that file>` in the fixed environment given to claude. Node **adds** this trust; claude's bundled public roots still apply. The tool layer adds the usual Read deny for the path, so the reviewer cannot read it.
6. **Clean up** with this run's control directory; nothing is cached or reused across runs.

**Failures:** if any step fails or times out, or nothing is selected, the variable is **not set** and the review runs as in v0.8.5; the report adds the non-fatal diagnostic `system_trust_export_unavailable` (only on export failure; selecting zero certificates is not a failure). If a certificate problem still occurs, `claude_api_tls_untrusted` is reported as before.

**doctor:** `doctor --backend claude-code` shows how many certificates were exported, or `system_trust_export_unavailable`, without certificate names, hashes or paths; doctor still makes no network requests.

### Boundaries

**Always:** trust only certificates the admin or user has explicitly trusted outside the sandbox; recompute every certificate hash; keep the file read-only, private and deleted after use; leave the Codex backend and run unaffected.
**Ask first:** sources beyond explicit trust settings, network allowlist changes, real model acceptance (one Claude backend review on a TLS-decrypting network, using Claude quota).
**Never:** enable srt's `enableWeakerNetworkIsolation` (opening trustd, which srt itself flags as an exfiltration vector); read or copy private keys; write the keychain or trust settings; **replace** the trust store with `SSL_CERT_FILE` or similar; inherit the caller's `NODE_EXTRA_CA_CERTS` (caller variables still do not enter the sandbox, so an arbitrary file cannot widen trust); put certificate names, hashes or paths in reports or logs.

### Success criteria

| Clause | Success criterion and planned verification |
|---|---|
| CR-11 | Selection rules: fixed trust-settings fixtures cover unconditional trust, sslServer/basicX509 trust, Deny, other-policy-only and unspecified results, with the correct selected set; certificates with a mismatched hash or missing from the keychains are not selected |
| CR-12 | Files and boundary: directory 0700, file 0400; the path is in srt's readable list and not its writable list; the tool-layer Read deny covers it; the fixed environment has `NODE_EXTRA_CA_CERTS` pointing only to that file; the caller's variable of the same name is not inherited; the file is deleted after the run |
| CR-13 | Failure means "no added trust": a missing `security`, nonzero exit, timeout, invalid output, more than 64 certificates or 1 MiB leave the variable unset and report `system_trust_export_unavailable` while the review proceeds; reports and logs contain no certificate names, hashes or paths |
| CR-14 | Real acceptance (separately authorized): on a TLS-decrypting network a Claude backend review of a fixed small fixture is `completed` with source, Git and configuration unchanged; with the feature off on the same network the original failure reproduces as a control |

All free parts are tested with a fake `security` command and temporary directories, never reading the real keychain or calling a model, and are wired into `scripts/validate.sh`.

### To confirm

1. Selected certificates are not checked for being CA certificates (basicConstraints); system trust settings decide, so a leaf certificate trusted on its own is also selected. I consider this acceptable because it is already trusted outside the sandbox.
2. This Mac currently has three explicitly trusted certificates: the Cloudflare Gateway CA and two mkcert local development certificates; all three would be imported into the sandbox.

## Review failure localization diagnostics (2026-11-25, approved)

**Status:** Approved by the user on 2026-11-25; tasks are in the "Review failure localization diagnostics" section of the [plan](../../tasks/claude-review/plan.md). Adds fixed diagnostic codes only; review behavior, exit codes, report fields and the sandbox boundary are unchanged.

### Problem

On 2026-11-24 autopr-design ran `review --backend claude-code` three times on this Mac and all three failed. Cleanup was confirmed each time (`cleanup=confirmed`), but the existing codes cannot locate the cause:

- **Run 1:** `timed_out` with `probe_timed_out`, `backend_started=false`. The three probes (`--version`, `--help`, `auth status`) share this code, so it does not say which one exceeded the 5-second limit.
- **Runs 2 and 3:** `failed` with `stream_empty_or_oversized`, `backend_started=true`, exit code 1. The code implies two facts:
  1. While the child ran, the supervisor read a valid init event from stdout; otherwise it records `initial_output_empty` or `tool_boundary_unverified`.
  2. stdout did not exceed 1 MiB; otherwise it records `output_limit`.

  Yet the controller then read the same stdout file as empty, and the original CLI exited non-zero. The current report cannot tell apart three cases: the file was missing, fewer bytes were read than were written, or the original CLI exited with its own error.

### Goal

When the same failure happens again, the fixed codes say which probe timed out, whether stdout was missing or read short, and whether the original CLI exited non-zero or wrote to stderr.

### Approach

1. **Probe stage code:** when a probe itself fails (`probe_timed_out`, `probe_cancelled`, `probe_failed`, `probe_unavailable`, `probe_cleanup_unverified`, `probe_output_invalid`), append a stage code `probe_stage_version`, `probe_stage_help` or `probe_stage_auth` after the original code. Failures judged after a successful probe (unsupported version, missing capability, authentication) get no stage code. Existing codes and state mapping are unchanged.
2. **Supervisor byte counts:** the supervisor (the anchor in `review_macos.py`) adds two integers, `stdout_bytes` and `stderr_bytes`, taken from file sizes, to its end record. They stay inside the private control directory and never enter the report or logs.
3. **Controller check:** after reading stdout the controller compares with the supervisor's counts:
   - stdout file missing: record `stream_file_missing`;
   - fewer bytes read than recorded (including zero): record `stream_read_short`.
4. **Original CLI exit:** the supervisor already records `launcher_exit_code`, which the report does not carry. When the review did not complete (`execution_status` is not `completed`), append:
   - `backend_exit_nonzero` only when `execution_status` is `failed` and the exit code is non-zero (on timeout or cancel delegate stops the child, so its exit code says nothing about the original CLI);
   - `backend_stderr_nonempty` when `stderr_bytes` is greater than 0.

   A completed review gets neither code, so normal CLI warnings do not clutter a successful report. Neither the exit code value nor stderr content enters the report or logs.

`claude_review.execute` appends the codes from items 2–4 after the report is built, outside the supervisor's diagnostics list, so a completed review is never turned into a failure. All of these are additional codes. Existing codes such as `stream_empty_or_oversized` stay; `execution_status`, `review_outcome`, exit codes and report fields are unchanged. Per integration-interface, `diagnostics` is diagnostic information that consumers should not rely on, so the interface stays at 1.7.

### Boundaries

**Always:**
- Diagnostics use fixed identifiers only.
- Byte counts and exit codes are used only to decide which code to write.
- New tests are written first and confirmed to fail.
- The Codex backend and run are unaffected.

**Ask first:**
- Changing the probe deadline.
- Reproducing with real Claude quota.
- Exposing byte counts or exit codes as report fields (that needs an interface bump).

**Never:**
- Write stdout, stderr, prompts or authentication content to the report, logs or anywhere outside the control directory.
- Relax the sandbox or network boundary.
- Add retries or backend switching.

### Success criteria

| Clause | Success standard and planned verification |
|---|---|
| CR-15 | Probe stage codes: a fake invoker makes each of the three probes time out, fail, cancel, become unavailable, leave cleanup unverified or return oversized output; each report carries the matching `probe_stage_*`; failures judged after a successful probe carry none; existing code, `execution_status` and `backend_started=false` unchanged |
| CR-16 | Stream loss localization: with fake end records and temporary directories, build three cases — stdout file missing, fewer bytes read than recorded, and bytes matching. The first two report `stream_file_missing` and `stream_read_short`; the third reports neither; `stream_empty_or_oversized` still appears as before |
| CR-17 | Exit facts: the MacBoundary fixture runs a fake backend that writes stderr and exits non-zero; the end record has `stderr_bytes` > 0 and a non-zero `launcher_exit_code`. A fake invoker then shows a `failed` report carries `backend_exit_nonzero` and `backend_stderr_nonempty`, and a timed-out or cancelled one only the latter; neither appears for a clean exit without stderr, nor for a completed review that wrote stderr; no stderr text or exit code value appears in the report or logs |

All free checks use fake invokers, temporary directories and the existing MacBoundary fixture, call no model, and run in `scripts/validate.sh`. A real reproduction is left to autopr-design after the patch release, on a voluntary basis; this spec does not require Claude quota.

### Open questions

1. Decided (2026-11-25): the probe deadline stays at 5 seconds; revisit after the stage codes are seen. (Real runs on 2026-11-26 showed 5 seconds occasionally misjudges; see "Claude Code probe deadline raised".)
2. Decided (2026-11-25, code review suggestions 2 and 3, approved by the user): `backend_exit_nonzero` is appended only for `failed`; stage codes cover all six failure codes produced by the probe itself.

## Missing modules in staged supervisor code (2026-11-25, approved)

**Status:** Approved by the user on 2026-11-25; tasks are in the "Missing modules in staged supervisor code" section of the [plan](../../tasks/claude-review/plan.md). Fixes the claude-code backend failing on every macOS run since v0.10.0; the sandbox boundary, report fields and interface version (still 1.7) are unchanged.

### Problem

The macOS native supervisor (the anchor in `review_macos.py`) does not run from the plugin directory. It runs from three files staged in the private control directory: `review_macos.py`, `review_result.py` and `claude_review.py` (see "2026-10-13: local installation paths and supervisor startup" above).

On its first init-event check the supervisor imports `review_result`:
- since v0.10.0, `review_result.py` imports `review_recheck` at the top;
- since v0.12.0 it also imports `review_context`, which in turn imports `review_fingerprint` and `review_guest`.

None of these modules is staged, so the import raises `ModuleNotFoundError`. That exception is not among the types the supervisor catches, so its cleanup stops the original CLI it has just started:
- the result is `execution_status=failed`, with diagnostics holding only `stream_empty_or_oversized`, plus `backend_exit_nonzero` since v0.12.2;
- stdout is empty and 0 files are reviewed.

autopr-design's four failures on 2026-11-24 and 25 match this. Importing `review_result` in an isolated directory holding only the three staged files reproduces `ModuleNotFoundError: No module named 'review_context'` on this Mac.

The guest path (`GUEST_FILES` in `review_transport.py`) has the same problem: the list lacks `review_fingerprint.py` and `review_recheck.py`, so importing `review_result` fails there too.

### Goal

1. The staged supervisor code imports and runs on its own, without unstaged modules.
2. A future import that breaks this fails a free test instead of a real review.
3. An unexpected supervisor exception leaves a fixed diagnostic code instead of empty diagnostics.

### Approach

1. **Init check as its own module:**
   - Add `review_init.py`, depending only on the standard library and the staged `claude_review.unique_object`.
   - Move `ResultError`, `init_error`, `init_valid` and `read_init` into it unchanged.
   - `review_result` imports these four names from `review_init`, so existing calls and the exception class are unchanged and `review_result.ResultError` stays the same class.
   - The supervisor imports from `review_init`.
   - The staged list becomes `review_macos.py`, `review_init.py`, `claude_review.py`; `review_result.py` is no longer staged.
2. **Complete the guest list:** add `review_fingerprint.py` and `review_recheck.py` to `GUEST_FILES`, so the import closure of the guest entry and `review_service` is complete.
3. **Fallback diagnostic:** when the supervisor hits an unexpected exception after starting the original CLI:
   - it records the fixed code `anchor_internal_error` and the state is failed;
   - cleanup proceeds as usual;
   - the exception text never enters the end record, report or logs.
4. **Import-closure regression test:**
   - A new test copies each staged list (Mac supervisor, guest) into an isolated temporary directory.
   - It imports, with `python3 -I -B`, each entry module and the modules imported lazily at run time (Mac: `review_macos`, `review_init`; guest: `review_guest_entry`, `review_service`, `review_result`).
   - Any failed import fails the test. The test runs in `scripts/validate.sh`.

### Boundaries

**Always:**
- The moved functions keep their logic and every existing `test-review-result.py` test passes.
- New tests are written first and confirmed to fail on the current code.
- The Codex backend and run are unaffected.

**Ask first:**
- Extending staging beyond the plugin directory.
- Real acceptance with Claude quota (CR-21).

**Never:**
- Make the supervisor import code from the plugin install directory (the launchd interpreter may be unable to read Documents; see the 2026-10-13 section).
- Relax the reviewer's read/write ban on the control directory.
- Write exception text to the report or logs.

### Success criteria

| Clause | Success standard and planned verification |
|---|---|
| CR-18 | Import closure: in an isolated directory holding only a staged list's files, the entry and lazily imported modules of both the Mac supervisor list and the guest list import; the same test fails on the code before the fix |
| CR-19 | Behavior unchanged: `review_result` still exports `ResultError`, `init_error`, `init_valid` and `read_init`, as the same objects as in `review_init`; existing result and init-check tests all pass |
| CR-20 | Fallback diagnostic: the MacBoundary fixture makes the supervisor raise an unexpected exception after starting the child; the end record holds `anchor_internal_error`, the state is failed and cleanup is confirmed; no exception text appears in the record |
| CR-21 | Real acceptance (separately authorized): after release, autopr-design reruns the same scope with the installed version and gets `execution_status=completed` |

Free checks use temporary directories, fake invokers and the existing MacBoundary fixture, and call no model. The real fixtures that need `--srt` are run by the user in a terminal.

### Open questions

1. There is no ready Lima environment on this Mac to run the guest path for real, so this change only adds the import-closure test for it.

## Claude Code probe deadline raised (2026-11-26, approved)

**Status:** Approved by the user on 2026-11-26: 「批准；Q1 15 秒；Q2 不重试」 — "Approved; Q1 15 seconds; Q2 no retry". Source: on 2026-11-26 the user asked this session to run milestone M1 of the s110 usage draft for real (「跑 s110 的 M1」 — "run s110's M1"); U2 was unstable, and the user judged it failed and asked for a task (「不通过，补探测期限任务」 — "failed; add a probe-deadline task"). The record is in the "M1 real run failed" section of the [reviewer-selection todo](../../tasks/reviewer-selection/todo.md). This section revises item 1 of "Open questions" in "Review failure localization diagnostics" above (keep the 5-second probe deadline).

### Problem

`--backend auto` and `review_doctor.py --reviewers` decide whether Claude Code is usable through `reviewer_select.claude_check`: create a temporary directory, check the isolated runtime, then run three probes (`--version`, `--help`, `auth status`). Each probe had a fixed 5-second deadline (`deadline=5` in `claude_review._probe`).

Real runs with installed 0.12.3 on 2026-11-26:
- With Codex removed, the same `review --backend auto` command ran three times. The first two exited 127 with `probe_timed_out` and `probe_cleanup_unverified` and were judged "no reviewer available"; only the third fell back to Claude Code and finished.
- Calling `claude_check` directly six times took 4–19 seconds in total, once with `probe_timed_out`.
- Eighteen later timed runs took about 2 seconds each, 0.3–0.6 seconds per probe; the slow cases did not reproduce.

So probes are normally far below 5 seconds, but the Claude CLI occasionally stalls for several seconds at start-up, and a probe that hits it times out. Users with only Claude Code are then misjudged as "unreviewed", and the doctor listing flips. The auto-selection report also carried only `probe_timed_out`, without the `probe_stage_*` code of item 1 above.

### Goal

An occasional slow Claude CLI start no longer marks Claude Code unusable; probes stay bounded and a real hang is still unusable; next time the auto-selection report names the probe.

### Approach

1. **Deadline raised:** all three probes get 15 seconds instead of 5 (worst case 45 seconds in total). Bounded TERM/KILL cleanup after expiry, diagnostic codes and state mapping are unchanged. The review's 540-second and outer 600-second deadlines are unchanged.
2. **No retry:** the boundary "never add retries" above stays. One probe timeout still means unusable.
3. **Stage codes in auto selection:** when `claude_check` finds Claude Code unusable because a probe itself failed, the "unreviewed" report of `--backend auto` appends `probe_stage_version`, `probe_stage_help` or `probe_stage_auth` after the `claude_cli_*`/`probe_*` code, by the rule of item 1 above. `doctor --reviewers` still shows only the main code; its output format is unchanged.

No report field, exit code or interface version (still 1.7) changes; `diagnostics` only gains fixed codes.

### Boundaries

**Always:**
- change only this one constant, shared by the three probes;
- write new tests first and confirm they fail;
- leave the Codex backend and run unaffected.

**Ask first:**
- any deadline other than 15 seconds;
- real runs that use model quota (rerunning U2 after release is reviewer-selection Task 7, a gate).

**Never:**
- add retries or backend switching;
- remove the deadline or make it unbounded;
- loosen sandbox or network boundaries.

### Success criteria

| Clause | Success criterion and planned verification |
|---|---|
| CR-22 | Probe deadline: a fake invoker records the deadline `preflight` passes to each of the three probes, all 15; a fake `timed_out` still reports `probe_timed_out` plus the stage code, `backend_started=false` |
| CR-23 | Stage codes in auto selection: a fake `claude_check` failure (probe timeout, cleanup unverified) through the "unreviewed" path of `--backend auto` gives `diagnostics` with `no_reviewer_available`, the original code and the matching `probe_stage_*`; judgement failures after a successful probe (such as `authentication_missing`) carry no stage |
| CR-24 | Real recheck: after release, with Codex removed, the same `review --backend auto` command runs three times in a row and each falls back to Claude Code and completes (reviewer-selection Task 7; needs the user's quota authorization) |

CR-22 and CR-23 use fake invokers, call no model, and are part of `scripts/validate.sh`.

### Open questions

1. Decided (2026-11-26): 15 seconds. Probes normally take about 0.5 seconds and the slow whole checks took 9–19 seconds; 15 seconds covers most stalls while a real hang waits at most 45 seconds. Alternatives were 10 seconds (worst case 30, less coverage) and 30 seconds (worst case 90; the doctor listing could take a minute and a half).
2. Decided (2026-11-26): no retry; the existing boundary stays. A retry doubles the wait on a real hang and hides real CLI problems; the longer deadline already covers occasional slow starts.

## Recovery hint for an expired Claude login token (2026-11-26, approved)

**Status:** Approved by the user on 2026-11-26: 「批准；Q1 A；Q2 A」 — "Approved; Q1 A; Q2 A"; the post-review revision of the check note was re-approved the same day: 「批准修订，提交开 PR」 — "Revision approved, commit and open a PR". Source: ecosystem-lead #23145, stating the user's words 「先让 delegate 修令牌过期的问题」 — "have delegate fix the token-expiry problem first"; this is defect 1 in section 4 and gap 1 in section 6 of the delegate inventory (2026-11-26). The reproduction record follows.

### Problem

After the Claude login token expires, `review --backend claude-code` always fails, and the failure carries only fixed codes, so callers do not know how to recover and fall back to a subagent:

- autopilot-hub failed twice on 11-26 (#23130) after five successes earlier in the same session.
- This session reproduced it at 02:28 (UTC) on 11-26 with installed 0.12.4: exit 1, `failed`, diagnostics `claude_api_authentication_failed`, `backend_result_error`, `backend_exit_nonzero`, `backend_started=true` (the CLI started; the API rejected the credential).
- After running `claude -p "ok"` once outside the sandbox at 02:30, the same command succeeded at 02:31 (`completed`).

The checks cannot see it:
- `review_doctor.py --backend claude-code` and `claude auth status` reported logged in (claude.ai/firstParty) before and after the failure.
- The only expiry-related field in `claude auth status --json` is `loginExpiresAt`. Measured, it is the expiry of the whole login (2026-12-17) and did not change after the 02:30 refresh, so it does not show whether the short-lived access token is valid.
- None of the three preflight probes (`--version`, `--help`, `auth status`) reaches the API.

Cause (inferred, not directly proven): during review the sandbox mounts `~/.claude`, `~/.claude.json` and `~/Library/Keychains` read-only and denies writes to the user's home (`review_native.py`, `review_isolation.py`). After the access token expires, the CLI inside the sandbox cannot write back a refresh and uses the old token. delegate does not read the keychain, so the token state cannot be proven locally.

### Goal

When the token has expired, callers get one actionable sentence they can pass to the user, from both the report and stderr; the check no longer suggests that "logged in" means a review will work.

### Approach

1. **Recovery code and hint:** when the review report's `diagnostics` contains `claude_api_authentication_failed`, append the fixed code `claude_login_refresh_required`, and print one fixed line to stderr:

   ```text
   delegate: Claude 登录令牌可能已过期：请在沙箱外的终端运行一次 `claude`（例如 claude -p "ok"）刷新登录后重试；仍失败时运行 claude /login 重新登录。
   ```

   ("The Claude login token may have expired: run `claude` once in a terminal outside the sandbox (for example claude -p "ok") to refresh the login, then retry; if it still fails, run claude /login to log in again.") The line is printed only with this code and contains no credential, account or raw error text. It also applies when `--backend auto` selects Claude Code and fails.
2. **Check note:** when the authentication check passes, `review_doctor.py --backend claude-code` adds one fixed line (revised after review on 2026-11-26: it first said "refresh as above", which has nothing above it in the check output, so it now spells out the refresh steps, word for word as in the code and tests):

   ```text
   已登录只说明本机存有凭据，不代表登录令牌仍然有效；审查若报 claude_api_authentication_failed，请在沙箱外的终端运行一次 `claude`（例如 claude -p "ok"）刷新登录后重试；仍失败时运行 claude /login 重新登录。
   ```

   ("Logged in only means credentials are stored locally, not that the login token is still valid; if a review reports claude_api_authentication_failed, run `claude` once in a terminal outside the sandbox … then retry; if it still fails, run claude /login.") The `doctor --reviewers` listing and JSON are unchanged.
3. **No token validation:** the check does not try to validate the token. Measured evidence: `auth status` cannot show the access-token state (above); every way to prove a token valid calls the API (uses quota) or reads credentials (out of bounds), and this spec does neither.

Report fields, exit codes and the interface version (1.7) are unchanged; `diagnostics` only gains a fixed code.

### Boundaries

**Always:** fixed hint text, checked verbatim by tests; write new tests first and confirm they fail; the Codex backend and run are unaffected.

**Ask first:** any real call in the check that uses quota; changing the sandbox's read/write or network boundaries (for example letting the CLI write back a refreshed token).

**Never:** refresh tokens for the user, read or write credential files or the keychain, or change global configuration; write raw authentication errors, accounts or emails to the report, logs or stderr.

### Success criteria

| Clause | Success criterion and planned verification |
|---|---|
| CR-25 | Recovery code: a fake invoker emits an assistant event with `error: authentication_failed`; `diagnostics` contains `claude_api_authentication_failed` followed by `claude_login_refresh_required`; other `claude_api_*` errors (such as `rate_limit`) do not add it |
| CR-26 | stderr hint: through the public entry, stderr contains the fixed hint line exactly once for that failure and not at all without the code; stdout still holds only the report JSON |
| CR-27 | Check note: `review_doctor.py --backend claude-code` prints the fixed note when authentication passes; `--reviewers` text and JSON are unchanged |
| CR-28 | Real recheck: after release, when a token really expires, one run with the installed version shows the hint in the report and stderr and recovers after following it (expiry cannot be produced on demand; recorded when it happens; does not block merging) |

CR-25 to CR-27 use fake invokers and existing fixtures, call no model, and are part of `scripts/validate.sh`.

### Open questions

1. Decided (2026-11-26): the recovery code is `claude_login_refresh_required`; it names what to do, so callers can branch on it. The alternative was `claude_token_possibly_expired` (naming the likely cause).
2. Decided (2026-11-26): the hint goes only to stderr and the fixed code, not into `limitations`; `limitations` holds a fixed capability statement, and mixing a one-off failure hint into it would break "report fields unchanged"; callers can already branch on the fixed code.

## Appendix: historical continuations (original status, not current conclusions)

**S5/S6 batch, 2026-10-14:** S5 synchronized the Task9l diagnostic fix into both hosts, passing 16 checks and 48 installed result regressions; Task9n standard-workspace validation passed 157/53/19. The S6 diagnostic follow-up verified the specified out-of-snapshot Read tool denial and exact target attribution, with confirmed cleanup. Review coverage was 1/4, failed/inconclusive; complete Task2/6/8 conditions remain unfinished. The causes of S4 and the original S6 authentication failure remain unknown, without a retroactive fix claim. See the [follow-up result](../verification/2026-10-14-delegate-s6-diagnostic-followup-result.md) (Chinese).

**2026-10-13 repair batch:** S2 verified ordinary bidirectional reviews and all four entries on its frozen source. Subsequent CMD-001/CMD-002/DOC-001 fixes passed free148/53/19 checks and are synchronized into both normal installations with 16 model-free checks. They have not been revalidated with real models or reloaded into existing sessions in this batch. Full security acceptance remains incomplete. See the [latest fix record](../verification/2026-10-13-delegate-command-fixes-result.md) (Chinese). Earlier dated status below retains its historical evidence and does not validate these new fixes.

Date: 2026-10-13. Status: native Mac implementation and free verification are complete; both directions have successful limited four-file real reviews. The latest Claude primary-session→Codex0.162.1/Node24.18.0 reviewed 4/4 files, with a checked core defect and unchanged inputs/Git/source; see the [closeout evidence](../verification/2026-10-12-claude-review-mac-reverse-fourth-success.md) (Chinese). The earlier Codex→Claude2.1.296 success covers its pinned historical source/versions only. New slash-host usability, active model write/recursive attempts, authentication refresh and abnormal helpers remain unverified; complete acceptance is unfinished. The latest strict authentication preflight passed; earlier failures retain an unknown cause. Scope is the current Mac; VM evidence is historical. Installation, additional model runs, commits, pushes and releases require separate authorization. The 2026-10-12 isolated Codex source installation succeeded, but native migration generated review/run/doctor only; help was missing. The size overflow is fixed and one native CLI installation produced all four command skills, independently checked in its actual cache. Desktop/Claude new-command behavior remains pending; see the [recheck result](../verification/2026-10-13-delegate-source-load-fixed-result.md) (Chinese).

On2026-10-13, separately authorized normal Codex activation switched to local source and reinstalled it. Four skills/61 files match, with SessionStart only. Claude2.1.296 actually loads four source commands in place from existing user configuration, with no Claude installation/settings changes. Installed preflight functions verified existing CLI/claude.ai authentication and cleanup with networking further denied. SRT still needs an explicit per-invocation temporary path; existing-session UI and model/quota remain unverified. The [batch evidence](../verification/2026-10-13-delegate-local-activation-result.md) (Chinese) does not close full Task2/6/8 acceptance.
