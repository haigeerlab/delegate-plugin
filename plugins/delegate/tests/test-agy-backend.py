#!/usr/bin/env python3
"""Offline regression suite for --backend agy (review, run, doctor, auto-selection, defaults)."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / 'plugins/delegate/scripts'
sys.path.insert(0, str(SCRIPTS))

import delegate_defaults
import delegate_model


STUB_AGY = r'''#!/usr/bin/env python3
import json
import os
import sys
import time
from pathlib import Path

args = sys.argv[1:]
log_path = os.environ.get('AGY_STUB_LOG')
stdin_data = '' if args in (['--version'], ['--help']) else sys.stdin.read()
if log_path:
    entry = {'args': args, 'stdin': stdin_data, 'depth': os.environ.get('DELEGATE_REVIEW_DEPTH')}
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')

if args == ['--version']:
    if os.environ.get('AGY_STUB_BAD_VERSION') == '1':
        sys.stderr.write('broken binary\n')
        sys.exit(2)
    print('1.5.25')
    sys.exit(0)

if args == ['--help']:
    if os.environ.get('AGY_STUB_MISSING_FLAGS') == '1':
        print('Usage: agy [--output-format]')
    else:
        print('Usage: agy --output-format --json-schema --mode --sandbox --conversation -r --model --effort')
    sys.exit(0)

if os.environ.get('AGY_STUB_SLEEP'):
    if '【收尾】' in stdin_data:
        if os.environ.get('AGY_STUB_FAIL_WRAPUP') == '1':
            sys.exit(1)
        payload = {
            'conversation_id': '11111111-2222-3333-4444-555555555555',
            'status': 'SUCCESS',
            'response': 'TIME_UP: 写完收尾汇报。',
            'usage': {'input_tokens': 12, 'output_tokens': 8, 'thinking_tokens': 0, 'cache_read_tokens': 0, 'total_tokens': 20},
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        sys.exit(0)
    time.sleep(float(os.environ['AGY_STUB_SLEEP']))
    sys.exit(0)

if '--mode' in args and args[args.index('--mode') + 1] == 'auto' and os.environ.get('AGY_STUB_TOUCH_FILE'):
    Path(os.environ['AGY_STUB_TOUCH_FILE']).write_text('edited by agy\n', encoding='utf-8')

if '--json-schema' in args:
    mode = os.environ.get('AGY_STUB_REVIEW_MODE', 'ok')
    if mode == 'turn_failed':
        print(json.dumps({'conversation_id': '22222222-3333-4444-5555-666666666666', 'status': 'FAILED', 'response': 'oops'}, indent=2))
        sys.exit(0)
    if mode == 'bad_json':
        print('not json')
        sys.exit(0)
    structured = {
        'schema_version': 1,
        'reviewed': json.loads(os.environ.get('AGY_STUB_REVIEWED', '["src/a.py"]')),
        'unreviewed': [],
        'findings': json.loads(os.environ.get('AGY_STUB_FINDINGS', '[]')),
    }
    payload = {
        'conversation_id': '22222222-3333-4444-5555-666666666666',
        'status': 'SUCCESS',
        'response': json.dumps(structured) if mode == 'response_only' else 'review done',
        'usage': {'input_tokens': 100, 'output_tokens': 25, 'thinking_tokens': 10, 'cache_read_tokens': 40, 'total_tokens': 175},
    }
    if mode != 'response_only':
        payload['structured_output'] = structured
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    sys.exit(0)

conv_id = '11111111-2222-3333-4444-555555555555'
if '-r' in args:
    conv_id = args[args.index('-r') + 1]

if '【用户答复】' in stdin_data:
    resp = os.environ.get('AGY_STUB_RESUME_RESP', 'DONE: resumed task finished.')
elif '【下一个任务】' in stdin_data:
    resp = os.environ.get('AGY_STUB_CONTINUE_RESP', 'DONE: continued task finished.')
else:
    resp = os.environ.get('AGY_STUB_RUN_RESP', 'DONE: initial task finished.')

usage = {'input_tokens': 50, 'output_tokens': 20, 'thinking_tokens': 5, 'cache_read_tokens': 15, 'total_tokens': 90}
print(json.dumps({
    'conversation_id': conv_id,
    'status': 'SUCCESS',
    'response': resp,
    'usage': usage,
}, ensure_ascii=False, indent=2))
'''


class _FixtureBase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='delegate-agy-backend.')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')
        (self.repo / 'src').mkdir()
        (self.repo / 'src/a.py').write_text('def ok():\n    return 1\n', encoding='utf-8')
        (self.repo / 'design.md').write_text('# Design\n', encoding='utf-8')
        self.git('add', 'src/a.py', 'design.md')
        self.git('commit', '-qm', 'init')

        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.agy_bin = self.bin / 'agy'
        self.agy_bin.write_text(STUB_AGY, encoding='utf-8')
        self.agy_bin.chmod(0o755)
        self.log_file = self.root / 'agy-calls.jsonl'
        self.tmpdir = self.root / 'tmp'
        self.tmpdir.mkdir()
        self.env = {
            'PATH': str(self.bin) + ':' + str(Path(sys.executable).parent) + ':/usr/bin:/bin',
            'HOME': str(self.root),
            'TMPDIR': str(self.tmpdir),
            'XDG_CONFIG_HOME': str(self.root / 'config'),
            'DELEGATE_AGY_BIN': str(self.agy_bin),
            'AGY_STUB_LOG': str(self.log_file),
            'PYTHONDONTWRITEBYTECODE': '1',
        }

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True, capture_output=True, text=True)

    def run_cli(self, *args, env_extra=None):
        env = dict(self.env)
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            ['/bin/bash', str(SCRIPTS / 'delegate-exec.sh'), *args],
            cwd=self.repo, env=env, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL,
        )

    def calls(self):
        if not self.log_file.exists():
            return []
        return [json.loads(line) for line in self.log_file.read_text(encoding='utf-8').splitlines() if line.strip()]

    def non_probe_calls(self):
        return [c for c in self.calls() if c['args'] not in (['--version'], ['--help'])]


class PreflightAndDoctorTests(_FixtureBase):
    def test_invalid_delegate_agy_bin_stops_before_invocation(self):
        cases = [
            ('relative/agy', 'agy_cli_invalid'),
            (str(self.root / 'missing-agy'), 'agy_cli_invalid'),
        ]
        non_exec = self.root / 'non-exec'
        non_exec.write_text('#!/bin/sh\n', encoding='utf-8')
        non_exec.chmod(0o644)
        cases.append((str(non_exec), 'agy_cli_invalid'))

        for value, code in cases:
            with self.subTest(value=value):
                res = self.run_cli('review', '--backend', 'agy', '--paths', 'src/a.py',
                                   env_extra={'DELEGATE_AGY_BIN': value})
                self.assertEqual(res.returncode, 127, res.stderr)
                report = json.loads(res.stdout)
                self.assertEqual(report['execution_status'], 'conditions_missing')
                self.assertEqual(report['diagnostics'], ['agy_preflight_failed', code])
                self.assertFalse(report['backend_started'])

        run_res = self.run_cli('run', '--backend', 'agy', 'check',
                               env_extra={'DELEGATE_AGY_BIN': str(self.root / 'missing-agy')})
        self.assertEqual(run_res.returncode, 127)
        self.assertIn('DELEGATE_AGY_BIN', run_res.stderr)

    def test_version_and_flag_probes_report_fixed_codes(self):
        bad_ver = self.run_cli('review', '--backend', 'agy', '--paths', 'src/a.py',
                               env_extra={'AGY_STUB_BAD_VERSION': '1'})
        self.assertEqual(bad_ver.returncode, 127)
        self.assertEqual(json.loads(bad_ver.stdout)['diagnostics'], ['agy_preflight_failed', 'agy_version_probe_failed'])

        bad_flags = self.run_cli('review', '--backend', 'agy', '--paths', 'src/a.py',
                                 env_extra={'AGY_STUB_MISSING_FLAGS': '1'})
        self.assertEqual(bad_flags.returncode, 127)
        self.assertEqual(json.loads(bad_flags.stdout)['diagnostics'], ['agy_preflight_failed', 'agy_flags_unsupported'])

    def test_doctor_backend_agy_passes_and_invalid_config_exits_1(self):
        ok = self.run_cli('doctor', '--backend', 'agy')
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn('backend=agy', ok.stdout)
        self.assertIn('本机 CLI 与参数预检通过：AGY 基础条件可用（1.5.25', ok.stdout)

        cfg = self.root / 'config/delegate/config.json'
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text('{"schema": "delegate.config/v1", "defaults": {"agy": {"effort": "minimal"}}}', encoding='utf-8')
        bad = self.run_cli('doctor', '--backend', 'agy')
        self.assertEqual(bad.returncode, 1, bad.stderr)
        self.assertIn('invalid_effort at defaults.agy.effort', bad.stdout)


class AgyReviewTests(_FixtureBase):
    def test_read_only_review_flags_usage_and_cleanup(self):
        res = self.run_cli('review', '--backend', 'agy', '--model', 'gemini-4-carbon-low',
                           '--effort', 'max', '--paths', 'src/a.py', 'check module')
        self.assertEqual(res.returncode, 0, res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report['backend'], 'agy')
        self.assertEqual(report['execution_status'], 'completed')
        self.assertEqual(report['review_outcome'], 'no_findings_in_scope')
        self.assertEqual(report['cleanup'], 'confirmed')
        self.assertEqual(report['cleanup_scope'], 'agy_process_group')
        self.assertEqual(report['requested_model'], 'gemini-4-carbon-low')
        self.assertEqual(report['model_source'], 'explicit')
        self.assertEqual(report['usage'], {
            'input_tokens': 100,
            'output_tokens': 25,
            'cached_input_tokens': 40,
            'reasoning_output_tokens': 10,
        })
        invocations = self.non_probe_calls()
        self.assertEqual(len(invocations), 1)
        argv = invocations[0]['args']
        self.assertIn('--mode', argv)
        self.assertEqual(argv[argv.index('--mode') + 1], 'plan')
        self.assertIn('--sandbox', argv)
        self.assertNotIn('--disable-slash-commands', argv)
        self.assertEqual(argv[argv.index('--model') + 1], 'gemini-4-carbon-low')
        self.assertEqual(argv[argv.index('--effort') + 1], 'max')
        self.assertEqual(invocations[0]['depth'], '1')
        self.assertIn('src/a.py', invocations[0]['stdin'])

    def test_response_json_fallback_turn_failure_and_invalid_output(self):
        fallback = self.run_cli('review', '--backend', 'agy', '--paths', 'src/a.py',
                                env_extra={'AGY_STUB_REVIEW_MODE': 'response_only'})
        self.assertEqual(fallback.returncode, 0, fallback.stderr)
        self.assertEqual(json.loads(fallback.stdout)['review_outcome'], 'no_findings_in_scope')

        turn_fail = self.run_cli('review', '--backend', 'agy', '--paths', 'src/a.py',
                                 env_extra={'AGY_STUB_REVIEW_MODE': 'turn_failed'})
        self.assertNotEqual(turn_fail.returncode, 0)
        fail_report = json.loads(turn_fail.stdout)
        self.assertEqual(fail_report['execution_status'], 'failed')
        self.assertIn('agy_turn_failed', fail_report['diagnostics'])

        bad_json = self.run_cli('review', '--backend', 'agy', '--paths', 'src/a.py',
                                env_extra={'AGY_STUB_REVIEW_MODE': 'bad_json'})
        self.assertNotEqual(bad_json.returncode, 0)
        self.assertIn('agy_result_invalid', json.loads(bad_json.stdout)['diagnostics'])

    def test_dry_run_and_1mib_cap_and_previous_report_design_profile(self):
        dry = self.run_cli('review', '--backend', 'agy', '--dry-run', '--paths', 'src/a.py', 'check')
        self.assertEqual(dry.returncode, 0, dry.stderr)
        info = json.loads(dry.stdout)
        self.assertEqual(info['backend'], 'agy')
        self.assertEqual(info['input_transport'], 'inline_files')
        self.assertIn('prompt_bytes', info)
        self.assertIn('max_prompt_bytes', info)
        self.assertEqual(self.non_probe_calls(), [])

        first = self.run_cli('review', '--backend', 'agy', '--profile', 'design', '--paths', 'design.md', '--spec', 'src/a.py',
                             env_extra={'AGY_STUB_REVIEWED': json.dumps(['design.md', 'src/a.py'])})
        self.assertEqual(first.returncode, 0, first.stderr)
        prev = self.root / 'prev.json'
        prev.write_text(first.stdout, encoding='utf-8')
        second = self.run_cli('review', '--backend', 'agy', '--profile', 'design',
                              '--paths', 'design.md', '--spec', 'src/a.py', '--previous-report', str(prev),
                              env_extra={'AGY_STUB_REVIEWED': json.dumps(['design.md', 'src/a.py'])})
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(json.loads(second.stdout)['criteria'], 'design-v1')

        for idx in range(3):
            p = self.repo / ('src/big%d.py' % idx)
            p.write_text('x' * 400000, encoding='utf-8')
            self.git('add', str(p.relative_to(self.repo)))
        self.git('commit', '-qm', 'add large files')
        capped = self.run_cli('review', '--backend', 'agy', '--paths', 'src/big0.py', '--paths', 'src/big1.py', '--paths', 'src/big2.py')
        self.assertEqual(capped.returncode, 127, capped.stderr)
        self.assertEqual(json.loads(capped.stdout)['diagnostics'], ['agy_inline_input_limit'])

    def test_three_vendor_auto_selection_uses_agy_for_cross_vendor_and_fallback(self):
        # Author is codex, claude-code missing -> selects agy (cross_vendor, google)
        cross = self.run_cli(
            'review', '--backend', 'auto', '--author-host', 'codex', '--paths', 'src/a.py',
            env_extra={'DELEGATE_FIXTURE_REVIEWERS': json.dumps({
                'codex': None, 'claude-code': 'claude_cli_missing', 'agy': None,
            })},
        )
        self.assertEqual(cross.returncode, 0, cross.stderr)
        cross_report = json.loads(cross.stdout)
        self.assertEqual(cross_report['backend'], 'agy')
        self.assertEqual(cross_report['reviewer'], {
            'vendor': 'google', 'backend': 'agy', 'same_vendor': False, 'selection': 'cross_vendor',
        })

    def test_review_decisions_file_forwards_prompt_and_provenance(self):
        import hashlib
        from review_context import DECISIONS_INSTRUCTION
        decisions_path = self.root / 'decisions.json'
        raw = json.dumps({
            'schema_version': 1,
            'decisions': [{'topic': 'AGY-SETTLED-TOPIC', 'decision': 'deferred', 'reason': 'Out of v1 scope.'}],
        }).encode('utf-8')
        decisions_path.write_bytes(raw)
        sha = hashlib.sha256(raw).hexdigest()

        res = self.run_cli('review', '--backend', 'agy', '--paths', 'src/a.py', '--decisions-file', str(decisions_path), 'check')
        self.assertEqual(res.returncode, 0, res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report['decisions'], {'sha256': sha, 'count': 1})
        invocations = self.non_probe_calls()
        self.assertEqual(len(invocations), 1)
        prompt = invocations[0]['stdin']
        self.assertIn(DECISIONS_INSTRUCTION, prompt)
        self.assertIn('AGY-SETTLED-TOPIC', prompt)
        self.assertNotIn(sha, prompt)

        # Author is agy, both codex and claude-code unavailable -> same_vendor_fallback to agy
        same = self.run_cli(
            'review', '--backend', 'auto', '--author-host', 'agy', '--paths', 'src/a.py',
            env_extra={'DELEGATE_FIXTURE_REVIEWERS': json.dumps({
                'codex': 'codex_cli_missing', 'claude-code': 'claude_cli_missing', 'agy': None,
            })},
        )
        self.assertEqual(same.returncode, 0, same.stderr)
        same_report = json.loads(same.stdout)
        self.assertEqual(same_report['backend'], 'agy')
        self.assertEqual(same_report['reviewer']['selection'], 'same_vendor_fallback')
        self.assertTrue(same_report['reviewer']['same_vendor'])


class AgyRunTests(_FixtureBase):
    def _run_dir(self):
        return self.tmpdir / 'delegate'

    def _latest_result(self):
        files = sorted(self._run_dir().glob('*.result.json'))
        self.assertTrue(files)
        return json.loads(files[-1].read_text(encoding='utf-8'))

    def test_read_only_run_and_result_json(self):
        res = self.run_cli('run', '--backend', 'agy', '--model', 'gemini-4-carbon-low', '--effort', 'high',
                           '--strict', 'inspect repo')
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn('DONE: initial task finished.', res.stdout)
        self.assertIn('---', res.stdout)
        self.assertIn('用量：本次输入 50（缓存 15）/ 输出 20；整个会话输入 50', res.stdout)
        calls = self.non_probe_calls()
        self.assertEqual(len(calls), 1)
        argv = calls[0]['args']
        self.assertEqual(argv[argv.index('--mode') + 1], 'plan')
        self.assertIn('--sandbox', argv)
        self.assertNotIn('--disable-slash-commands', argv)
        self.assertIn('--output-format', argv)

        result_json = self._latest_result()
        self.assertEqual(result_json['backend'], 'agy')
        self.assertFalse(result_json['write'])
        self.assertEqual(result_json['status'], 'done')
        self.assertEqual(result_json['usage']['run']['inputTokens'], 50)
        self.assertEqual(result_json['usage']['run']['outputTokens'], 20)
        self.assertEqual(result_json['usage']['run']['cachedInputTokens'], 15)
        self.assertEqual(result_json['usage']['run']['reasoningOutputTokens'], 5)
        self.assertIsNone(result_json['resumeCommand'])
        self.assertNotIn('接管会话：', res.stdout)

    def test_write_mode_authorized_by_rules_file(self):
        auth = self.root / 'auth.txt'
        auth.write_text('approved write test', encoding='utf-8')
        rules = self.root / 'rules.md'
        rules.write_text('ALWAYS_INCLUDE_THIS_RULE', encoding='utf-8')
        touched = self.repo / 'created.txt'

        res = self.run_cli(
            'run', '--backend', 'agy', '--write', '--authorized-by', str(auth),
            '--rules-file', str(rules), 'create file',
            env_extra={'AGY_STUB_TOUCH_FILE': str(touched)},
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(touched.exists())
        self.assertIn('git 验收', res.stdout)
        self.assertIn('created.txt', res.stdout)
        self.assertIn('写入授权：文件', res.stdout)

        inv = self.non_probe_calls()[0]
        self.assertEqual(inv['args'][inv['args'].index('--mode') + 1], 'auto')
        self.assertIn('--sandbox', inv['args'])
        self.assertIn('ALWAYS_INCLUDE_THIS_RULE', inv['stdin'])
        self.assertEqual(self._latest_result()['write'], True)
        self.assertIsNone(self._latest_result()['resumeCommand'])
        self.assertNotIn('接管会话：', res.stdout)

    def test_resumable_resume_continue_chain_and_cross_backend_rejection(self):
        r1 = self.run_cli(
            'run', '--backend', 'agy', '--resumable', 'step one',
            env_extra={'AGY_STUB_RUN_RESP': 'NEED_USER: choose option A or B'},
        )
        self.assertEqual(r1.returncode, 0, r1.stderr)
        res1 = self._latest_result()
        self.assertEqual(res1['status'], 'needs-input')
        self.assertEqual(res1['sessionId'], '11111111-2222-3333-4444-555555555555')
        self.assertTrue(res1['resumable'])
        self.assertEqual(res1['resumeCommand'], 'agy --conversation 11111111-2222-3333-4444-555555555555')
        self.assertIn('接管会话：agy --conversation 11111111-2222-3333-4444-555555555555', r1.stdout.splitlines())
        id1 = res1['runId']

        # Resume by agy
        r2 = self.run_cli('run', '--backend', 'agy', '--resume', id1, 'choose A')
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertIn('DONE: resumed task finished.', r2.stdout)
        res2 = self._latest_result()
        self.assertEqual(res2['status'], 'done')
        self.assertEqual(res2['sessionId'], '11111111-2222-3333-4444-555555555555')
        self.assertEqual(res2['resumeCommand'], 'agy --conversation 11111111-2222-3333-4444-555555555555')
        self.assertIn('接管会话：agy --conversation 11111111-2222-3333-4444-555555555555', r2.stdout.splitlines())
        self.assertIn('整个会话输入 100', r2.stdout)
        self.assertEqual(res2['usage']['session']['inputTokens'], 100)
        id2 = res2['runId']
        call2 = self.non_probe_calls()[-1]
        self.assertEqual(call2['args'][call2['args'].index('-r') + 1], '11111111-2222-3333-4444-555555555555')

        # Continue from done run
        r3 = self.run_cli('run', '--backend', 'agy', '--continue', id2, 'step three')
        self.assertEqual(r3.returncode, 0, r3.stderr)
        self.assertIn('DONE: continued task finished.', r3.stdout)
        res3 = self._latest_result()
        self.assertEqual(res3['sessionId'], '11111111-2222-3333-4444-555555555555')
        self.assertEqual(res3['resumeCommand'], 'agy --conversation 11111111-2222-3333-4444-555555555555')
        self.assertIn('接管会话：agy --conversation 11111111-2222-3333-4444-555555555555', r3.stdout.splitlines())
        self.assertEqual(res3['usage']['session']['inputTokens'], 150)
        self.assertIn('整个会话输入 150', r3.stdout)

        # Cross-backend resume rejection (codex trying to resume agy runId)
        wrong_backend = self.run_cli('run', '--backend', 'codex', '--resume', id1, 'bad')
        self.assertNotEqual(wrong_backend.returncode, 0)
        self.assertIn('backend mismatch', wrong_backend.stderr)

    def test_timeout_triggers_wrapup_and_fallback(self):
        # Create resumable runs first so timeout wrapup has a known conversation session ID
        seed1 = self.run_cli(
            'run', '--backend', 'agy', '--resumable', 'seed task 1',
            env_extra={'AGY_STUB_RUN_RESP': 'NEED_USER: confirm next step 1'},
        )
        self.assertEqual(seed1.returncode, 0, seed1.stderr)
        seed1_id = self._latest_result()['runId']

        # Wrapup succeeds (12s total -> 10s main, 2s wrapup)
        wrap = self.run_cli(
            'run', '--backend', 'agy', '--resume', seed1_id, 'slow task',
            env_extra={'DELEGATE_TIMEOUT_SECONDS': '12', 'AGY_STUB_SLEEP': '15'},
        )
        self.assertEqual(wrap.returncode, 124, wrap.stderr)
        self.assertIn('TIME_UP: 写完收尾汇报。', wrap.stdout)
        self.assertIn('收尾：收尾轮', wrap.stdout)
        wrap_res = self._latest_result()
        self.assertEqual(wrap_res['status'], 'timeout')
        self.assertIsNone(wrap_res['resumeCommand'])
        self.assertNotIn('接管会话：', wrap.stdout)

        # Active TIME_UP on resumable run preserves conversation sessionId
        active = self.run_cli(
            'run', '--backend', 'agy', '--resumable', 'active time up',
            env_extra={'AGY_STUB_RUN_RESP': 'TIME_UP: 主动停汇报'},
        )
        self.assertEqual(active.returncode, 124, active.stderr)
        active_res = self._latest_result()
        self.assertEqual(active_res['status'], 'timeout')
        self.assertEqual(active_res['resumeCommand'], 'agy --conversation 11111111-2222-3333-4444-555555555555')
        self.assertIn('接管会话：agy --conversation 11111111-2222-3333-4444-555555555555', active.stdout.splitlines())

        seed2 = self.run_cli(
            'run', '--backend', 'agy', '--resumable', 'seed task 2',
            env_extra={'AGY_STUB_RUN_RESP': 'NEED_USER: confirm next step 2'},
        )
        self.assertEqual(seed2.returncode, 0, seed2.stderr)
        seed2_id = self._latest_result()['runId']

        # Wrapup fails -> local fallback
        fb = self.run_cli(
            'run', '--backend', 'agy', '--resume', seed2_id, 'slow task',
            env_extra={'DELEGATE_TIMEOUT_SECONDS': '12', 'AGY_STUB_SLEEP': '15', 'AGY_STUB_FAIL_WRAPUP': '1'},
        )
        self.assertEqual(fb.returncode, 124, fb.stderr)
        self.assertIn('delegate: 已中止，未取得进度说明', fb.stdout)
        self.assertIn('收尾：兜底', fb.stdout)
        self.assertIsNone(self._latest_result()['resumeCommand'])
        self.assertNotIn('接管会话：', fb.stdout)


class ModelAndDefaultsTests(unittest.TestCase):
    def test_model_family_checks(self):
        self.assertIsNone(delegate_model.model_error('agy', 'gemini-4-carbon-low'))
        self.assertIsNone(delegate_model.model_error('agy', 'google.gemini-2.5-pro'))
        self.assertEqual(delegate_model.model_error('agy', 'gpt-5.4'), '--model belongs to the other backend')
        self.assertEqual(delegate_model.model_error('agy', 'opusplan'), 'agy does not support automatic model-switching modes')
        self.assertEqual(delegate_model.model_error('codex', 'gemini-4-carbon-high'), '--model belongs to the other backend')
        self.assertEqual(delegate_model.model_error('claude-code', 'gemini-4-carbon-high'), '--model belongs to the other backend')

    def test_agy_effort_allows_max_and_rejects_minimal(self):
        self.assertEqual(delegate_defaults.AGY_EFFORTS, ('low', 'medium', 'high', 'xhigh', 'max'))
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / 'config.json'
            cfg.write_text(json.dumps({
                'schema': 'delegate.config/v1',
                'defaults': {'agy': {'model': 'gemini-4-carbon-high', 'effort': 'max'}},
            }), encoding='utf-8')
            loaded = delegate_defaults.load(cfg)
            self.assertEqual(loaded, {'agy': {'model': 'gemini-4-carbon-high', 'effort': 'max'}})
            cfg.write_text(json.dumps({
                'schema': 'delegate.config/v1',
                'defaults': {'agy': {'effort': 'minimal'}},
            }), encoding='utf-8')
            with self.assertRaises(delegate_defaults.ConfigError) as ctx:
                delegate_defaults.load(cfg)
            self.assertEqual((ctx.exception.code, ctx.exception.key), ('invalid_effort', 'defaults.agy.effort'))


if __name__ == '__main__':
    unittest.main()
