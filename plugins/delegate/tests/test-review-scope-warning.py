#!/usr/bin/env python3
"""Tests for the >6-file review scope warning without growing legacy test files."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

TESTS = Path(__file__).resolve().parent
SCRIPTS = TESTS.parent / 'scripts'
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('cli_fixture', TESTS / 'test-review-cli.py')
cli_fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli_fixture)


class ReviewScopeWarningTests(unittest.TestCase):
    setUp = cli_fixture.ReviewCLITests.setUp
    run_entry = cli_fixture.ReviewCLITests.run_entry
    recorded = cli_fixture.ReviewCLITests.recorded
    prepare_review = cli_fixture.ReviewCLITests.prepare_review
    git = cli_fixture.ReviewCLITests.git

    def test_scope_warning_boundary_and_live_stderr(self):
        self.prepare_review()
        # Exactly 6 files (1 existing src/a.py + 5 added): stays silent (threshold is strictly > 6).
        for i in range(5):
            (self.repo / f'src/f_{i}.py').write_text(f'x = {i}\n')
        self.git('add', '.'); self.git('commit', '-qm', 'six files')
        ok_res = self.run_entry('review', '--paths', 'src', '--exclude', 'src/excluded.py', '--dry-run')
        self.assertEqual(ok_res.returncode, 0, ok_res.stderr)
        ok_preview = json.loads(ok_res.stdout)
        self.assertNotIn('scope_warning', ok_preview)
        self.assertNotIn('review_file_count', ok_preview)
        self.assertNotIn('recommended <= 6', ok_res.stderr)

        # 7 files (> 6): warns on stderr and adds preview metadata.
        (self.repo / 'src/f_5.py').write_text('x = 5\n')
        self.git('add', '.'); self.git('commit', '-qm', 'seven files')
        warn_res = self.run_entry('review', '--paths', 'src', '--exclude', 'src/excluded.py', '--dry-run')
        self.assertEqual(warn_res.returncode, 0, warn_res.stderr)
        warn_preview = json.loads(warn_res.stdout)
        self.assertEqual(warn_preview['review_file_count'], 7)
        self.assertIn('<= 6', warn_preview['scope_warning'])
        self.assertIn('delegate: warning: review scope has 7 files', warn_res.stderr)

        # Non-dry-run path emits warning to stderr before delegating to backend.main.
        common_spec = importlib.util.spec_from_file_location('common_fixture', TESTS / 'test-review-execution.py')
        common = importlib.util.module_from_spec(common_spec); common_spec.loader.exec_module(common)
        (self.bin / 'codex').write_text(common.FAKE)
        env = dict(self.env, FIXTURE_PROMPT=str(self.root / 'prompt'), FIXTURE_ARGS=str(self.root / 'argv'),
                   FIXTURE_SCHEMA=str(self.root / 'schema'), FIXTURE_MODE='normal')
        live_res = self.run_entry('review', '--paths', 'src', '--exclude', 'src/excluded.py', 'check batch', env=env)
        self.assertEqual(live_res.returncode, 1, live_res.stderr)
        self.assertIn('delegate: warning: review scope has 7 files', live_res.stderr)
        self.assertIn('reviewed=1/7', live_res.stderr)


if __name__ == '__main__':
    unittest.main()
