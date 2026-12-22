#!/usr/bin/env python3
"""User-facing commands using disposable repositories and fake executors."""
import importlib.util
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import unittest

TESTS = Path(__file__).resolve().parent
SCRIPTS = TESTS.parent / 'scripts'
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('routing_fixture', TESTS / 'test-review-backends.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


class ReviewCLITests(unittest.TestCase):
    setUp = fixture.BackendRoutingTests.setUp
    run_entry = fixture.BackendRoutingTests.run_entry
    recorded = fixture.BackendRoutingTests.recorded

    def test_run_preserves_codex_read_only_and_explicit_write(self):
        for options, sandbox in [((), 'read-only'), (('--write',), 'workspace-write')]:
            result = self.run_entry('run', *options, 'fixture task')
            self.assertEqual(result.returncode, 0, result.stderr)
            call = self.recorded()[-1]
            self.assertEqual(call[call.index('--sandbox') + 1], sandbox)
            self.assertIn('fixture answer', result.stdout)

    def test_run_rejects_claude_and_review_context_before_any_executor(self):
        for options in [('--backend', 'claude-code'), ('--review-context', 'private.json')]:
            result = self.run_entry('run', *options, 'fixture task')
            self.assertEqual(result.returncode, 64, result.stderr)
            self.assertEqual(self.recorded(), [])

    def test_command_help_is_model_free_and_describes_capability_difference(self):
        for command in [('run', '--help'), ('review', '--help'), ('--help',)]:
            result = self.run_entry(*command)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('claude-code', result.stdout)
            self.assertEqual(self.recorded(), [])

    def test_doctor_subcommand_forwards_to_model_free_doctor(self):
        # Without the subcommand "doctor" became a Codex task text (a paid run) or a misleading
        # "claude-code requires --review-context"; it must reach review_doctor.py instead.
        for options in [('--bogus',), ('--backend', 'claude-code', 'extra'), ('--reviewers', '--json', 'x')]:
            result = self.run_entry('doctor', *options)
            self.assertEqual(result.returncode, 64, result.stderr)
            self.assertIn('review_doctor.py [--backend codex|claude-code|agy] | --reviewers [--json]', result.stderr)
            self.assertNotIn('requires --review-context', result.stderr)
            self.assertEqual(self.recorded(), [])
        result = self.run_entry('--help')
        self.assertIn('delegate-exec.sh doctor [--backend codex|claude-code|agy]', result.stdout)

    def test_capabilities_are_used_for_backend_option_validation(self):
        from delegate_capabilities import BACKENDS
        from delegate_backend import ArgumentError, parse
        self.assertTrue(BACKENDS['codex']['run'])
        self.assertFalse(BACKENDS['claude-code']['run'])
        self.assertTrue(BACKENDS['agy']['run'])
        self.assertEqual(set(BACKENDS), {'codex', 'claude-code', 'agy'})
        for backend, options in [('codex', ('--max-turns', '2')),
                                 ('claude-code', ('--effort', 'high'))]:
            with self.assertRaises(ArgumentError):
                parse(['--backend', backend, '--review-context', 'context.json', *options, 'task'])

    def prepare_review(self):
        (self.repo / 'src').mkdir()
        for name, content in [('src/a.py', 'before\n'), ('src/excluded.py', 'excluded secret\n'),
                              ('SPEC.md', 'spec fixture\n'), ('PLAN.md', 'plan fixture\n')]:
            (self.repo / name).write_text(content)
        for argv in [('config', 'user.name', 'Fixture'), ('config', 'user.email', 'fixture@example.invalid'),
                     ('add', '.'), ('commit', '-qm', 'fixture baseline')]:
            self.git(*argv)
        self.old = self.git('rev-parse', 'HEAD').strip()
        (self.repo / 'src/a.py').write_text('after\n')
        self.git('add', '.'); self.git('commit', '-qm', 'fixture change')
        self.new = self.git('rev-parse', 'HEAD').strip()

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True,
                              text=True, capture_output=True).stdout

    def preview(self, *options):
        result = self.run_entry('review', *options, '--dry-run')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.recorded(), [])
        self.assertFalse((self.root / 'tmp').exists())
        value = json.loads(result.stdout)
        self.assertEqual(value['kind'], 'review_preview')
        self.assertFalse(value['backend_started'])
        self.assertNotIn('review_outcome', value)
        self.assertNotIn('after\\n', result.stdout)
        return value

    def test_paths_preview_fixed_head_context_exclusions_and_dirty_state(self):
        self.prepare_review()
        (self.repo / 'src/a.py').write_text('PRIVATE_UNSTAGED_BODY\n')
        before = (self.repo / '.git/index').read_bytes()
        value = self.preview('--backend', 'claude-code', '--paths', 'src', '--exclude', 'src/excluded.py',
                             '--spec', 'SPEC.md', '--plan', 'PLAN.md', '--criterion', 'check contract')
        self.assertEqual(value['backend'], 'claude-code')
        self.assertEqual(value['review_type'], 'paths')
        self.assertEqual(set(value['file_sha256']), {'src/a.py', 'SPEC.md', 'PLAN.md'})
        self.assertEqual(value['file_sha256']['src/a.py'], hashlib.sha256(b'after\n').hexdigest())
        self.assertTrue(value['repository_dirty']['unstaged'])
        self.assertFalse(value['uncommitted_changes']['unstaged'])
        self.assertEqual(value['allowed_tools'], ['Read'])
        self.assertEqual(value['acceptance_criteria'], ['check contract'])
        self.assertEqual(before, (self.repo / '.git/index').read_bytes())

    def test_fixed_diff_without_paths_derives_only_changed_files(self):
        self.prepare_review()
        value = self.preview('--base', self.old, '--head', 'HEAD')
        self.assertEqual(value['review_type'], 'diff')
        self.assertEqual(value['baseline']['to'], self.new)
        self.assertEqual(value['scope']['include'], ['src/a.py'])
        self.assertEqual(set(value['file_sha256']), {'src/a.py'})

    def test_both_backends_preview_ignores_outside_bracket_filenames(self):
        self.prepare_review()
        baseline = self.preview('--paths', 'src/a.py')
        (self.repo / 'outside/[id]').mkdir(parents=True)
        (self.repo / 'outside/[id]/tracked.py').write_text('outside secret\n')
        self.git('add', 'outside'); self.git('commit', '-qm', 'outside scope')
        (self.repo / 'outside/[id]/untracked.py').write_text('outside untracked secret\n')
        for backend in ('codex', 'claude-code'):
            with self.subTest(backend=backend):
                value = self.preview('--backend', backend, '--paths', 'src/a.py')
                self.assertEqual(value['file_sha256'], baseline['file_sha256'])
                self.assertEqual(value['scope'], baseline['scope'])
                self.assertTrue(value['repository_dirty']['untracked'])
                self.assertNotIn('outside', json.dumps(value))

    def test_working_diff_and_module_explicitly_include_uncommitted_versions(self):
        self.prepare_review()
        (self.repo / 'src/a.py').write_text('staged\n'); self.git('add', 'src/a.py')
        (self.repo / 'src/a.py').write_text('unstaged\n')
        (self.repo / 'src/new.py').write_text('untracked\n')
        for mode, expected in [('staged', b'staged\n'), ('unstaged', b'unstaged\n'), ('working-tree', b'unstaged\n')]:
            with self.subTest(mode=mode):
                value = self.preview('--changes', mode)
                self.assertEqual(value['file_sha256']['src/a.py'], hashlib.sha256(expected).hexdigest())
                self.assertNotIn('src/new.py', value['file_sha256'])
        value = self.preview('--paths', 'src', '--module', 'pricing', '--changes', 'working-tree',
                             '--include-untracked', '--exclude', 'src/excluded.py')
        self.assertEqual(value['review_type'], 'module')
        self.assertEqual(value['scope']['module'], 'pricing')
        self.assertIn('src/new.py', value['file_sha256'])

    def test_include_untracked_preview_omits_files_ignored_only_globally(self):
        self.prepare_review()
        (self.root / '.config/git').mkdir(parents=True)
        (self.root / '.config/git/ignore').write_text('**/.claude/settings.local.json\n')
        (self.repo / '.claude').mkdir()
        (self.repo / '.claude/settings.local.json').write_text('LOCAL_PERMISSION_ALLOWLIST\n')
        (self.repo / 'src/new.py').write_text('untracked\n')
        value = self.preview('--changes', 'working-tree', '--include-untracked')
        self.assertIn('src/new.py', value['file_sha256'])
        self.assertNotIn('.claude/settings.local.json', value['file_sha256'])
        self.assertNotIn('.claude/settings.local.json', json.dumps(value))

    def test_invalid_scope_combinations_never_start_executor(self):
        self.prepare_review()
        cases = [(), ('--head', 'HEAD'), ('--module', 'pricing'), ('--include-untracked', '--paths', 'src'),
                 ('--base', 'HEAD', '--changes', 'staged'), ('--paths', '.'), ('--paths', '../outside'),
                 ('--context', 'private.json', '--paths', 'src'), ('--paths', 'src', '--write'),
                 ('--paths', 'src', '--backend', 'codex', '--backend', 'claude-code'),
                 ('--base', '--help'), ('--paths', 'src', '--backend', 'claude-code', '--effort', 'high'),
                 ('--base', ''), ('--paths', 'src', '--module', ''), ('--paths', 'src', '--context', ''),
                 ('--paths', 'src', '--model', '')]
        for options in cases:
            with self.subTest(options=options):
                result = self.run_entry('review', *options, '--dry-run')
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.recorded(), [])

    def test_empty_diff_reports_conditions_missing_not_review_passed(self):
        self.prepare_review()
        result = self.run_entry('review', '--base', 'HEAD', '--dry-run')
        self.assertEqual(result.returncode, 127, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['execution_status'], 'conditions_missing')
        self.assertEqual(report['review_outcome'], 'inconclusive')
        self.assertFalse(report['backend_started'])
        self.assertEqual(self.recorded(), [])

    def test_advanced_context_preview_uses_same_capture_as_shortcuts(self):
        self.prepare_review()
        import review_context
        context = {'schema_version': 1, 'repository': str(self.repo), 'working_directory': str(self.repo),
                   'review_type': 'paths', 'scope': {'include': ['src/a.py'], 'exclude': []},
                   'baseline': {'mode': 'commits', 'from': 'HEAD', 'to': 'HEAD'}, 'context_files': [],
                   'acceptance_criteria': [], 'uncommitted_changes': {'staged': False, 'unstaged': False, 'untracked': False},
                   'allowed_tools': ['Read'], 'stop_conditions': sorted(review_context.STOPS)}
        path = self.root / 'review.json'; path.write_text(json.dumps(context))
        advanced = self.preview('--context', str(path))
        simple = self.preview('--paths', 'src/a.py')
        for key in ('review_type', 'scope', 'baseline', 'file_sha256', 'uncommitted_changes', 'stop_conditions'):
            self.assertEqual(advanced[key], simple[key])

    def test_shortcuts_reach_real_public_codex_wrapper_with_structured_result(self):
        self.prepare_review()
        common_spec = importlib.util.spec_from_file_location('common_fixture', TESTS / 'test-review-execution.py')
        common = importlib.util.module_from_spec(common_spec); common_spec.loader.exec_module(common)
        (self.bin / 'codex').write_text(common.FAKE)
        env = dict(self.env, FIXTURE_PROMPT=str(self.root/'prompt'), FIXTURE_ARGS=str(self.root/'argv'),
                   FIXTURE_SCHEMA=str(self.root/'schema'), FIXTURE_MODE='normal')
        result = self.run_entry('review', '--paths', 'src/a.py', 'check fixture', env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['backend'], 'codex')
        self.assertEqual(report['execution_status'], 'completed')
        self.assertEqual(report['reviewed'], ['src/a.py'])
        argv = json.loads((self.root/'argv').read_text())
        self.assertEqual(argv[argv.index('--sandbox')+1], 'read-only')
        self.assertIn('--ephemeral', argv)

    def test_missing_primary_paths_are_not_hidden_by_present_spec(self):
        self.prepare_review()
        value = self.preview('--paths', 'missing', '--spec', 'SPEC.md')
        self.assertIn({'path': 'missing', 'reason': 'scope_has_no_reviewable_files'}, value['unreviewed'])
        partial = self.preview('--paths', 'src/a.py', '--paths', 'missing')
        self.assertIn({'path': 'missing', 'reason': 'scope_has_no_reviewable_files'}, partial['unreviewed'])
        result = self.run_entry('review', '--paths', 'missing', '--spec', 'SPEC.md')
        self.assertEqual(result.returncode, 127, result.stderr)
        self.assertFalse(json.loads(result.stdout)['backend_started'])
        self.assertEqual(self.recorded(), [])

    def test_repo_subdirectory_paths_are_still_root_relative_and_limits_are_explicit(self):
        self.prepare_review()
        value = self.preview('--repo', str(self.repo/'src'), '--paths', 'src/a.py',
                             '--backend', 'claude-code', '--max-turns', '3', '--max-budget-usd', '0.5')
        self.assertEqual(value['repository'], str(self.repo.resolve()))
        self.assertEqual(value['working_directory'], str((self.repo/'src').resolve()))
        self.assertEqual(set(value['file_sha256']), {'src/a.py'})
        self.assertEqual(value['requested_limits'], {'max_turns': 3, 'max_budget_usd': '0.5'})

    def test_scope_warning_on_more_than_six_files_and_silent_under_limit(self):
        self.prepare_review()
        # 3 files total (<= 6): no warning in stderr or preview
        for i in range(2):
            (self.repo / f'src/small_{i}.py').write_text(f'x = {i}\n')
        self.git('add', '.'); self.git('commit', '-qm', 'add small files')
        small_res = self.run_entry('review', '--paths', 'src', '--exclude', 'src/excluded.py', '--dry-run')
        self.assertEqual(small_res.returncode, 0, small_res.stderr)
        small_preview = json.loads(small_res.stdout)
        self.assertNotIn('scope_warning', small_preview)
        self.assertNotIn('review_file_count', small_preview)
        self.assertNotIn('recommended <= 6', small_res.stderr)

        # 7 files total (> 6): emits warning on stderr and records metadata in preview
        for i in range(4):
            (self.repo / f'src/extra_{i}.py').write_text(f'y = {i}\n')
        self.git('add', '.'); self.git('commit', '-qm', 'add extra files')
        large_res = self.run_entry('review', '--paths', 'src', '--exclude', 'src/excluded.py', '--dry-run')
        self.assertEqual(large_res.returncode, 0, large_res.stderr)
        large_preview = json.loads(large_res.stdout)
        self.assertEqual(large_preview['review_file_count'], 7)
        self.assertIn('<= 6', large_preview['scope_warning'])
        self.assertIn('delegate: warning: review scope has 7 files', large_res.stderr)

        # Non-dry-run path emits warning to stderr before delegating to backend.main
        common_spec = importlib.util.spec_from_file_location('common_fixture', TESTS / 'test-review-execution.py')
        common = importlib.util.module_from_spec(common_spec); common_spec.loader.exec_module(common)
        (self.bin / 'codex').write_text(common.FAKE)
        env = dict(self.env, FIXTURE_PROMPT=str(self.root / 'prompt'), FIXTURE_ARGS=str(self.root / 'argv'),
                   FIXTURE_SCHEMA=str(self.root / 'schema'), FIXTURE_MODE='normal')
        live_res = self.run_entry('review', '--paths', 'src', '--exclude', 'src/excluded.py', 'check batch', env=env)
        # common.FAKE reports only src/a.py as reviewed (1/7), so exit=1 is expected; warning must still emit first.
        self.assertEqual(live_res.returncode, 1, live_res.stderr)
        self.assertIn('delegate: warning: review scope has 7 files', live_res.stderr)
        self.assertIn('reviewed=1/7', live_res.stderr)



class PreviousReportCLITests(unittest.TestCase):
    setUp = fixture.BackendRoutingTests.setUp
    run_entry = fixture.BackendRoutingTests.run_entry
    recorded = fixture.BackendRoutingTests.recorded
    prepare_review = ReviewCLITests.prepare_review
    git = ReviewCLITests.git
    preview = ReviewCLITests.preview

    def previous(self, **values):
        finding = {'title': 'PRIVATE_FINDING_TEXT', 'file': 'src/a.py', 'line': 1, 'trigger': 't', 'impact': 'i',
                   'evidence': 'e', 'suggestion': 's', 'unverified': [], 'severity': 'blocking'}
        report = {'schema_version': 1, 'execution_status': 'completed', 'review_outcome': 'findings',
                  'scope': {'paths': {'include': ['src/a.py'], 'exclude': []},
                            'baseline': {'mode': 'commits', 'from': self.old, 'to': self.new}, 'fingerprint': None},
                  'findings': [finding, dict(finding, severity='suggestion')], 'recheck': None}
        report.update(values)
        path = self.root / ('PRIVATE_PREVIOUS_PATH_%d.json' % len(list(self.root.glob('PRIVATE_PREVIOUS_PATH_*'))))
        path.write_text(json.dumps(report))
        return str(path)

    def test_preview_counts_previous_blocking_findings(self):
        self.prepare_review()
        value = self.preview('--base', self.old, '--previous-report', self.previous())
        self.assertEqual(value['previous_findings_count'], 1)
        self.assertNotIn('previous_findings', value)

    def test_profile_option_preview_and_errors(self):
        self.prepare_review()
        design = self.preview('--paths', 'src/a.py', '--profile', 'design')
        self.assertEqual((design['profile'], design['criteria']), ('design', 'design-v1'))
        delivery = self.preview('--paths', 'src/a.py', '--profile', 'delivery')
        self.assertEqual((delivery['profile'], delivery['criteria']), ('delivery', 'delivery-v2'))
        plain = self.preview('--paths', 'src/a.py')
        self.assertEqual((plain['profile'], plain['criteria']), ('default', 'severity-v1'))
        for options in [('--profile', 'other'), ('--profile', 'design', '--profile', 'design'), ('--profile', '')]:
            with self.subTest(options=options):
                result = self.run_entry('review', '--paths', 'src/a.py', *options, '--dry-run')
                self.assertEqual(result.returncode, 64, result.stderr)
                self.assertEqual(self.recorded(), [])

    def test_preview_without_option_has_no_count(self):
        self.prepare_review()
        self.assertNotIn('previous_findings_count', self.preview('--base', self.old))

    def test_bad_previous_report_never_starts_executor(self):
        self.prepare_review()
        cases = [(str(self.root / 'missing.json'), 'previous_report_unreadable'),
                 (self.previous(execution_status='failed'), 'previous_report_invalid'),
                 (self.previous(scope={'paths': {'include': ['src'], 'exclude': []},
                                       'baseline': {'mode': 'commits', 'from': self.old, 'to': self.old}}),
                  'previous_report_scope_mismatch')]
        for path, code in cases:
            for options in [(), ('--dry-run',)]:
                with self.subTest(code=code, options=options):
                    result = self.run_entry('review', '--base', self.old, '--previous-report', path, *options)
                    self.assertEqual(result.returncode, 127, result.stderr)
                    report = json.loads(result.stdout)
                    self.assertEqual(report['execution_status'], 'conditions_missing')
                    self.assertFalse(report['backend_started'])
                    self.assertIn(code, report['diagnostics'])
                    self.assertIsNone(report.get('recheck'))
                    self.assertEqual(self.recorded(), [])
                    self.assertNotIn('PRIVATE_', result.stdout + result.stderr)

    def test_previous_report_option_is_single_and_non_empty(self):
        self.prepare_review()
        path = self.previous()
        for options in [('--previous-report', ''), ('--previous-report', path, '--previous-report', path)]:
            with self.subTest(options=options):
                result = self.run_entry('review', '--base', self.old, *options, '--dry-run')
                self.assertEqual(result.returncode, 64, result.stderr)
                self.assertEqual(self.recorded(), [])


execution_spec = importlib.util.spec_from_file_location('execution_fixture', TESTS / 'test-review-execution.py')
execution = importlib.util.module_from_spec(execution_spec)
execution_spec.loader.exec_module(execution)


class SnapshotRecheckCLITests(unittest.TestCase):
    """spec/review-snapshot-recheck.md SR-01/SR-02 through the public entry point with a fake Codex."""
    setUp = execution.CommonExecutionTests.setUp

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True, text=True,
                              capture_output=True, stdin=subprocess.DEVNULL).stdout.strip()

    def change(self, text, message):
        (self.repo / 'src/a.py').write_text(text)
        self.git('add', '.')
        self.git('commit', '-qm', message)
        return self.git('rev-parse', 'HEAD')

    def review(self, *options, mode='normal'):
        prompt = self.root / 'prompt'
        if prompt.exists():
            prompt.unlink()
        return subprocess.run(['/bin/bash', str(SCRIPTS / 'delegate-exec.sh'), 'review', *options, 'snapshot fixture'],
                              cwd=self.repo, env=dict(self.env, FIXTURE_MODE=mode, DELEGATE_TIMEOUT_SECONDS='1'),
                              capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)

    def first_round(self):
        result = self.review('--paths', 'src/a.py', mode='line')
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['execution_status'], 'completed')
        baseline = report['scope']['baseline']
        self.assertEqual(baseline['from'], baseline['to'])
        path = self.root / 'PRIVATE_ROUND1.json'
        path.write_text(result.stdout)
        return path, report

    def edited(self, report, **baseline):
        value = json.loads(json.dumps(report))
        value['scope']['baseline'].update(baseline)
        path = self.root / ('PRIVATE_EDITED_%d.json' % len(list(self.root.glob('PRIVATE_EDITED_*'))))
        path.write_text(json.dumps(value))
        return path

    def test_snapshot_recheck_after_rework_runs_and_reports_previous_items(self):
        path, first = self.first_round()
        self.change('reworked\n', 'rework')
        result = self.review('--paths', 'src/a.py', '--previous-report', str(path), mode='recheck')
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue((self.root / 'prompt').exists(), 'the executor must start')
        self.assertEqual(report['execution_status'], 'completed')
        self.assertEqual(report['recheck']['previous_report_sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual([(item['index'], item['status']) for item in report['recheck']['items']], [(1, 'unresolved')])
        self.assertEqual(report['recheck']['items'][0]['finding']['title'], first['findings'][0]['title'])
        preview = self.review('--paths', 'src/a.py', '--previous-report', str(path), '--dry-run')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(json.loads(preview.stdout)['previous_findings_count'], 1)
        self.assertFalse((self.root / 'prompt').exists(), 'dry run must not start the executor')

    def test_snapshot_recheck_rejections_never_start_the_executor(self):
        path, first = self.first_round()
        start = first['scope']['baseline']['to']
        self.git('-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'tag', '-a', '-m', 'tag', 'v1', start)
        tag_object = self.git('rev-parse', 'refs/tags/v1')
        branch = self.git('symbolic-ref', '--short', 'HEAD')
        self.git('checkout', '-q', '--orphan', 'other')
        other = self.change('other\n', 'other history')
        self.git('checkout', '-q', '-f', branch)
        later = self.change('reworked\n', 'rework')
        cases = {
            'other history': (path, ['--paths', 'src/a.py', '--base', other, '--head', other]),
            'missing commit': (self.edited(first, **{'from': '0' * 40, 'to': '0' * 40}), ['--paths', 'src/a.py']),
            'tag object': (self.edited(first, **{'from': tag_object, 'to': tag_object}), ['--paths', 'src/a.py']),
            'malformed id': (self.edited(first, **{'from': start[:12], 'to': start[:12]}), ['--paths', 'src/a.py']),
            'different paths': (path, ['--paths', 'src']),
            'snapshot then range': (path, ['--paths', 'src/a.py', '--base', start, '--head', later]),
            'range then snapshot': (self.edited(first, to=later), ['--paths', 'src/a.py']),
        }
        for name, (previous, options) in cases.items():
            for extra in [(), ('--dry-run',)]:
                with self.subTest(case=name, options=extra):
                    result = self.review(*options, '--previous-report', str(previous), *extra)
                    self.assertEqual(result.returncode, 127, result.stderr)
                    report = json.loads(result.stdout)
                    self.assertEqual(report['execution_status'], 'conditions_missing')
                    self.assertFalse(report['backend_started'])
                    self.assertIn('previous_report_scope_mismatch', report['diagnostics'])
                    self.assertFalse((self.root / 'prompt').exists())
                    self.assertNotIn('PRIVATE_', result.stdout + result.stderr)
                    self.assertNotIn('fatal', result.stdout + result.stderr)


class DesignProfileCLITests(unittest.TestCase):
    """spec/design-review-criteria.md DR-06/DR-09 through the public entry with a fake Codex."""
    setUp = execution.CommonExecutionTests.setUp
    git = SnapshotRecheckCLITests.git
    review = SnapshotRecheckCLITests.review

    def prepare(self):
        (self.repo / 'design.md').write_text('step one\nstep two\n')
        (self.repo / 'src/a.py').write_text('def f():\n    return 1\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'design')

    def fake_findings(self, findings):
        # The fake Codex writes FIXTURE_CONTENT verbatim when set.
        path = self.root / 'content.json'
        path.write_text(json.dumps({'schema_version': 1, 'reviewed': ['design.md', 'src/a.py'], 'unreviewed': [],
                                    'findings': findings}))
        self.env['FIXTURE_CONTENT'] = str(path)

    def finding(self, file, line):
        return {'title': 'T-' + file, 'file': file, 'line': line, 'trigger': 't', 'impact': 'i', 'evidence': 'e',
                'suggestion': 's', 'unverified': [], 'severity': 'blocking'}

    def test_design_review_keeps_code_evidence_and_downgrades_the_rest(self):
        self.prepare()
        self.fake_findings([self.finding('src/a.py', 2), self.finding('design.md', 1)])
        result = self.review('--profile', 'design', '--paths', 'design.md', '--spec', 'src/a.py')
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['criteria'], 'design-v1')
        self.assertEqual(report['execution_status'], 'completed')
        self.assertEqual([(item['file'], item['severity'], item.get('downgraded')) for item in report['findings']],
                         [('src/a.py', 'blocking', None), ('design.md', 'suggestion', 'no_code_evidence')])

    def test_recheck_with_a_different_criteria_never_starts_the_executor(self):
        self.prepare()
        self.fake_findings([])
        first = self.review('--paths', 'design.md', '--spec', 'src/a.py')
        self.assertEqual(first.returncode, 0, first.stderr)
        path = self.root / 'PRIVATE_DEFAULT_ROUND.json'
        path.write_text(first.stdout)
        result = self.review('--profile', 'design', '--paths', 'design.md', '--spec', 'src/a.py',
                             '--previous-report', str(path))
        self.assertEqual(result.returncode, 127, result.stderr)
        report = json.loads(result.stdout)
        self.assertIn('previous_report_scope_mismatch', report['diagnostics'])
        self.assertFalse(report['backend_started'])
        self.assertFalse((self.root / 'prompt').exists())
        self.assertEqual(report['criteria'], 'design-v1')


class ReferenceCoverageCLITests(unittest.TestCase):
    """spec/review-snapshot-recheck.md S10/SR-08: reference-only files need no coverage report."""
    setUp = execution.CommonExecutionTests.setUp
    git = SnapshotRecheckCLITests.git
    review = SnapshotRecheckCLITests.review
    prepare = DesignProfileCLITests.prepare

    def test_reviewer_reporting_only_the_reviewed_file_completes(self):
        self.prepare()
        path = self.root / 'content.json'
        path.write_text(json.dumps({'schema_version': 1, 'reviewed': ['design.md'], 'unreviewed': [], 'findings': []}))
        self.env['FIXTURE_CONTENT'] = str(path)
        for profile in ((), ('--profile', 'design')):
            with self.subTest(profile=profile):
                result = self.review(*profile, '--paths', 'design.md', '--spec', 'src/a.py')
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report['execution_status'], 'completed')
                self.assertEqual(report['review_outcome'], 'no_findings_in_scope')
                self.assertEqual(report['unreviewed'], [])
                self.assertEqual(sorted(report['scope']['files']), ['design.md', 'src/a.py'])


class ReviewerSelectionCLITests(unittest.TestCase):
    """spec/reviewer-selection.md RS-03..RS-07 through the public entry with a fake Codex."""
    setUp = execution.CommonExecutionTests.setUp
    review = SnapshotRecheckCLITests.review

    def available(self, **checks):
        # Test-only override of the model-free availability checks (see reviewer_select.real_checks).
        self.env['DELEGATE_FIXTURE_REVIEWERS'] = json.dumps({key.replace('_', '-'): value for key, value in checks.items()})

    def test_no_reviewer_gives_an_unreviewed_report(self):
        self.available(codex='codex_not_logged_in', agy='agy_cli_missing', claude_code='claude_cli_missing')
        result = self.review('--backend', 'auto', '--author-host', 'claude-code', '--paths', 'src/a.py')
        self.assertEqual(result.returncode, 127, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report['execution_status'], report['review_outcome']), ('conditions_missing', 'inconclusive'))
        self.assertEqual(report['diagnostics'],
                         ['no_reviewer_available', 'codex_not_logged_in', 'agy_cli_missing', 'claude_cli_missing'])
        self.assertFalse(report['backend_started'])
        self.assertIsNone(report['backend'])
        self.assertEqual(report['reviewer'], {'vendor': None, 'backend': None, 'same_vendor': None, 'selection': 'none'})
        self.assertFalse((self.root / 'prompt').exists())

    def test_unreviewed_report_names_the_failing_probe(self):
        # spec/claude-review.md CR-23: the probe stage reaches the auto "unreviewed" report.
        for code, stage in [('probe_timed_out', 'probe_stage_help'), ('probe_cleanup_unverified', 'probe_stage_auth')]:
            with self.subTest(code=code):
                self.available(codex='codex_cli_missing', agy='agy_cli_missing', claude_code=[code, stage])
                result = self.review('--backend', 'auto', '--author-host', 'claude-code', '--paths', 'src/a.py')
                self.assertEqual(result.returncode, 127, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report['diagnostics'],
                                 ['no_reviewer_available', 'codex_cli_missing', 'agy_cli_missing', code, stage])
                self.assertEqual(report['reviewer']['selection'], 'none')
                self.assertFalse(report['backend_started'])
        # A judgement after a successful probe carries no stage.
        self.available(codex='codex_cli_missing', agy='agy_cli_missing', claude_code='authentication_missing')
        report = json.loads(self.review('--backend', 'auto', '--author-host', 'claude-code', '--paths', 'src/a.py').stdout)
        self.assertEqual(report['diagnostics'],
                         ['no_reviewer_available', 'codex_cli_missing', 'agy_cli_missing', 'authentication_missing'])

    def test_auto_picks_codex_and_reports_it(self):
        self.available(codex=None, claude_code=None)
        auto = self.review('--backend', 'auto', '--author-host', 'claude-code', '--paths', 'src/a.py')
        self.assertEqual(auto.returncode, 0, auto.stderr)
        report = json.loads(auto.stdout)
        self.assertEqual(report['backend'], 'codex')
        self.assertEqual(report['reviewer'], {'vendor': 'openai', 'backend': 'codex', 'same_vendor': False,
                                              'selection': 'cross_vendor'})
        self.assertTrue((self.root / 'prompt').exists())
        explicit = json.loads(self.review('--backend', 'codex', '--paths', 'src/a.py').stdout)
        for key in ('execution_status', 'review_outcome', 'scope', 'reviewed', 'findings', 'criteria'):
            self.assertEqual(report[key], explicit[key], key)

    def test_explicit_backend_is_labelled(self):
        with_author = json.loads(self.review('--backend', 'codex', '--author-host', 'codex', '--paths', 'src/a.py').stdout)
        self.assertEqual(with_author['reviewer'], {'vendor': 'openai', 'backend': 'codex', 'same_vendor': True,
                                                   'selection': 'explicit'})
        plain = json.loads(self.review('--paths', 'src/a.py').stdout)
        self.assertEqual(plain['reviewer'], {'vendor': 'openai', 'backend': 'codex', 'same_vendor': None,
                                             'selection': 'explicit'})

    def test_argument_errors(self):
        cases = [('--backend', 'auto'),
                 ('--backend', 'auto', '--author-host', 'codex', '--model', 'm'),
                 ('--backend', 'auto', '--author-host', 'codex', '--effort', 'low'),
                 ('--backend', 'auto', '--author-host', 'codex', '--max-turns', '3'),
                 ('--backend', 'auto', '--author-host', 'codex', '--max-budget-usd', '1'),
                 ('--author-host', 'other'),
                 ('--author-host', 'codex', '--author-host', 'codex')]
        for options in cases:
            with self.subTest(options=options):
                result = self.review(*options, '--paths', 'src/a.py')
                self.assertEqual(result.returncode, 64, result.stderr)
                self.assertFalse((self.root / 'prompt').exists())

    def test_failure_before_selection_still_has_reviewer(self):
        self.available(codex=None, claude_code=None)
        result = self.review('--backend', 'auto', '--author-host', 'codex', '--base', 'no-such-ref')
        self.assertEqual(result.returncode, 127, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['reviewer']['selection'], 'none')



class DefaultModelCLITests(unittest.TestCase):
    """spec/default-model.md DM-03, DM-04, DM-08, DM-09, DM-15 through the review entry."""
    setUp = execution.CommonExecutionTests.setUp
    review = SnapshotRecheckCLITests.review
    CONFIG = {'schema': 'delegate.config/v1',
              'defaults': {'codex': {'model': 'gpt-6.2-sol', 'effort': 'high'},
                           'claude-code': {'model': 'claude-opus-5-5'}}}

    def configure(self, document):
        path = self.root / '.config/delegate/config.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(document if isinstance(document, str) else json.dumps(document))
        return path

    def codex_argv(self):
        return json.loads((self.root / 'args').read_text())

    def test_codex_review_uses_the_configured_model_and_effort(self):
        self.configure(self.CONFIG)
        result = self.review('--paths', 'src/a.py')
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report['requested_model'], report['model_source']), ('gpt-6.2-sol', 'config'))
        argv = self.codex_argv()
        self.assertEqual(argv[argv.index('-m') + 1], 'gpt-6.2-sol')
        self.assertIn('model_reasoning_effort="high"', argv)

    def test_explicit_model_wins_and_no_config_is_host_default(self):
        self.configure(self.CONFIG)
        report = json.loads(self.review('--model', 'gpt-5.4-mini', '--paths', 'src/a.py').stdout)
        self.assertEqual((report['requested_model'], report['model_source']), ('gpt-5.4-mini', 'explicit'))
        (self.root / '.config/delegate/config.json').unlink()
        report = json.loads(self.review('--paths', 'src/a.py').stdout)
        self.assertEqual((report['requested_model'], report['model_source']), (None, 'host_default'))
        self.assertNotIn('-m', self.codex_argv())

    def test_auto_choosing_codex_uses_its_defaults(self):
        self.configure(self.CONFIG)
        self.env['DELEGATE_FIXTURE_REVIEWERS'] = json.dumps({'codex': None, 'claude-code': None})
        result = self.review('--backend', 'auto', '--author-host', 'claude-code', '--paths', 'src/a.py')
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report['backend'], report['model_source']), ('codex', 'config'))
        self.assertEqual(self.codex_argv()[self.codex_argv().index('-m') + 1], 'gpt-6.2-sol')

    def test_preview_shows_the_resolved_model(self):
        self.configure(self.CONFIG)
        result = self.review('--dry-run', '--paths', 'src/a.py')
        self.assertEqual(result.returncode, 0, result.stderr)
        preview = json.loads(result.stdout)
        self.assertEqual((preview['requested_model'], preview['model_source'], preview['requested_effort']),
                         ('gpt-6.2-sol', 'config', 'high'))

    def test_bad_configuration_stops_review_with_one_line(self):
        path = self.configure({'schema': 'delegate.config/v1', 'defaults': {'claude-code': {'effort': 'high'}}})
        for options in [('--paths', 'src/a.py'), ('--backend', 'codex', '--model', 'gpt-5.4-mini', '--paths', 'src/a.py')]:
            with self.subTest(options=options):
                result = self.review(*options)
                self.assertEqual(result.returncode, 64, result.stderr)
                self.assertEqual(result.stderr, 'delegate: invalid config %s: effort_not_supported at '
                                 'defaults.claude-code.effort\n' % path)
                self.assertEqual(result.stdout, '')
                self.assertFalse((self.root / 'prompt').exists())

    def test_placeholder_reports_keep_the_resolved_source(self):
        import contextlib
        import io
        import delegate_backend
        for model, source, expected in [('gpt-6.2-sol', 'config', 'config'), ('m', None, 'explicit'),
                                        (None, None, 'host_default')]:
            with self.subTest(source=source), contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(delegate_backend.context_failure('codex', model, 'review_environment_unavailable',
                                                                  model_source=source), 127)
            report = json.loads(stdout.getvalue())
            self.assertEqual((report['requested_model'], report['model_source']), (model, expected))

    def claude_review(self, *options, environ=None):
        # The Mac boundary cannot run here: skip only the sandbox runner and the probes, keep
        # claude_review.execute() building the real Claude CLI argv, and record that argv (review finding 6).
        import contextlib
        import io
        import os
        from unittest import mock
        import claude_review
        import delegate_cli
        import review_native
        from review_result import base_report
        seen = {}

        def invoker(command, **_):
            seen['argv'] = list(command)
            return {'execution_status': 'failed', 'cleanup': 'confirmed', 'stdout': b''}

        def fake(args, context):
            seen['model'] = args.model
            with mock.patch.object(claude_review, 'preflight', return_value={}):
                try:
                    claude_review.execute('/fixture/claude', args, context, invoker, timeout=60)
                except Exception:  # only the argv matters here; result parsing of the empty stream is not
                    pass
            return base_report('claude-code', {'execution_status': 'completed', 'cleanup': 'confirmed'},
                               context, args.model), 0

        stdout, stderr = io.StringIO(), io.StringIO()
        environment = dict(environ if environ is not None else self.env)
        with mock.patch.dict(os.environ, environment, clear=True), \
                mock.patch.object(review_native, 'native_review', fake), \
                mock.patch('review_execution.save_artifacts', return_value={'report': 'fixture'}), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = delegate_cli.main(['review', *options, '--repo', str(self.repo), '--paths', 'src/a.py', 'fixture'])
        return status, seen, stdout.getvalue(), stderr.getvalue()

    def cli_model(self, seen):
        argv = seen['argv']
        return argv[argv.index('--model') + 1] if '--model' in argv else None

    def test_claude_review_uses_the_configured_model(self):
        self.configure(self.CONFIG)
        status, seen, stdout, stderr = self.claude_review('--backend', 'claude-code')
        self.assertEqual(status, 0, stderr)
        self.assertEqual((seen['model'], self.cli_model(seen)), ('claude-opus-5-5', 'claude-opus-5-5'))
        self.assertEqual(json.loads(stdout)['model_source'], 'config')
        status, seen, stdout, _ = self.claude_review('--backend', 'claude-code', '--model', 'sonnet')
        self.assertEqual((self.cli_model(seen), json.loads(stdout)['model_source']), ('sonnet', 'explicit'))
        (self.root / '.config/delegate/config.json').unlink()
        status, seen, stdout, _ = self.claude_review('--backend', 'claude-code')
        self.assertEqual((self.cli_model(seen), json.loads(stdout)['model_source']), (None, 'host_default'))

    def test_auto_choosing_claude_code_uses_its_defaults(self):
        self.configure(self.CONFIG)
        environ = dict(self.env, DELEGATE_FIXTURE_REVIEWERS=json.dumps({'codex': 'codex_cli_missing', 'claude-code': None}))
        status, seen, stdout, stderr = self.claude_review('--backend', 'auto', '--author-host', 'claude-code',
                                                          environ=environ)
        self.assertEqual(status, 0, stderr)
        self.assertEqual(self.cli_model(seen), 'claude-opus-5-5')
        self.assertEqual(json.loads(stdout)['reviewer']['selection'], 'same_vendor_fallback')

    def test_codex_host_reads_the_same_configuration(self):
        # DM-15: from a Codex session (CODEX_THREAD_ID set, no CLAUDE_* variables) Claude Code review still
        # finds the same user-level file.
        self.configure(self.CONFIG)
        environ = {key: value for key, value in self.env.items() if not key.startswith('CLAUDE')}
        environ['CODEX_THREAD_ID'] = 'fixture-thread'
        status, seen, stdout, stderr = self.claude_review('--backend', 'claude-code', environ=environ)
        self.assertEqual(status, 0, stderr)
        self.assertEqual(self.cli_model(seen), 'claude-opus-5-5')
        self.assertEqual(json.loads(stdout)['model_source'], 'config')


class DecisionsCLITests(unittest.TestCase):
    """spec/review-decisions.md RD-01, RD-02, RD-03, RD-05, RD-06, RD-07."""
    setUp = execution.CommonExecutionTests.setUp
    git = SnapshotRecheckCLITests.git
    change = SnapshotRecheckCLITests.change
    review = SnapshotRecheckCLITests.review

    def write_decisions(self, name, payload):
        path = self.root / name
        data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode('utf-8')
        path.write_bytes(data)
        return path, hashlib.sha256(data).hexdigest()

    def test_argument_errors_exit_64(self):
        path, _ = self.write_decisions('decisions.json', {'schema_version': 1, 'decisions': []})
        cases = [
            ('review', '--decisions-file', str(path), '--decisions-file', str(path), '--paths', 'src/a.py'),
            ('review', '--decisions-file=', '--paths', 'src/a.py'),
            ('review', '--decisions-file', '', '--paths', 'src/a.py'),
            ('run', '--decisions-file', str(path), 'do work'),
        ]
        for argv in cases:
            with self.subTest(argv=argv):
                res = subprocess.run(
                    ['/bin/bash', str(SCRIPTS / 'delegate-exec.sh'), *argv],
                    cwd=self.repo, env=self.env, capture_output=True, text=True, timeout=20,
                    stdin=subprocess.DEVNULL,
                )
                self.assertEqual(res.returncode, 64, res.stderr)
                self.assertFalse((self.root / 'prompt').exists())

    def test_unreadable_or_invalid_decisions_file_stops_before_model(self):
        real, _ = self.write_decisions('PRIVATE_REAL.json', {'schema_version': 1, 'decisions': []})
        link = self.root / 'PRIVATE_LINK.json'
        link.symlink_to(real)
        bad_json, _ = self.write_decisions('PRIVATE_BAD_JSON.json', b'{bad')
        bad_schema, _ = self.write_decisions('PRIVATE_BAD_SCHEMA.json', {
            'schema_version': 1,
            'decisions': [{'topic': 'SECRET_TOPIC', 'decision': 'approved', 'reason': 'SECRET_REASON'}],
        })
        cases = [
            (self.root / 'PRIVATE_MISSING.json', 'decisions_file_unreadable'),
            (link, 'decisions_file_unreadable'),
            (bad_json, 'decisions_file_unreadable'),
            (bad_schema, 'decisions_file_invalid'),
        ]
        for path, expected_code in cases:
            with self.subTest(path=path.name):
                result = self.review('--paths', 'src/a.py', '--decisions-file', str(path))
                self.assertEqual(result.returncode, 127, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report['execution_status'], 'conditions_missing')
                self.assertFalse(report['backend_started'])
                self.assertEqual(report['diagnostics'], [expected_code])
                self.assertIsNone(report['decisions'])
                self.assertFalse((self.root / 'prompt').exists())
                self.assertNotIn('PRIVATE_', result.stdout + result.stderr)
                self.assertNotIn('SECRET_', result.stdout + result.stderr)

    def test_dry_run_preview_and_standalone_round_one_review(self):
        from review_context import DECISIONS_INSTRUCTION
        payload = {
            'schema_version': 1,
            'decisions': [{
                'topic': 'Keep explicit schema errors',
                'decision': 'rejected',
                'reason': 'No legacy auto-guessing per non-goals.',
            }],
        }
        path, sha = self.write_decisions('decisions.json', payload)
        plain_dry = json.loads(self.review('--dry-run', '--paths', 'src/a.py').stdout)
        self.assertNotIn('decisions_count', plain_dry)
        self.assertNotIn('decisions_sha256', plain_dry)

        dry = self.review('--dry-run', '--paths', 'src/a.py', '--decisions-file', str(path))
        self.assertEqual(dry.returncode, 0, dry.stderr)
        preview = json.loads(dry.stdout)
        self.assertEqual(preview['decisions_count'], 1)
        self.assertEqual(preview['decisions_sha256'], sha)
        self.assertFalse((self.root / 'prompt').exists())

        res = self.review('--paths', 'src/a.py', '--decisions-file', str(path))
        self.assertEqual(res.returncode, 0, res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report['execution_status'], 'completed')
        self.assertEqual(report['decisions'], {'sha256': sha, 'count': 1})
        prompt = (self.root / 'prompt').read_text(encoding='utf-8')
        self.assertIn(DECISIONS_INSTRUCTION, prompt)
        self.assertIn('Keep explicit schema errors', prompt)
        self.assertNotIn(sha, prompt)

    def test_empty_decisions_file_completes_without_prompt_instruction(self):
        from review_context import DECISIONS_INSTRUCTION
        path, sha = self.write_decisions('empty.json', {'schema_version': 1, 'decisions': []})
        res = self.review('--paths', 'src/a.py', '--decisions-file', str(path))
        self.assertEqual(res.returncode, 0, res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report['decisions'], {'sha256': sha, 'count': 0})
        prompt = (self.root / 'prompt').read_text(encoding='utf-8')
        self.assertNotIn(DECISIONS_INSTRUCTION, prompt)

    def test_recheck_with_previous_report_and_decisions_file_from_round_without_decisions(self):
        from review_context import DECISIONS_INSTRUCTION, RECHECK_INSTRUCTION
        first = self.review('--paths', 'src/a.py', mode='line')
        self.assertEqual(first.returncode, 0, first.stderr)
        prev = self.root / 'prev.json'
        prev.write_text(first.stdout, encoding='utf-8')
        self.change('reworked\n', 'rework')
        decisions_path, sha = self.write_decisions('decisions.json', {
            'schema_version': 1,
            'decisions': [{
                'topic': 'Defer refactor',
                'decision': 'deferred',
                'reason': 'Tracked for follow-up.',
                'finding_title': 'Suggestion title',
            }],
        })
        second = self.review('--paths', 'src/a.py', '--previous-report', str(prev),
                             '--decisions-file', str(decisions_path), mode='recheck')
        self.assertEqual(second.returncode, 0, second.stderr)
        report = json.loads(second.stdout)
        self.assertEqual(report['execution_status'], 'completed')
        self.assertEqual(report['decisions'], {'sha256': sha, 'count': 1})
        self.assertEqual(report['recheck']['items'][0]['status'], 'unresolved')
        prompt = (self.root / 'prompt').read_text(encoding='utf-8')
        self.assertIn(RECHECK_INSTRUCTION, prompt)
        self.assertIn(DECISIONS_INSTRUCTION, prompt)
        self.assertIn('Defer refactor', prompt)

    def test_decisions_provenance_kept_when_no_reviewer_available(self):
        decisions_path, sha = self.write_decisions('decisions.json', {
            'schema_version': 1,
            'decisions': [{'topic': 't', 'decision': 'accepted_tradeoff', 'reason': 'r'}],
        })
        env = dict(self.env, FIXTURE_MODE='normal', DELEGATE_TIMEOUT_SECONDS='1',
                   DELEGATE_FIXTURE_REVIEWERS=json.dumps({
                       'codex': 'codex_cli_missing',
                       'claude-code': 'claude_cli_missing',
                       'agy': 'agy_cli_missing',
                   }))
        res = subprocess.run(
            ['/bin/bash', str(SCRIPTS / 'delegate-exec.sh'), 'review',
             '--backend', 'auto', '--author-host', 'codex',
             '--paths', 'src/a.py', '--decisions-file', str(decisions_path), 'check'],
            cwd=self.repo, env=env, capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL,
        )
        self.assertEqual(res.returncode, 127, res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report['execution_status'], 'conditions_missing')
        self.assertEqual(report['decisions'], {'sha256': sha, 'count': 1})

    def test_summary_only_keeps_stdout_bounded_while_preserving_full_report(self):
        import contextlib
        import io
        import os
        from unittest import mock
        import delegate_cli
        import review_native
        from review_result import SUMMARY_MAX_BYTES, base_report, render_summary

        def fake(args, context):
            report = base_report('claude-code', {'execution_status': 'completed', 'cleanup': 'confirmed'},
                                 context, args.model)
            report['findings'] = [
                {
                    'title': f'Blocking issue #{i}: ' + ('x' * 140),
                    'file': 'src/a.py',
                    'line': 1,
                    'trigger': 'always',
                    'impact': 'High impact ' + ('y' * 180),
                    'evidence': 'evidence',
                    'suggestion': 'fix it',
                    'unverified': [],
                    'severity': 'blocking',
                }
                for i in range(18)
            ] + [
                {
                    'title': 'Minor suggestion',
                    'file': 'src/a.py',
                    'line': 1,
                    'trigger': 'rare',
                    'impact': 'low',
                    'evidence': 'evidence',
                    'suggestion': 'optional',
                    'unverified': [],
                    'severity': 'suggestion',
                }
            ]
            report['review_outcome'] = 'findings'
            return report, 0

        artifact_path = str(self.root / 'saved.report.json')
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, self.env, clear=True), \
                mock.patch.object(review_native, 'native_review', fake), \
                mock.patch('review_execution.save_artifacts', return_value={'report': artifact_path}), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = delegate_cli.main([
                'review', '--backend', 'claude-code', '--summary-only',
                '--repo', str(self.repo), '--paths', 'src/a.py', 'fixture',
            ])
        self.assertEqual(status, 0, stderr.getvalue())
        raw_out = stdout.getvalue()
        self.assertLessEqual(len(raw_out.encode('utf-8')), SUMMARY_MAX_BYTES)
        payload = json.loads(raw_out)
        self.assertTrue(payload['summary_only'])
        self.assertTrue(payload['truncated'])
        self.assertGreater(payload['omitted_blocking'], 0)
        self.assertEqual(payload['counts'], {'blocking': 18, 'suggestion': 1, 'other': 0, 'total': 19})
        self.assertEqual(payload['report_path'], artifact_path)

        # Compact single-finding summary stays untruncated and valid.
        small_report = {
            'schema_version': 1,
            'execution_status': 'completed',
            'review_outcome': 'findings',
            'backend': 'codex',
            'requested_model': 'gpt-6.2-sol',
            'criteria': 'default',
            'diagnostics': [],
            'findings': [{'severity': 'blocking', 'file': 'a.py', 'line': 3, 'title': 'Bug', 'impact': 'Crash'}],
        }
        small_json = json.loads(render_summary(small_report, artifact_path))
        self.assertNotIn('truncated', small_json)
        self.assertEqual(len(small_json['blocking_findings']), 1)


if __name__ == '__main__':
    unittest.main()
