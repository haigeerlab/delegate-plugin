#!/usr/bin/env python3
"""--authorized-by write authorization flow tests; Codex is a fake executable."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / 'scripts'))
_spec = importlib.util.spec_from_file_location('run_result_tests', Path(__file__).with_name('test-run-result.py'))
shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shared)


class AuthorizationFlowTests(shared.FlowBase):
    def setUp(self):
        super().setUp()
        self.grant = self.base / 'grant.txt'
        self.grant.write_text('用户原话：打开外包开关\n', encoding='utf-8')

    def result_of(self, output):
        lines = [l for l in (output.stdout + output.stderr).splitlines() if l.startswith('delegate: result=')]
        return json.loads(Path(lines[0].split('=', 1)[1]).read_text(encoding='utf-8'))

    def sha(self, path):
        import hashlib
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def test_refusals(self):
        link = self.base / 'link.txt'
        link.symlink_to(self.grant)
        empty = self.base / 'empty.txt'
        empty.write_text('', encoding='utf-8')
        big = self.base / 'big.txt'
        big.write_bytes(b'x' * (64 * 1024 + 1))
        cases = [(('--authorized-by', str(self.grant), '--', '任务'), 'delegate: --authorized-by requires --write')]
        for path in (link, empty, big, self.base / 'missing.txt', self.base):
            cases.append((('--write', '--authorized-by', str(path), '--', '任务'), 'delegate: authorization file not usable'))
        for args, message in cases:
            output = self.run_delegate(*args)
            self.assertEqual(output.returncode, 64, args)
            self.assertIn(message, output.stderr, args)
        self.assertFalse(self.calls.exists())

    def test_sources_are_recorded(self):
        output = self.run_delegate('--write', '--authorized-by', str(self.grant), '--', '任务')
        self.assertEqual(output.returncode, 0, output.stderr)
        self.assertEqual(self.result_of(output)['authorization'],
                         {'source': 'file', 'path': str(self.grant.resolve()), 'sha256': self.sha(self.grant),
                          'bytes': self.grant.stat().st_size})
        self.assertIn('写入授权：文件 %s（sha256 %s）' % (self.grant.resolve(), self.sha(self.grant)[:12]), output.stdout)
        output = self.run_delegate('--write', '--', '任务')
        self.assertEqual(self.result_of(output)['authorization'], {'source': 'in-turn'})
        self.assertIn('写入授权：当轮', output.stdout)
        output = self.run_delegate('--', '任务')
        self.assertIsNone(self.result_of(output)['authorization'])
        self.assertNotIn('写入授权', output.stdout)

    def test_chain_must_keep_the_same_file(self):
        first = self.run_id(self.run_delegate('--resumable', '--write', '--authorized-by', str(self.grant), '--', '任务',
                                              STUB_ANSWER='DONE: 好'))
        same = self.base / 'same.txt'
        same.write_bytes(self.grant.read_bytes())
        output = self.run_delegate('--continue', first, '--write', '--', '下一个')
        self.assertEqual((output.returncode, output.stderr.strip().splitlines()[-1]), (64, 'delegate: authorization mismatch'))
        other = self.base / 'other.txt'
        other.write_text('别的授权\n', encoding='utf-8')
        output = self.run_delegate('--continue', first, '--write', '--authorized-by', str(other), '--', '下一个')
        self.assertEqual((output.returncode, output.stderr.strip().splitlines()[-1]), (64, 'delegate: authorization mismatch'))
        output = self.run_delegate('--continue', first, '--write', '--authorized-by', str(same), '--', '下一个')
        self.assertEqual(output.returncode, 0, output.stderr)

    def test_authorization_added_mid_chain_is_checked_from_then_on(self):
        first = self.run_id(self.run_delegate('--resumable', '--write', '--', '任务', STUB_ANSWER='DONE: 好'))
        second = self.run_id(self.run_delegate('--continue', first, '--write', '--authorized-by', str(self.grant),
                                               '--', '下一个'))
        output = self.run_delegate('--continue', second, '--write', '--', '再下一个')
        self.assertEqual((output.returncode, output.stderr.strip().splitlines()[-1]), (64, 'delegate: authorization mismatch'))


if __name__ == '__main__':
    unittest.main()
