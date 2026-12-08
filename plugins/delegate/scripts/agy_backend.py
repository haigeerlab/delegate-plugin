#!/usr/bin/env python3
"""Antigravity (agy) preflight check and bounded read-only review execution."""
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

import backend
from claude_review import unique_object
from review_context import write_snapshot
from review_execution import (
    LIMIT,
    deadline,
    finalize_review_code,
    inline_prompt,
    private_root,
    run_bounded_command,
)
from review_result import ResultError, base_report, conclude, content_result, schema_for_context

SCRIPTS = Path(__file__).resolve().parent
VERSION_RE = re.compile(r'\b(\d+\.\d+\.\d+(?:[-+][A-Za-z0-9._-]+)?)\b')
REQUIRED_HELP_FLAGS = ('--output-format', '--json-schema', '--mode', '--sandbox', '--conversation')


def resolve_binary():
    """Return (path, None) or (None, diagnostic_code)."""
    override = os.environ.get('DELEGATE_AGY_BIN')
    if override is not None and override != '':
        target = Path(override)
        if not target.is_absolute():
            return None, 'agy_cli_invalid'
        try:
            info = target.stat()
        except OSError:
            return None, 'agy_cli_invalid'
        if not stat.S_ISREG(info.st_mode) or not os.access(str(target), os.X_OK):
            return None, 'agy_cli_invalid'
        return str(target), None
    found = shutil.which('agy')
    if not found:
        return None, 'agy_cli_missing'
    return found, None


def check_detailed():
    """Model-free readiness check for agy CLI without modifying host state or calling models."""
    agy_bin, diagnostic = resolve_binary()
    if not agy_bin:
        hint = ('环境变量 DELEGATE_AGY_BIN 必须是存在的绝对可执行路径'
                if diagnostic == 'agy_cli_invalid'
                else '找不到 agy；请安装 Antigravity CLI 或确认 PATH / DELEGATE_AGY_BIN')
        return 127, hint, diagnostic
    env = os.environ.copy()
    stage = 'agy_version_probe'
    try:
        version_status, version_output = backend.probe_cli([agy_bin, '--version'], env)
        version_text = version_output.decode('utf-8', 'replace')
        match = VERSION_RE.search(version_text)
        if version_status != 0 or not match:
            return 127, 'agy 无法运行（--version 失败）：请检查 Antigravity CLI 安装后重试', stage + '_failed'
        stage = 'agy_help_probe'
        help_status, help_output = backend.probe_cli([agy_bin, '--help'], env)
    except (OSError, subprocess.TimeoutExpired) as error:
        code = stage + ('_timeout' if isinstance(error, subprocess.TimeoutExpired) else '_unavailable')
        return 127, 'AGY 版本或参数探测失败或超时；请运行 agy --version 和 agy --help', code
    if help_status != 0:
        return 127, 'agy --help 失败；请检查 Antigravity CLI 状态后重试', 'agy_help_probe_failed'
    help_text = help_output.decode('utf-8', 'replace')
    missing_flags = [flag for flag in REQUIRED_HELP_FLAGS if flag not in help_text]
    if missing_flags:
        return 127, 'agy CLI 缺少必需非交互参数（%s）；请升级 Antigravity CLI' % ', '.join(missing_flags), 'agy_flags_unsupported'
    return 0, 'AGY 基础条件可用（%s；未验证远端连接、登录或额度）' % match.group(1), None


def parse_json_output(raw_events):
    """Parse agy --output-format json output (single JSON object or last JSON line)."""
    if len(raw_events) > LIMIT:
        raise ValueError('output_limit')
    text = raw_events.decode('utf-8', 'strict').strip()
    if not text:
        raise ValueError('empty_output')
    try:
        parsed = json.loads(text, object_pairs_hook=unique_object)
        if isinstance(parsed, dict):
            return parsed
    except ValueError:
        pass
    for line in reversed([item.strip() for item in text.splitlines() if item.strip()]):
        try:
            parsed = json.loads(line, object_pairs_hook=unique_object)
        except ValueError:
            continue
        if isinstance(parsed, dict):
            return parsed
    raise ValueError('invalid_json')


def extract_usage(payload):
    raw_usage = payload.get('usage')
    if not isinstance(raw_usage, dict):
        return {}
    mapping = (
        ('input_tokens', 'input_tokens'),
        ('output_tokens', 'output_tokens'),
        ('cache_read_tokens', 'cached_input_tokens'),
        ('thinking_tokens', 'reasoning_output_tokens'),
    )
    values = {}
    for src, dst in mapping:
        val = raw_usage.get(src)
        if type(val) is int and val >= 0:
            values[dst] = val
    return values


def agy_review(args, context):
    review_input = inline_prompt(args.task, context, limit_code='agy_inline_input_limit')
    status, _, diagnostic = check_detailed()
    execution = {
        'execution_status': 'conditions_missing',
        'cleanup': 'confirmed',
        'backend_started': False,
        'execution_environment': 'native',
        'diagnostics': [],
    }
    if status:
        execution['diagnostics'] = ['agy_preflight_failed', diagnostic]
        return base_report('agy', execution, context, args.model), 127 if status == 127 else 1

    agy_bin, _ = resolve_binary()
    root = private_root(context)
    with tempfile.TemporaryDirectory(prefix='delegate-review-agy.', dir=root) as temporary:
        run_dir = Path(temporary)
        snapshot = run_dir / 'snapshot'
        snapshot.mkdir(mode=0o700)
        data = snapshot / 'data'
        data.mkdir(mode=0o700)
        write_snapshot(context, data)
        schema_path, prompt_path = run_dir / 'schema.json', run_dir / 'prompt.txt'
        schema_path.write_text(json.dumps(schema_for_context(context)), encoding='utf-8')
        schema_path.chmod(0o600)
        prompt_path.write_text(review_input, encoding='utf-8')
        prompt_path.chmod(0o600)

        environment = os.environ.copy()
        environment['DELEGATE_REVIEW_DEPTH'] = '1'
        # Do not pass --disable-slash-commands together with --mode plan: agy warns that --mode plan is ignored.
        command = [
            sys.executable, '-B', str(SCRIPTS / 'run_codex.py'), str(deadline()),
            agy_bin, '--mode', 'plan', '--sandbox', '--output-format', 'json',
            '--json-schema', str(schema_path),
        ]
        if args.model:
            command.extend(('--model', args.model))
        if args.effort:
            command.extend(('--effort', args.effort))

        raw_events, code, _, _ = run_bounded_command(
            command, cwd=snapshot, env=environment, stdin_path=prompt_path, execution=execution
        )
        if raw_events is None:
            execution['diagnostics'].append('agy_execution_failed')
            report = base_report('agy', execution, context, args.model)
        else:
            values = {}
            try:
                payload = parse_json_output(raw_events)
                if payload.get('status') != 'SUCCESS':
                    execution['diagnostics'].append('agy_turn_failed')
                    raise ValueError('agy_turn_failed')
                values = extract_usage(payload)
                answer_obj = payload.get('structured_output')
                if not isinstance(answer_obj, dict):
                    resp = payload.get('response')
                    if isinstance(resp, str) and resp.strip():
                        answer_obj = json.loads(resp.strip(), object_pairs_hook=unique_object)
                content, verified = content_result(answer_obj, context)
                report = base_report('agy', execution, context, args.model)
                report.update(content)
                conclude(report, verified)
            except (OSError, ValueError, UnicodeError, ResultError) as error:
                if 'agy_result_invalid' not in execution['diagnostics']:
                    execution['diagnostics'].append('agy_result_invalid')
                if isinstance(error, ResultError):
                    execution['diagnostics'].append(str(error))
                if execution['execution_status'] == 'completed':
                    execution['execution_status'] = 'failed'
                report = base_report('agy', execution, context, args.model)
            if values:
                report['usage'] = values

    report['cleanup_scope'] = 'agy_process_group'
    report['limitations'].append('AGY uses process-group cleanup; detached descendants are not proven absent.')
    return report, finalize_review_code(report, code)
