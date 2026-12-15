#!/usr/bin/env python3
"""Claude review using native read-only CLI boundary and bounded process-group execution."""
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

from claude_review import execute
from review_context import write_snapshot
from review_execution import LIMIT, deadline, private_root
from review_result import base_report

DISALLOWED_AUTH_VARS = (
    'CLAUDE_CONFIG_DIR',
    'ANTHROPIC_API_KEY',
    'ANTHROPIC_AUTH_TOKEN',
    'CLAUDE_CODE_OAUTH_TOKEN',
    'CLAUDE_CODE_USE_BEDROCK',
    'CLAUDE_CODE_USE_VERTEX',
    'CLAUDE_CODE_USE_FOUNDRY',
)


class BoundaryError(Exception):
    pass


def executable(name, variable):
    value = os.environ.get(variable) or shutil.which(name)
    if not value:
        raise BoundaryError(name + '_cli_missing')
    path = Path(value)
    if not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
        raise BoundaryError('runtime_path_invalid')
    return path.resolve(strict=True)


def official_base_url(value):
    # Accept only the official Anthropic endpoint (matching Desktop injection) and refuse custom proxies.
    if not re.fullmatch(r'[!-~]+', value):
        return False
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return False
    return (
        parts.scheme == 'https' and parts.hostname == 'api.anthropic.com'
        and parts.username is None and parts.password is None and port in (None, 443)
        and parts.path in ('', '/') and not parts.query and not parts.fragment
        and '?' not in value and '#' not in value
    )


def native_temporary(context, prefix):
    root = private_root(context)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=root))


def _reap_process_group(process, *, initial_signal=signal.SIGTERM):
    if process is None or process.poll() is not None:
        return True
    for sig, wait_s in ((initial_signal, 4), (signal.SIGKILL, 2)):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            try:
                process.wait(timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                pass
            return process.poll() is not None
        except OSError:
            pass
        try:
            process.wait(timeout=wait_s)
            return True
        except subprocess.TimeoutExpired:
            continue
    return process.poll() is not None


def _run_cli(command, *, cwd, env, deadline_sec, stdin=None):
    process = None
    cancelled = None
    expired = False
    saved = {}

    def stop(signum, frame):
        nonlocal cancelled
        cancelled = signum

    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        saved[signum] = signal.signal(signum, stop)
    diagnostics = []
    cleanup = 'confirmed'
    raw_stdout = b''
    stderr_bytes = 0
    launcher_exit_code = None
    try:
        with tempfile.TemporaryFile() as input_file, tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
            if stdin is not None:
                input_file.write(stdin)
                input_file.flush()
                input_file.seek(0)
            process = subprocess.Popen(
                command, env=env, cwd=cwd,
                stdin=input_file if stdin is not None else subprocess.DEVNULL,
                stdout=output, stderr=errors, start_new_session=True,
            )
            expires = time.monotonic() + deadline_sec + 5
            overflow = False
            while process.poll() is None:
                overflow = any(os.fstat(stream.fileno()).st_size > LIMIT for stream in (output, errors))
                if cancelled or overflow or time.monotonic() >= expires:
                    expired = not cancelled and not overflow
                    if not _reap_process_group(process):
                        cleanup = 'unverified'
                    break
                time.sleep(0.02)
            launcher_exit_code = process.returncode
            overflow = overflow or any(os.fstat(stream.fileno()).st_size > LIMIT for stream in (output, errors))
            if overflow:
                diagnostics.append('output_limit')
            stderr_bytes = os.fstat(errors.fileno()).st_size
            output.seek(0)
            raw_stdout = output.read(LIMIT + 1)
            status = (
                'cancelled' if cancelled else
                'timed_out' if expired else
                'completed' if launcher_exit_code == 0 and not overflow else
                'failed'
            )
    except OSError:
        return {
            'execution_status': 'cancelled' if cancelled else 'timed_out' if expired else 'failed',
            'cleanup': 'confirmed' if _reap_process_group(process) else 'unverified',
            'stdout': b'',
            'backend_started': process is not None,
            'diagnostics': diagnostics,
            'execution_environment': 'native',
            'launcher_exit_code': launcher_exit_code,
            'stderr_bytes': stderr_bytes,
            'cancel_signal': cancelled,
        }
    finally:
        if not _reap_process_group(process):
            cleanup = 'unverified'
        for signum, handler in saved.items():
            signal.signal(signum, handler)
    return {
        'execution_status': status,
        'cleanup': cleanup,
        'stdout': raw_stdout,
        'backend_started': True,
        'diagnostics': diagnostics,
        'execution_environment': 'native',
        'launcher_exit_code': launcher_exit_code,
        'stderr_bytes': stderr_bytes,
        'cancel_signal': cancelled,
    }


class NativeRunner:
    def __init__(self, root, context):
        if os.environ.get('DELEGATE_CLAUDE_GUEST_CONFIG'):
            raise BoundaryError('guest_configuration_no_longer_supported')
        if any(os.environ.get(name) for name in DISALLOWED_AUTH_VARS):
            raise BoundaryError('native_authentication_environment_unverified')
        base_url = os.environ.get('ANTHROPIC_BASE_URL')
        if base_url and not official_base_url(base_url):
            raise BoundaryError('native_authentication_environment_unverified')
        self.claude = executable('claude', 'DELEGATE_CLAUDE_BIN')
        self.root = Path(root)
        self.context = context
        self.cancelled = None
        self.snapshot = self.root / 'snapshot'
        self.writable = self.root / 'writable'
        self.snapshot.mkdir(mode=0o700)
        self.writable.mkdir(mode=0o700)
        data = self.snapshot / 'data'
        data.mkdir(mode=0o700)
        write_snapshot(context, data)
        self.environment = os.environ.copy()
        for key in DISALLOWED_AUTH_VARS + ('ANTHROPIC_BASE_URL',):
            self.environment.pop(key, None)
        self.environment.update({
            'TMPDIR': str(self.writable),
            'CLAUDE_CODE_TMPDIR': str(self.writable),
            'PYTHONDONTWRITEBYTECODE': '1',
            'DELEGATE_REVIEW_DEPTH': '1',
            'DISABLE_AUTOUPDATER': '1',
            'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC': '1',
            'DISABLE_TELEMETRY': '1',
            'DISABLE_ERROR_REPORTING': '1',
            'ENABLE_CLAUDEAI_MCP_SERVERS': 'false',
            'CLAUDE_CODE_DISABLE_ARTIFACT': '1',
            'CLAUDE_CODE_SKIP_PROMPT_HISTORY': '1',
        })

    def runtime_preflight(self):
        return None

    def invoke(self, argv, *, deadline, stdin=None):
        if self.cancelled:
            return {
                'execution_status': 'cancelled',
                'cleanup': 'confirmed',
                'stdout': b'',
                'backend_started': False,
                'diagnostics': [],
                'execution_environment': 'native',
            }
        command = list(argv)
        if '-p' in command and '--settings' in command:
            from claude_review import SETTINGS
            idx = command.index('--settings') + 1
            settings = dict(SETTINGS, permissions={'blockReadsOutsideWorkingDirectories': True})
            command[idx] = json.dumps(settings, separators=(',', ':'))
        result = _run_cli(command, cwd=self.snapshot, env=self.environment, deadline_sec=deadline, stdin=stdin)
        self.cancelled = result.get('cancel_signal')
        return result


def native_review(args, context):
    root = None
    report = None
    try:
        if not context['files']:
            raise BoundaryError('review_scope_unavailable')
        root = native_temporary(context, 'delegate-native.')
        runner = NativeRunner(root, context)
        runner.runtime_preflight()
        report = execute(str(runner.claude), args, context, runner.invoke, timeout=deadline())
        report['execution_environment'] = 'native'
        report['cleanup_scope'] = 'process_group'
        state = report['execution_status']
        status = (
            0 if state == 'completed' else
            124 if state == 'timed_out' else
            128 + runner.cancelled if state == 'cancelled' and runner.cancelled else
            130 if state == 'cancelled' else
            127 if state == 'conditions_missing' else 1
        )
        return report, status
    except (BoundaryError, OSError, ValueError) as error:
        code = str(error) if isinstance(error, BoundaryError) else 'native_environment_unavailable'
        state = {'runtime_cancelled': 'cancelled', 'runtime_timed_out': 'timed_out'}.get(code, 'conditions_missing')
        report = base_report('claude-code', {
            'execution_status': state,
            'backend_started': False,
            'execution_environment': 'native',
            'cleanup': 'unverified' if code == 'runtime_cleanup_unverified' else 'confirmed',
            'diagnostics': [code],
        }, context, args.model)
        return report, 124 if state == 'timed_out' else 130 if state == 'cancelled' else 127
    finally:
        if root is not None:
            if report is not None and report['cleanup'] == 'unverified':
                report['retained_control'] = str(root)
            else:
                shutil.rmtree(root)
