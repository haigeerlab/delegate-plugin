#!/usr/bin/env python3
"""Regression coverage for Antigravity (AGY) manifest, hooks, skills and root resolution."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--root', default=str(Path(__file__).resolve().parents[3]))
arguments, remaining = parser.parse_known_args()
ROOT = Path(arguments.root).resolve()
PLUGIN = ROOT / 'plugins/delegate'
sys.argv = [sys.argv[0]] + remaining

ALLOWED_AGY_MANIFEST_FIELDS = frozenset({
    'name', 'displayName', 'version', 'description', 'author',
    'homepage', 'repository', 'logo', 'suggestedPrompts', 'disabled',
})
EXPECTED_SKILLS = ('delegate-routing', 'delegate-doctor', 'delegate-review', 'delegate-run', 'delegate-help')


def parse_simple_frontmatter(text):
    """Parse YAML frontmatter header conservatively for required name and description."""
    match = re.match(r'\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)', text, re.S)
    if not match:
        raise ValueError('missing YAML frontmatter')
    data = {}
    for lineno, raw in enumerate(match.group(1).splitlines(), 2):
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        if raw.startswith('\t') or raw.startswith(' '):
            raise ValueError('unexpected indentation or tab at line %d' % lineno)
        if ':' not in raw:
            raise ValueError('expected key: value at line %d' % lineno)
        key, rest = raw.split(':', 1)
        key = key.strip()
        value = rest.strip()
        if not key or key in data:
            raise ValueError('invalid or duplicate key %r at line %d' % (key, lineno))
        if (value.startswith('"') and value.endswith('"') and len(value) >= 2) or (
                value.startswith("'") and value.endswith("'") and len(value) >= 2):
            value = value[1:-1]
        elif ': ' in value or value.endswith(':'):
            raise ValueError('plain value contains ": " at line %d' % lineno)
        data[key] = value
    return data


def valid_agy_session_start_output(payload):
    if not isinstance(payload, dict):
        return False
    if payload == {}:
        return True
    if set(payload) != {'injectSteps'} or not isinstance(payload['injectSteps'], list):
        return False
    for step in payload['injectSteps']:
        if not isinstance(step, dict) or 'systemMessage' not in step:
            return False
        nested = step['systemMessage']
        if not isinstance(nested, dict) or not isinstance(nested.get('systemMessage'), str):
            return False
    return True


class AgySupportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='delegate-agy-test.')
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        shutil.copy2(PLUGIN / 'tests/stub-codex', self.bin / 'codex')
        (self.bin / 'codex').chmod(0o755)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.auth_file = self.base / 'auth.json'
        self.auth_file.write_text('{}\n', encoding='utf-8')
        self.calls = self.base / 'calls.jsonl'
        self.tmpdir = self.base / 'tmp'
        self.tmpdir.mkdir()
        self.env = dict(
            os.environ,
            HOME=str(self.home),
            TMPDIR=str(self.tmpdir),
            PATH=str(self.bin) + ':' + str(Path(sys.executable).parent) + ':/usr/bin:/bin',
            CODEX_AUTH_FILE=str(self.auth_file),
            STUB_CALL_LOG=str(self.calls),
            STUB_VERSION_EXIT='0',
            PYTHONDONTWRITEBYTECODE='1',
        )
        self.env.pop('CLAUDE_PLUGIN_ROOT', None)
        self.env.pop('PLUGIN_ROOT', None)

    def test_antigravity_manifest_schema_and_version_match(self):
        claude_manifest = json.loads((PLUGIN / '.claude-plugin/plugin.json').read_text(encoding='utf-8'))
        agy_path = PLUGIN / '.antigravity-plugin/plugin.json'
        self.assertTrue(agy_path.is_file(), 'missing plugins/delegate/.antigravity-plugin/plugin.json')
        agy_manifest = json.loads(agy_path.read_text(encoding='utf-8'))
        self.assertLessEqual(set(agy_manifest), ALLOWED_AGY_MANIFEST_FIELDS)
        self.assertNotIn('license', agy_manifest)
        self.assertEqual(agy_manifest.get('name'), claude_manifest['name'])
        self.assertEqual(agy_manifest.get('version'), claude_manifest['version'])
        self.assertTrue(isinstance(agy_manifest.get('description'), str) and agy_manifest['description'].strip())

    def test_root_hooks_json_matches_agy_contract(self):
        root_hooks_path = PLUGIN / 'hooks.json'
        self.assertTrue(root_hooks_path.is_file(), 'missing plugins/delegate/hooks.json')
        root_hooks = json.loads(root_hooks_path.read_text(encoding='utf-8'))
        self.assertIsInstance(root_hooks, dict)
        self.assertTrue(root_hooks)
        self.assertNotIn('hooks', root_hooks, 'AGY hooks.json top-level keys must be hook names, not "hooks"')
        handlers = []
        for hook_name, spec in root_hooks.items():
            self.assertIsInstance(hook_name, str)
            self.assertIsInstance(spec, dict)
            self.assertNotIn('UserPromptSubmit', spec)
            if 'SessionStart' in spec:
                self.assertIsInstance(spec['SessionStart'], list)
                for entry in spec['SessionStart']:
                    self.assertIsInstance(entry, dict)
                    self.assertNotIn('matcher', entry, 'AGY SessionStart must be a flat handler array without matcher')
                    self.assertNotIn('hooks', entry, 'AGY SessionStart must be a flat handler array without hooks wrapper')
                    self.assertIn('command', entry)
                    self.assertNotIn('CLAUDE_PLUGIN_ROOT', entry['command'])
                    handlers.append(entry)
        self.assertTrue(handlers, 'AGY hooks.json must define a SessionStart handler')
        self.assertTrue(any('./hooks/detect.sh' in h['command'] for h in handlers))
        # Preserve Claude Code hooks/hooks.json unchanged.
        claude_hooks = json.loads((PLUGIN / 'hooks/hooks.json').read_text(encoding='utf-8'))
        self.assertIn('SessionStart', claude_hooks['hooks'])

    def test_agy_session_start_outputs_valid_json_and_preserves_claude_mode(self):
        root_hooks = json.loads((PLUGIN / 'hooks.json').read_text(encoding='utf-8'))
        command = next(iter(root_hooks.values()))['SessionStart'][0]['command']
        agy_stdin = json.dumps({
            'conversationId': 'conv-001',
            'workspacePaths': [str(self.base)],
            'hookEventName': 'SessionStart',
            'cwd': str(self.base),
        })

        # Available Codex: writes cache, outputs valid AGY JSON ({}).
        res = subprocess.run(['/bin/sh', '-c', command], cwd=str(PLUGIN), input=agy_stdin,
                             env=dict(self.env, PLUGIN_ROOT=str(PLUGIN)), capture_output=True, text=True, timeout=10)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stderr, '')
        payload = json.loads(res.stdout)
        self.assertTrue(valid_agy_session_start_output(payload), res.stdout)
        self.assertTrue((self.tmpdir / 'delegate/detection.json').is_file())

        # Missing Codex: still exits 0 and outputs valid AGY JSON ({}).
        no_codex_tmp = self.base / 'tmp-no-codex'
        no_codex_tmp.mkdir()
        no_codex_env = dict(self.env, TMPDIR=str(no_codex_tmp),
                            PATH=str(Path(sys.executable).parent) + ':/usr/bin:/bin')
        res = subprocess.run(['/bin/sh', '-c', command], cwd=str(PLUGIN), input=agy_stdin,
                             env=no_codex_env, capture_output=True, text=True, timeout=10)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(valid_agy_session_start_output(json.loads(res.stdout)), res.stdout)

        # Unwritable cache dir: still exits 0 and outputs valid AGY JSON ({}).
        ro_tmp = self.base / 'tmp-ro'
        ro_tmp.mkdir()
        ro_tmp.chmod(0o500)
        try:
            res = subprocess.run(['/bin/sh', '-c', command], cwd=str(PLUGIN), input=agy_stdin,
                                 env=dict(self.env, TMPDIR=str(ro_tmp)), capture_output=True, text=True, timeout=10)
        finally:
            ro_tmp.chmod(0o700)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(valid_agy_session_start_output(json.loads(res.stdout)), res.stdout)

        # Missing python3 fallback in detect.sh: still exits 0 and outputs {}.
        res = subprocess.run(['/bin/sh', '-c', command], cwd=str(PLUGIN), input=agy_stdin,
                             env={'PATH': '/nonexistent', 'TMPDIR': str(self.tmpdir)},
                             capture_output=True, text=True, timeout=10)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout), {})

        # Claude/Codex --session-start keeps zero stdout.
        claude_res = subprocess.run(['/bin/bash', str(PLUGIN / 'hooks/detect.sh'), '--session-start'],
                                    cwd=str(PLUGIN), env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(claude_res.returncode, 0)
        self.assertEqual(claude_res.stdout, '')

    def test_detect_identity_reads_antigravity_manifest_fallback(self):
        copy_root = self.base / 'agy-only-plugin'
        (copy_root / '.antigravity-plugin').mkdir(parents=True)
        (copy_root / 'hooks').mkdir()
        shutil.copy2(PLUGIN / '.antigravity-plugin/plugin.json', copy_root / '.antigravity-plugin/plugin.json')
        shutil.copy2(PLUGIN / 'hooks/detect.py', copy_root / 'hooks/detect.py')
        out = subprocess.run(
            [sys.executable, '-B', '-c',
             'import json, sys; sys.path.insert(0, sys.argv[1]); import detect; print(json.dumps(detect.identity()))',
             str(copy_root / 'hooks')],
            env=self.env, capture_output=True, text=True, timeout=10, check=True,
        )
        ident = json.loads(out.stdout)
        expected_version = json.loads((PLUGIN / '.antigravity-plugin/plugin.json').read_text(encoding='utf-8'))['version']
        self.assertEqual(ident['pluginVersion'], expected_version)

    def test_skills_exist_parse_and_avoid_claude_only_root(self):
        for skill_name in EXPECTED_SKILLS:
            path = PLUGIN / 'skills' / skill_name / 'SKILL.md'
            self.assertTrue(path.is_file(), 'missing skill: %s' % path)
            text = path.read_text(encoding='utf-8')
            meta = parse_simple_frontmatter(text)
            self.assertEqual(meta.get('name'), skill_name)
            self.assertTrue(isinstance(meta.get('description'), str) and meta['description'].strip())
            if skill_name != 'delegate-routing':
                self.assertIn('PLUGIN_ROOT', text, '%s must support PLUGIN_ROOT' % skill_name)
                self.assertIn('.gemini/config/plugins/delegate', text,
                              '%s must support ~/.gemini/config/plugins/delegate fallback' % skill_name)
                self.assertTrue('--backend agy' in text or '|agy' in text,
                                '%s must document AGY backend support' % skill_name)

        run_ref = (PLUGIN / 'references/run.md').read_text(encoding='utf-8')
        self.assertIn('PLUGIN_ROOT', run_ref)
        self.assertIn('.gemini/config/plugins/delegate', run_ref)

    def test_entrypoints_run_with_plugin_root_only_and_support_backend_agy(self):
        env = dict(self.env, PLUGIN_ROOT=str(PLUGIN))
        help_res = subprocess.run(
            ['/bin/bash', '-c', '"${PLUGIN_ROOT}/scripts/delegate-exec.sh" --help'],
            cwd=str(self.base), env=env, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(help_res.returncode, 0, help_res.stderr)
        self.assertIn('review', help_res.stdout)

        doc_res = subprocess.run(
            ['/bin/bash', '-c', 'python3 -B "${PLUGIN_ROOT}/scripts/review_doctor.py" --reviewers --json'],
            cwd=str(self.base), env=env, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(doc_res.returncode, 0, doc_res.stderr)
        self.assertEqual(json.loads(doc_res.stdout)['schema'], 'delegate.reviewers/v1')

        sys.path.insert(0, str(PLUGIN / 'scripts'))
        import delegate_capabilities
        self.assertEqual(set(delegate_capabilities.BACKENDS), {'codex', 'claude-code', 'agy'})
        for subcommand in ('review', 'run'):
            bad = subprocess.run(
                ['/bin/bash', str(PLUGIN / 'scripts/delegate-exec.sh'), subcommand, '--backend', 'bogus', 'check'],
                cwd=str(self.base), env=env, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(bad.returncode, 64)
        repo = self.base / 'sample-repo'
        repo.mkdir(exist_ok=True)
        for git_cmd in (
            ['git', 'init', '-q'],
            ['git', 'config', 'user.email', 'test@example.invalid'],
            ['git', 'config', 'user.name', 'Test'],
        ):
            subprocess.run(git_cmd, cwd=repo, check=True)
        (repo / 'a.txt').write_text('ok\n', encoding='utf-8')
        subprocess.run(['git', 'add', 'a.txt'], cwd=repo, check=True)
        subprocess.run(['git', 'commit', '-qm', 'init'], cwd=repo, check=True)
        agy_dry = subprocess.run(
            ['/bin/bash', str(PLUGIN / 'scripts/delegate-exec.sh'), 'review', '--backend', 'agy', '--dry-run', '--paths', 'a.txt', 'check'],
            cwd=str(repo), env=env, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(agy_dry.returncode, 0, agy_dry.stderr)
        self.assertEqual(json.loads(agy_dry.stdout)['backend'], 'agy')

        foreign_env = dict(self.env, PLUGIN_ROOT=str(self.base), CLAUDE_PLUGIN_ROOT=str(PLUGIN))
        resolve_res = subprocess.run(
            ['/bin/bash', '-c',
             'DELEGATE_ROOT="${PLUGIN_ROOT:-}"\n'
             '[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${CLAUDE_PLUGIN_ROOT:-}"\n'
             '[ -f "${DELEGATE_ROOT}/scripts/delegate-exec.sh" ] || DELEGATE_ROOT="${HOME}/.gemini/config/plugins/delegate"\n'
             '"${DELEGATE_ROOT}/scripts/delegate-exec.sh" --help'],
            cwd=str(self.base), env=foreign_env, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(resolve_res.returncode, 0, resolve_res.stderr)
        self.assertIn('review', resolve_res.stdout)


if __name__ == '__main__':
    unittest.main()
