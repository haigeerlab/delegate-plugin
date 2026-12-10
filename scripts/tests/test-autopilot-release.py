#!/usr/bin/env python3
"""Tests for scripts/autopilot_release.py in isolated temp repos and fake homes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts' / 'autopilot_release.py'

FAKE_DOCTOR = """#!/usr/bin/env python3
import json
import os
import sys

if sys.argv[1:] != ['--reviewers', '--json']:
    sys.exit(2)
if os.environ.get('DELEGATE_REVIEW_DEPTH') != '0':
    sys.exit(3)
print(json.dumps({
    'schema': 'delegate.reviewers/v1',
    'reviewers': [
        {'backend': 'codex', 'vendor': 'openai', 'available': True, 'diagnostic': None},
        {'backend': 'claude-code', 'vendor': 'anthropic', 'available': True, 'diagnostic': None},
        {'backend': 'agy', 'vendor': 'google', 'available': True, 'diagnostic': None},
    ],
    'hint': None,
}))
"""

FAIL_DOCTOR = """#!/usr/bin/env python3
import sys
sys.stderr.write('doctor failed\\n')
sys.exit(1)
"""


def git(repo, *args, env=None):
    merged = dict(os.environ, GIT_TERMINAL_PROMPT='0', LANG='C', LC_ALL='C')
    if env:
        merged.update(env)
    return subprocess.run(
        ['git', '-C', str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env=merged,
    ).stdout.strip()


class AutopilotReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='delegate-autopilot-release.')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.repo = self.base / 'repo'
        self.home = self.base / 'home'
        self.bin_dir = self.base / 'bin'
        self.record_dir = self.base / 'records'
        self.repo.mkdir()
        self.home.mkdir()
        self.bin_dir.mkdir()
        self._init_repo()

    def _init_repo(self, version='0.15.0', interface='1.9'):
        git(self.repo, 'init', '-q', '-b', 'main')
        git(self.repo, 'config', 'user.name', 'Fixture')
        git(self.repo, 'config', 'user.email', 'fixture@example.invalid')
        self._write('plugins/delegate/.claude-plugin/plugin.json', json.dumps({
            'name': 'delegate',
            'version': version,
            'description': 'fixture',
        }) + '\n')
        self._write('plugins/delegate/.codex-plugin/plugin.json', json.dumps({
            'name': 'delegate',
            'version': version,
            'description': 'fixture',
            'skills': './skills/',
        }) + '\n')
        self._write('plugins/delegate/.antigravity-plugin/plugin.json', json.dumps({
            'name': 'delegate',
            'displayName': 'Delegate',
            'version': version,
            'description': 'fixture',
        }) + '\n')
        self._write('plugins/delegate/interface.json', json.dumps({
            'interface': interface,
        }) + '\n')
        self._write(f'docs/releases/v{version}.md', f'# v{version}: fixture\n\nNotes.\n')
        self._write(f'docs/en/releases/v{version}.md', f'# v{version}: fixture\n\nNotes.\n')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-qm', 'initial fixture')
        self.target = git(self.repo, 'rev-parse', 'HEAD')

    def _write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def _commit_all(self, msg='update fixture'):
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-qm', msg)
        self.target = git(self.repo, 'rev-parse', 'HEAD')
        return self.target

    def _run(self, subcommand, extra_env=None, clean_path=False):
        env = {
            'PATH': f'{self.bin_dir}:/usr/bin:/bin' if clean_path else f'{self.bin_dir}:{os.environ.get("PATH", "/usr/bin:/bin")}',
            'HOME': str(self.home),
            'DELEGATE_RELEASE_HOME': str(self.home),
            'DELEGATE_RELEASE_RECORD_DIR': str(self.record_dir),
            'PYTHONDONTWRITEBYTECODE': '1',
            'GIT_TERMINAL_PROMPT': '0',
        }
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, '-B', str(SCRIPT), subcommand],
            cwd=str(self.repo),
            env=env,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=30,
        )

    def _make_fake_cli(self, name, log_path):
        exe = self.bin_dir / name
        exe.write_text(
            '#!/usr/bin/env python3\n'
            'import json, sys\n'
            f'with open({str(log_path)!r}, "a", encoding="utf-8") as fh:\n'
            '    fh.write(json.dumps(sys.argv[1:]) + "\\n")\n',
            encoding='utf-8',
        )
        exe.chmod(0o755)
        return exe

    def _setup_hosts(self, version='0.15.0', interface='1.9', *, doctor_script=FAKE_DOCTOR):
        # Claude Code
        claude_dir = self.home / '.claude/plugins/cache/delegate-marketplace/delegate' / version
        self._populate_plugin_dir(claude_dir, version, interface, doctor_script, antigravity=False)
        installed_path = self.home / '.claude/plugins/installed_plugins.json'
        installed_path.parent.mkdir(parents=True, exist_ok=True)
        installed_path.write_text(json.dumps({
            'version': 2,
            'plugins': {
                'delegate@delegate-marketplace': [{
                    'scope': 'user',
                    'installPath': str(claude_dir),
                    'version': version,
                }],
            },
        }, indent=2) + '\n', encoding='utf-8')

        # Codex
        codex_dir = self.home / '.codex/plugins/cache/delegate-marketplace/delegate' / version
        self._populate_plugin_dir(codex_dir, version, interface, doctor_script, antigravity=False)
        codex_cfg = self.home / '.codex/config.toml'
        codex_cfg.parent.mkdir(parents=True, exist_ok=True)
        codex_cfg.write_text(
            'model = "gpt-6.2-sol"\n\n'
            '[marketplaces.other-marketplace]\n'
            'source_type = "git"\n'
            'source = "https://github.com/example/other.git"\n'
            'ref = "main"\n\n'
            '[marketplaces.delegate-marketplace]\n'
            'source_type = "git"\n'
            'source = "https://github.com/haigeerlab/delegate-plugin.git"\n'
            f'ref = "v{version}"\n\n'
            '[marketplaces.another-marketplace]\n'
            'source_type = "local"\n'
            'ref = "v9.9.9"\n',
            encoding='utf-8',
        )

        # AGY
        agy_dir = self.home / '.gemini/config/plugins/delegate'
        self._populate_plugin_dir(agy_dir, version, interface, doctor_script, antigravity=True)
        return claude_dir, codex_dir, agy_dir

    @staticmethod
    def _populate_plugin_dir(directory, version, interface, doctor_script, *, antigravity):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / '.claude-plugin').mkdir(parents=True, exist_ok=True)
        (directory / '.claude-plugin/plugin.json').write_text(
            json.dumps({'name': 'delegate', 'version': version}) + '\n', encoding='utf-8')
        if antigravity:
            (directory / '.antigravity-plugin').mkdir(parents=True, exist_ok=True)
            (directory / '.antigravity-plugin/plugin.json').write_text(
                json.dumps({'name': 'delegate', 'version': version}) + '\n', encoding='utf-8')
        (directory / 'interface.json').write_text(
            json.dumps({'interface': interface}) + '\n', encoding='utf-8')
        (directory / 'scripts').mkdir(parents=True, exist_ok=True)
        (directory / 'scripts/review_doctor.py').write_text(doctor_script, encoding='utf-8')

    # ---- prepare ----

    def test_prepare_pinned_target_success(self):
        res = self._run('prepare', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        })
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data['version'], '0.15.0')
        self.assertEqual(data['tag'], 'v0.15.0')
        self.assertEqual(data['target'], self.target)
        self.assertEqual(data['notes'], {
            'zh': 'docs/releases/v0.15.0.md',
            'en': 'docs/en/releases/v0.15.0.md',
        })

    def test_prepare_pinned_target_failure_cases(self):
        cases = [
            ('only_version', {'AUTOPILOT_RELEASE_VERSION': '0.15.0'}),
            ('only_target', {'AUTOPILOT_RELEASE_TARGET': self.target}),
            ('invalid_version', {'AUTOPILOT_RELEASE_VERSION': 'v0.15.0', 'AUTOPILOT_RELEASE_TARGET': self.target}),
            ('invalid_sha', {'AUTOPILOT_RELEASE_VERSION': '0.15.0', 'AUTOPILOT_RELEASE_TARGET': 'abc123'}),
            ('wrong_target', {'AUTOPILOT_RELEASE_VERSION': '0.15.0', 'AUTOPILOT_RELEASE_TARGET': '0' * 40}),
        ]
        for label, env in cases:
            with self.subTest(label=label):
                res = self._run('prepare', env)
                self.assertNotEqual(res.returncode, 0, res.stdout)

        # Manifest mismatch
        self._write('plugins/delegate/.claude-plugin/plugin.json', json.dumps({'name': 'delegate', 'version': '0.14.0'}) + '\n')
        self._commit_all('claude version mismatch')
        res = self._run('prepare', {'AUTOPILOT_RELEASE_VERSION': '0.15.0', 'AUTOPILOT_RELEASE_TARGET': self.target})
        self.assertNotEqual(res.returncode, 0)

        # Fix claude, break codex manifest
        self._write('plugins/delegate/.claude-plugin/plugin.json', json.dumps({'name': 'delegate', 'version': '0.15.0'}) + '\n')
        self._write('plugins/delegate/.codex-plugin/plugin.json', json.dumps({'name': 'delegate', 'version': '0.14.0'}) + '\n')
        self._commit_all('codex version mismatch')
        res = self._run('prepare', {'AUTOPILOT_RELEASE_VERSION': '0.15.0', 'AUTOPILOT_RELEASE_TARGET': self.target})
        self.assertNotEqual(res.returncode, 0)

        # Fix codex, break agy manifest
        self._write('plugins/delegate/.codex-plugin/plugin.json', json.dumps({'name': 'delegate', 'version': '0.15.0'}) + '\n')
        self._write('plugins/delegate/.antigravity-plugin/plugin.json', json.dumps({'name': 'delegate', 'version': '0.14.0'}) + '\n')
        self._commit_all('agy version mismatch')
        res = self._run('prepare', {'AUTOPILOT_RELEASE_VERSION': '0.15.0', 'AUTOPILOT_RELEASE_TARGET': self.target})
        self.assertNotEqual(res.returncode, 0)

        # Fix agy, remove English release notes
        self._write('plugins/delegate/.antigravity-plugin/plugin.json', json.dumps({'name': 'delegate', 'version': '0.15.0'}) + '\n')
        (self.repo / 'docs/en/releases/v0.15.0.md').unlink()
        self._commit_all('missing en notes')
        res = self._run('prepare', {'AUTOPILOT_RELEASE_VERSION': '0.15.0', 'AUTOPILOT_RELEASE_TARGET': self.target})
        self.assertNotEqual(res.returncode, 0)

    def test_prepare_legacy_mode_delegates_to_release_prepare(self):
        legacy_log = self.base / 'legacy-prepare.log'
        fake_prepare = self.base / 'fake-release-prepare.sh'
        fake_prepare.write_text(
            '#!/bin/bash\n'
            f'printf "%s\\n" "$*" > {str(legacy_log)!r}\n'
            'echo \'{"status": "ready"}\'\n',
            encoding='utf-8',
        )
        fake_prepare.chmod(0o755)
        res = self._run('prepare', {
            'AUTOPILOT_VERSION': '0.16.0',
            'DELEGATE_RELEASE_PREPARE_SCRIPT': str(fake_prepare),
        })
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(legacy_log.read_text(encoding='utf-8').strip(), '0.16.0')
        self.assertIn('"status": "ready"', res.stdout)

        # Missing AUTOPILOT_VERSION in legacy mode fails
        res_missing = self._run('prepare', {'DELEGATE_RELEASE_PREPARE_SCRIPT': str(fake_prepare)})
        self.assertNotEqual(res_missing.returncode, 0)

    # ---- tag ----

    def test_tag_creates_annotated_tag_in_isolated_git_env(self):
        res = self._run('tag', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
            'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_CONFIG_GLOBAL': os.devnull,
        })
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn(f'tag=v0.15.0 target={self.target}', res.stdout)
        self.assertEqual(git(self.repo, 'cat-file', '-t', 'refs/tags/v0.15.0'), 'tag')
        self.assertEqual(git(self.repo, 'rev-parse', '--verify', 'refs/tags/v0.15.0^{commit}'), self.target)

    def test_tag_rejects_existing_tag_or_mismatch(self):
        git(self.repo, 'tag', '-a', 'v0.15.0', '-m', 'existing', self.target)
        existing_oid = git(self.repo, 'rev-parse', 'refs/tags/v0.15.0')
        res = self._run('tag', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        })
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(git(self.repo, 'rev-parse', 'refs/tags/v0.15.0'), existing_oid)

        res_head = self._run('tag', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': 'a' * 40,
        })
        self.assertNotEqual(res_head.returncode, 0)

        self._write('plugins/delegate/.claude-plugin/plugin.json', json.dumps({'name': 'delegate', 'version': '0.14.0'}) + '\n')
        self._commit_all('version mismatch')
        res_ver = self._run('tag', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        })
        self.assertNotEqual(res_ver.returncode, 0)

    # ---- install ----

    def test_install_updates_all_three_hosts_and_preserves_other_toml_sections(self):
        self._setup_hosts(version='0.14.0')
        # Simulate repo upgraded to 0.15.0 while hosts were at 0.14.0
        claude_log = self.base / 'claude.log'
        codex_log = self.base / 'codex.log'
        agy_log = self.base / 'agy.log'
        self._make_fake_cli('claude', claude_log)
        self._make_fake_cli('codex', codex_log)
        self._make_fake_cli('agy', agy_log)

        res = self._run('install', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        })
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn(f'tag=v0.15.0 target={self.target}', res.stdout)

        claude_calls = [json.loads(line) for line in claude_log.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(claude_calls, [
            ['plugin', 'marketplace', 'update', 'delegate-marketplace'],
            ['plugin', 'update', 'delegate@delegate-marketplace'],
        ])

        codex_calls = [json.loads(line) for line in codex_log.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(codex_calls, [
            ['plugin', 'marketplace', 'upgrade', 'delegate-marketplace'],
            ['plugin', 'add', 'delegate@delegate-marketplace'],
        ])

        codex_cfg = (self.home / '.codex/config.toml').read_text(encoding='utf-8')
        self.assertIn('[marketplaces.other-marketplace]\nsource_type = "git"\nsource = "https://github.com/example/other.git"\nref = "main"', codex_cfg)
        self.assertIn('[marketplaces.delegate-marketplace]\nsource_type = "git"\nsource = "https://github.com/haigeerlab/delegate-plugin.git"\nref = "v0.15.0"', codex_cfg)
        self.assertIn('[marketplaces.another-marketplace]\nsource_type = "local"\nref = "v9.9.9"', codex_cfg)

        agy_calls = [json.loads(line) for line in agy_log.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(agy_calls, [
            ['plugin', 'uninstall', 'delegate'],
            ['plugin', 'install', str(self.repo / 'plugins/delegate')],
        ])

    def test_install_resolves_local_bin_fallback_and_rejects_empty_home(self):
        # Empty home fails instead of silently succeeding
        res_empty = self._run('install', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        })
        self.assertNotEqual(res_empty.returncode, 0)

        # AGY only, CLI placed under ~/.local/bin/agy with stripped PATH
        (self.home / '.gemini/config/plugins/delegate/.antigravity-plugin').mkdir(parents=True, exist_ok=True)
        local_bin = self.home / '.local/bin'
        local_bin.mkdir(parents=True, exist_ok=True)
        agy_log = self.base / 'agy-local-bin.log'
        exe = local_bin / 'agy'
        exe.write_text(
            '#!/usr/bin/env python3\n'
            'import json, sys\n'
            f'with open({str(agy_log)!r}, "a", encoding="utf-8") as fh:\n'
            '    fh.write(json.dumps(sys.argv[1:]) + "\\n")\n',
            encoding='utf-8',
        )
        exe.chmod(0o755)

        res = self._run('install', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        }, clean_path=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        agy_calls = [json.loads(line) for line in agy_log.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(agy_calls, [
            ['plugin', 'uninstall', 'delegate'],
            ['plugin', 'install', str(self.repo / 'plugins/delegate')],
        ])

    # ---- verify & record ----

    def test_verify_validates_all_three_hosts_and_failures(self):
        claude_dir, codex_dir, agy_dir = self._setup_hosts(version='0.15.0', interface='1.9')
        res = self._run('verify', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        })
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn(f'tag=v0.15.0 target={self.target}', res.stdout)

        # 1. Wrong Claude version in installed_plugins.json
        installed_path = self.home / '.claude/plugins/installed_plugins.json'
        orig_installed = installed_path.read_text(encoding='utf-8')
        installed_path.write_text(orig_installed.replace('"version": "0.15.0"', '"version": "0.14.0"'), encoding='utf-8')
        self.assertNotEqual(self._run('verify', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        }).returncode, 0)
        installed_path.write_text(orig_installed, encoding='utf-8')

        # 2. Wrong Codex ref in config.toml
        codex_cfg = self.home / '.codex/config.toml'
        orig_cfg = codex_cfg.read_text(encoding='utf-8')
        codex_cfg.write_text(orig_cfg.replace('ref = "v0.15.0"', 'ref = "v0.14.0"'), encoding='utf-8')
        self.assertNotEqual(self._run('verify', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        }).returncode, 0)
        codex_cfg.write_text(orig_cfg, encoding='utf-8')

        # 3. Wrong Codex interface.json
        (codex_dir / 'interface.json').write_text(json.dumps({'interface': '1.8'}) + '\n', encoding='utf-8')
        self.assertNotEqual(self._run('verify', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        }).returncode, 0)
        (codex_dir / 'interface.json').write_text(json.dumps({'interface': '1.9'}) + '\n', encoding='utf-8')

        # 4. Wrong AGY plugin.json version
        (agy_dir / '.antigravity-plugin/plugin.json').write_text(
            json.dumps({'name': 'delegate', 'version': '0.14.0'}) + '\n', encoding='utf-8')
        self.assertNotEqual(self._run('verify', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        }).returncode, 0)
        (agy_dir / '.antigravity-plugin/plugin.json').write_text(
            json.dumps({'name': 'delegate', 'version': '0.15.0'}) + '\n', encoding='utf-8')

        # 5. Failing doctor script
        (claude_dir / 'scripts/review_doctor.py').write_text(FAIL_DOCTOR, encoding='utf-8')
        self.assertNotEqual(self._run('verify', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        }).returncode, 0)

    def test_record_writes_json_evidence_after_verify(self):
        self._setup_hosts(version='0.15.0', interface='1.9')
        res = self._run('record', {
            'AUTOPILOT_RELEASE_VERSION': '0.15.0',
            'AUTOPILOT_RELEASE_TARGET': self.target,
        })
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn(f'tag=v0.15.0 target={self.target}', res.stdout)
        self.assertIn('https://github.com/haigeerlab/delegate-plugin/releases/tag/v0.15.0', res.stdout)
        record_file = self.record_dir / 'v0.15.0.json'
        self.assertTrue(record_file.is_file())
        record = json.loads(record_file.read_text(encoding='utf-8'))
        self.assertEqual(record['version'], '0.15.0')
        self.assertEqual(record['tag'], 'v0.15.0')
        self.assertEqual(record['target'], self.target)
        self.assertEqual(record['interface'], '1.9')
        self.assertEqual(record['releaseUrl'], 'https://github.com/haigeerlab/delegate-plugin/releases/tag/v0.15.0')
        self.assertEqual(sorted(record['hosts'].keys()), ['agy', 'claude', 'codex'])


if __name__ == '__main__':
    unittest.main()
