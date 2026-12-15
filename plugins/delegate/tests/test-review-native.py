#!/usr/bin/env python3
"""Offline native routing, CLI boundary and process-group cleanup contracts."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import delegate_backend
import review_native
from review_native import BoundaryError

AUTHENTICATION_VARIABLES = (
    'CLAUDE_CONFIG_DIR', 'ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN',
    'CLAUDE_CODE_OAUTH_TOKEN', 'CLAUDE_CODE_USE_BEDROCK', 'CLAUDE_CODE_USE_VERTEX',
    'CLAUDE_CODE_USE_FOUNDRY', 'ANTHROPIC_BASE_URL', 'DELEGATE_CLAUDE_GUEST_CONFIG',
)


class NativeContracts(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.context = {
            'repository': str(self.repo),
            'files': {'src/a.py': b'fixture\n'},
            'file_sha256': {'src/a.py': hashlib.sha256(b'fixture\n').hexdigest()},
            'allowed_tools': ['Read'], 'scope': {}, 'baseline': {}, 'diff_sha256': None, 'unreviewed': [],
        }
        self.args = SimpleNamespace(model='sonnet', task='fixture', max_turns=12, max_budget_usd=None)

    def test_public_claude_branch_selects_native_without_loading_guest(self):
        expected = ({
            'execution_status': 'failed', 'backend': 'claude-code', 'diagnostics': [],
            'backend_started': True, 'reviewed': [],
            'unreviewed': [{'path': 'src/a.py', 'reason': 'fixture_failed'}],
        }, 1)
        with patch('review_context.capture', return_value=self.context), \
                patch('review_native.native_review', return_value=expected) as native, \
                patch('review_execution.save_artifacts', return_value={'report': 'fixture'}), \
                patch('review_result.render', return_value='fixture\n'):
            code = delegate_backend.main([
                '--backend', 'claude-code', '--review-context', 'fixture.json', 'fixture',
            ])
        self.assertEqual(code, 1)
        native.assert_called_once()

    def test_missing_native_runtime_never_executes_or_switches_backend(self):
        with patch.object(review_native, 'NativeRunner', side_effect=BoundaryError('claude_cli_missing')):
            report, code = review_native.native_review(self.args, self.context)
        self.assertEqual(code, 127)
        self.assertEqual(report['backend'], 'claude-code')
        self.assertFalse(report['backend_started'])
        self.assertEqual(report['execution_status'], 'conditions_missing')
        self.assertEqual(report['diagnostics'], ['claude_cli_missing'])

    def test_runtime_cancellation_is_not_authentication_or_empty_success(self):
        with patch.object(review_native, 'NativeRunner', side_effect=BoundaryError('runtime_cancelled')):
            report, code = review_native.native_review(self.args, self.context)
        self.assertEqual((code, report['execution_status'], report['review_outcome']),
                         (130, 'cancelled', 'inconclusive'))

    def test_runtime_cleanup_unknown_is_preserved(self):
        with patch.object(review_native, 'NativeRunner', side_effect=BoundaryError('runtime_cleanup_unverified')):
            report, code = review_native.native_review(self.args, self.context)
        self.assertEqual(report['cleanup'], 'unverified')
        self.assertNotEqual(code, 0)
        retained = Path(report['retained_control'])
        self.assertTrue(retained.is_dir())
        import shutil
        self.addCleanup(shutil.rmtree, retained)

    def test_native_runner_injects_block_reads_and_runs_in_snapshot_dir(self):
        bin_dir = self.root / 'bin'
        bin_dir.mkdir()
        fake_claude = bin_dir / 'claude'
        capture_file = self.root / 'invoked.json'
        fake_claude.write_text(
            f"#!{sys.executable} -B\n"
            "import json, os, sys\n"
            f"out = {repr(str(capture_file))}\n"
            "with open(out, 'w', encoding='utf-8') as fh:\n"
            "    json.dump({'cwd': os.getcwd(), 'argv': sys.argv[1:], 'stdin': sys.stdin.read()}, fh)\n"
            "print(json.dumps({'ok': True}))\n",
            encoding='utf-8',
        )
        fake_claude.chmod(0o755)
        run_root = self.root / 'run_dir'
        run_root.mkdir(mode=0o700)
        clean_env = {name: '' for name in AUTHENTICATION_VARIABLES}
        clean_env['DELEGATE_CLAUDE_BIN'] = str(fake_claude)
        with patch.dict('os.environ', clean_env):
            runner = review_native.NativeRunner(run_root, self.context)
            res = runner.invoke([
                str(runner.claude), '-p', '--settings', json.dumps({'disableAllHooks': True}),
            ], deadline=5, stdin=b'hello prompt')
        self.assertEqual(res['execution_status'], 'completed')
        self.assertEqual(res['cleanup'], 'confirmed')
        self.assertEqual(res['execution_environment'], 'native')
        recorded = json.loads(capture_file.read_text(encoding='utf-8'))
        self.assertEqual(Path(recorded['cwd']).resolve(), runner.snapshot.resolve())
        self.assertEqual(recorded['stdin'], 'hello prompt')
        settings_val = json.loads(recorded['argv'][recorded['argv'].index('--settings') + 1])
        self.assertTrue(settings_val['permissions']['blockReadsOutsideWorkingDirectories'])
        self.assertTrue((runner.snapshot / 'data' / 'src' / 'a.py').is_file())

    def test_native_runner_reaps_timed_out_child_process_group(self):
        bin_dir = self.root / 'bin'
        bin_dir.mkdir()
        fake_claude = bin_dir / 'claude'
        fake_claude.write_text(
            f"#!{sys.executable} -B\nimport time\ntime.sleep(30)\n",
            encoding='utf-8',
        )
        fake_claude.chmod(0o755)
        run_root = self.root / 'timeout_dir'
        run_root.mkdir(mode=0o700)
        clean_env = {name: '' for name in AUTHENTICATION_VARIABLES}
        clean_env['DELEGATE_CLAUDE_BIN'] = str(fake_claude)
        with patch.dict('os.environ', clean_env):
            runner = review_native.NativeRunner(run_root, self.context)
            res = runner.invoke([str(runner.claude)], deadline=-4)
        self.assertEqual(res['execution_status'], 'timed_out')
        self.assertEqual(res['cleanup'], 'confirmed')


class DesktopBaseUrl(unittest.TestCase):
    """Claude Desktop injects the official endpoint into every Code session."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.context = {
            'repository': str(self.root), 'files': {'src/a.py': b'fixture\n'},
            'allowed_tools': ['Read'], 'scope': {}, 'baseline': {}, 'diff_sha256': None,
            'file_sha256': {}, 'unreviewed': [],
        }
        self.args = SimpleNamespace(model='sonnet', task='fixture', max_turns=12, max_budget_usd=None)

    def environment(self, base_url, extra=None):
        values = {name: '' for name in AUTHENTICATION_VARIABLES}
        values.update({'ANTHROPIC_BASE_URL': base_url, 'CLAUDE_CODE_ENTRYPOINT': 'claude-desktop',
                       'DELEGATE_REVIEW_DEPTH': '0'}, **(extra or {}))
        return patch.dict('os.environ', values)

    def review(self, base_url, extra=None):
        with self.environment(base_url, extra), \
                patch.object(review_native, 'executable', side_effect=BoundaryError('claude_cli_missing')):
            report, _ = review_native.native_review(self.args, self.context)
        return report['diagnostics']

    def doctor(self, base_url):
        import review_doctor
        output = io.StringIO()
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)
        with self.environment(base_url), \
                patch('sys.argv', ['review_doctor.py', '--backend', 'claude-code']), \
                patch.object(review_native, 'executable', side_effect=BoundaryError('claude_cli_missing')), \
                contextlib.redirect_stdout(output):
            review_doctor.main()
        return output.getvalue()

    def test_desktop_official_base_url_passes_review_authentication_check(self):
        self.assertEqual(self.review('https://api.anthropic.com'), ['claude_cli_missing'])

    def test_desktop_official_base_url_passes_doctor_authentication_check(self):
        output = self.doctor('https://api.anthropic.com')
        self.assertIn('条件不足：claude_cli_missing', output)
        self.assertNotIn('native_authentication_environment_unverified', output)

    def test_official_base_url_variants_pass(self):
        for value in ('https://api.anthropic.com', 'https://api.anthropic.com/',
                      'HTTPS://API.Anthropic.COM', 'https://api.anthropic.com:443/'):
            with self.subTest(value=value):
                self.assertEqual(self.review(value), ['claude_cli_missing'])

    def test_other_base_urls_stay_refused(self):
        for value in ('https://proxy.example.com', 'http://api.anthropic.com',
                      'https://api.anthropic.com.evil.example', 'https://evil.api.anthropic.com',
                      'https://api.anthropic.com./', 'https://api.anthropic.com/v1',
                      'https://api.anthropic.com//', 'https://api.anthropic.com:8443',
                      'https://api.anthropic.com:abc', 'https://user@api.anthropic.com',
                      'https://api.anthropic.com@evil.example', 'https://api.anthropic.com?',
                      'https://api.anthropic.com/?x=1', 'https://api.anthropic.com#',
                      ' https://api.anthropic.com', 'https://api.anthropic.com\n',
                      'api.anthropic.com', 'https://api.anthropic.com\\@evil.example'):
            with self.subTest(value=value):
                self.assertEqual(self.review(value), ['native_authentication_environment_unverified'])
                self.assertIn('条件不足：native_authentication_environment_unverified',
                              self.doctor(value))

    def test_other_authentication_variables_still_refused_with_official_base_url(self):
        for name in AUTHENTICATION_VARIABLES[:7]:
            with self.subTest(name=name):
                self.assertEqual(self.review('https://api.anthropic.com', {name: 'x'}),
                                 ['native_authentication_environment_unverified'])

    def test_reviewers_text_and_json_do_not_include_login_refresh_note(self):
        import review_doctor
        expected = {'schema': 'delegate.reviewers/v1', 'reviewers': [
            {'backend': 'codex', 'vendor': 'openai', 'available': True, 'diagnostic': None},
            {'backend': 'claude-code', 'vendor': 'anthropic', 'available': True, 'diagnostic': None},
            {'backend': 'agy', 'vendor': 'google', 'available': True, 'diagnostic': None}], 'hint': None}
        for json_output in (False, True):
            with self.subTest(json_output=json_output):
                output = io.StringIO()
                args = ['review_doctor.py', '--reviewers'] + (['--json'] if json_output else [])
                with patch('sys.argv', args), \
                        patch('reviewer_select.real_checks',
                              return_value={'codex': lambda: None, 'claude-code': lambda: None, 'agy': lambda: None}), \
                        patch.dict('os.environ', {'DELEGATE_REVIEW_DEPTH': '0'}), \
                        patch.object(review_doctor, 'preflight') as preflight, \
                        contextlib.redirect_stdout(output):
                    self.assertEqual(review_doctor.main(), 0)
                preflight.assert_not_called()
                self.assertNotIn('已登录只说明', output.getvalue())
                self.assertNotIn('claude_login_refresh_required', output.getvalue())
                self.assertNotIn('claude /login', output.getvalue())
                if json_output:
                    self.assertEqual(json.loads(output.getvalue()), expected)
                else:
                    self.assertEqual(output.getvalue(), 'delegate: 第二审查者（无模型检查，不发请求）\n'
                        'codex（openai）：可用\nclaude-code（anthropic）：可用\nagy（google）：可用\n'
                        '不阻止任何操作；模型、额度与真实审查未验证。\n')


if __name__ == '__main__':
    unittest.main()
