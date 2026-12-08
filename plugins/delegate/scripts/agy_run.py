#!/usr/bin/env python3
"""Antigravity (agy) general delegated execution runner (interfaces 1.3-1.9)."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

import agy_backend
import run_events
import run_rules
import run_state

SCRIPTS = Path(__file__).resolve().parent
PREAMBLE_RO = (
    '【非交互委托】没有人能回答你的提问或确认请求，也不会有后续轮次。不要先出方案等确认，直接做到底，'
    '并把完整结论写进最终答复。沙箱是只读的：不要修改文件、不要提交、不要启动服务、不要做任务之外的网络访问。'
)
PREAMBLE_RW = (
    '【非交互委托】没有人能回答你的提问或确认请求，也不会有后续轮次。不要先出方案等确认，直接做到底，'
    '并把完整结论写进最终答复。沙箱允许写入当前工作目录：可以修改文件，但不要提交、不要推送、不要做任务之外的网络访问。'
)
WRAPUP_PROMPT = (
    '【收尾】本次运行已到期被中止。不要再执行任何命令，也不要继续做任务。只写进度：'
    '第一行以 `TIME_UP:` 开头，后面写已完成的步骤及结果、做到一半的步骤（如有）、下一步应从哪里开始。'
)


def _open_private_file(path, mode='wb'):
    write_flag = os.O_APPEND if 'a' in mode else os.O_TRUNC
    flags = os.O_WRONLY | os.O_CREAT | write_flag | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(str(path), flags, 0o600)
    return os.fdopen(fd, mode) if 'b' in mode else os.fdopen(fd, mode, encoding='utf-8')


def _git_stdout(repo, *args):
    res = subprocess.run(
        ['git', '-C', str(repo), *args],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    return res.returncode, res.stdout


def _source_label(value, source):
    if source == 'host_default':
        return '宿主默认'
    if source == 'config':
        return '%s（delegate 配置）' % value
    if source == 'resumed':
        return '%s（沿用原会话）' % (value or '宿主默认')
    return '%s（点名）' % value


def _timeout_budget(explicit_timeout):
    if explicit_timeout is not None:
        return int(explicit_timeout)
    try:
        seconds = int(os.environ.get('DELEGATE_TIMEOUT_SECONDS', '540'))
    except ValueError:
        seconds = 540
    return min(seconds, 540) if seconds > 0 else 540


def _build_prompt(args, rules_section, t0, main_seconds, threshold_seconds):
    preamble = PREAMBLE_RW if args.write else PREAMBLE_RO
    task_text = (rules_section + '\n\n' + args.task) if rules_section else args.task
    if args.resume is not None or args.continue_from is not None:
        if args.continue_from is not None:
            prompt = (
                '【下一个任务】%s\n\n'
                '上一个任务已经结束。请在本会话里接着做这个新任务，沿用之前的约定：'
                '先做不受待定决策影响的部分；需要用户拍板时，最终答复第一行以 `NEED_USER:` 开头。' % args.task
            )
        else:
            prompt = (
                '【用户答复】%s\n\n'
                '请按上次约定继续：先做不受待定决策影响的任务；还需要用户拍板时，'
                '最终答复第一行以 `NEED_USER:` 开头。' % args.task
            )
        if rules_section:
            prompt = rules_section + '\n\n' + prompt
    elif args.resumable:
        tail = preamble.split('并把完整结论写进最终答复。', 1)[1]
        prompt = (
            '【可续跑委托】你的最终答复会转给用户；用户答复后，会带着答复在本会话里接着跑。'
            '先做不受待定决策影响的任务，碰到需要用户拍板的决策（规格没覆盖的取舍、测试改不红、高风险不可逆操作）再停。'
            '要停时，最终答复第一行以 `NEED_USER:` 开头，后面写要问用户的问题，再写已完成的进度和可选项；'
            '不需要用户时照常做到底，第一行不要写 `NEED_USER:`。' + tail + '\n\n' + task_text
        )
    else:
        prompt = preamble + '\n\n' + task_text

    if args.strict:
        strict_ask = '需要用户拍板时写 `NEED_USER:`；' if args.resumable else ''
        prompt += (
            '\n\n【结束标记】最终答复的第一行必须以下列标记之一开头：做完了写 `DONE:`，后面接一句总结；'
            + strict_ask + '到了时间预算写 `TIME_UP:`。这一要求优先于项目 AGENTS.md 或其他文件里的格式要求。'
        )

    prompt += (
        '\n\n【时间预算】本次运行开始于 epoch 秒 %s，%s 秒后会被强制中止，中止时不保留未写出的答复。'
        '需要判断用时就运行 `date +%%s`。已用时达到 %s 秒后，不要再开始新的步骤，也不要启动预计会跨过期限的长命令，'
        '立即给出最终答复：第一行以 `TIME_UP:` 开头，后面写已完成的进度、做到一半的步骤（如有）、下一步应从哪里开始。'
        % (t0, main_seconds, threshold_seconds)
    )
    return prompt


def _prepare_tmp_root():
    tmp_root = Path(os.environ.get('TMPDIR') or '/tmp') / 'delegate'
    if tmp_root.is_symlink():
        print('delegate: 日志目录不能是软链接。', file=sys.stderr)
        return None
    try:
        tmp_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        tmp_root.chmod(0o700)
    except OSError:
        return None
    return tmp_root


def _unique_run_id(tmp_root):
    base = time.strftime('%Y%m%d%H%M%S') + '.%d' % os.getpid()
    if not (tmp_root / (base + '.log')).exists():
        return base
    suffix = 1
    while (tmp_root / ('%s%02d.log' % (base, suffix))).exists():
        suffix += 1
    return '%s%02d' % (base, suffix)


def _extract_response(events_path):
    try:
        raw = Path(events_path).read_bytes()
        payload = agy_backend.parse_json_output(raw)
    except (OSError, ValueError, UnicodeError):
        return None, 'invalid'
    if payload.get('status') != 'SUCCESS':
        return None, 'failed'
    text = payload.get('response')
    if not isinstance(text, str) or not text:
        return None, 'empty'
    return text, 'ok'


def _emit_git_acceptance(repo_root, baseline_head, baseline_changes, stream):
    print('\ngit 验收（成功或失败均须查看；失败不会自动回滚）：', file=stream)
    print('基线 HEAD：%s' % baseline_head, file=stream)
    print('跑之前工作区已有 %s 个未提交变更' % baseline_changes, file=stream)
    for label, git_args in (
        ('git status --short：', ('status', '--short')),
        ('git diff --stat：', ('diff', '--stat')),
        ('git diff --cached --stat：', ('diff', '--cached', '--stat')),
    ):
        print(label, file=stream)
        _, out = _git_stdout(repo_root, *git_args)
        if out:
            stream.write(out if out.endswith('\n') else out + '\n')


def _tail_log(path):
    try:
        data = Path(path).read_bytes()
    except OSError:
        return ''
    tail = data[-16384:].decode('utf-8', 'replace').splitlines()
    return '\n'.join(tail[-40:])


def _run_subprocess(command, cwd, env, prompt_text, events_path, log_path, cleanup_path):
    interrupted_sig = None
    process = None
    saved = {}

    def handle_signal(signum, frame):
        nonlocal interrupted_sig
        interrupted_sig = signum

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        saved[sig] = signal.signal(sig, handle_signal)

    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', delete=True) as prompt_file:
            prompt_file.write(prompt_text)
            prompt_file.flush()
            with open(prompt_file.name, 'rb') as stdin_h, \
                    _open_private_file(events_path, 'wb') as out_h, \
                    _open_private_file(log_path, 'wb') as err_h:
                process = subprocess.Popen(
                    command, cwd=str(cwd), env=env, stdin=stdin_h, stdout=out_h, stderr=err_h
                )
                while process.poll() is None:
                    if interrupted_sig is not None:
                        print('delegate: 委托被中断，正在停止执行进程组；失败不会自动回滚。', file=sys.stderr)
                        process.terminate()
                        try:
                            process.wait(timeout=15)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            try:
                                process.wait(timeout=2)
                                line = 'delegate: 执行进程超时未退出，已强制结束（PID=%d），其后代可能残留。\n' % process.pid
                            except subprocess.TimeoutExpired:
                                line = 'delegate: 执行进程未能回收，PID=%d\n' % process.pid
                            with _open_private_file(cleanup_path, 'a') as clean_h:
                                clean_h.write(line)
                        return 128 + interrupted_sig, True
                    time.sleep(0.05)
                if interrupted_sig is not None:
                    return 128 + interrupted_sig, True
                return process.returncode, False
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        for sig, prev in saved.items():
            signal.signal(sig, prev)


def run(args, *, model_source='host_default', effort_source='host_default'):
    if os.environ.get('DELEGATE_REVIEW_DEPTH', '0') != '0':
        print('delegate: recursive delegation is not supported.', file=sys.stderr)
        return 64

    rules_section = ''
    if args.rules_file is not None:
        text, _, reason = run_rules.read(args.rules_file)
        if reason:
            print('delegate: rules file not usable\n' + reason, file=sys.stderr)
            return 64
        rules_section = run_rules.section(text)

    auth_path, auth_sha = '', ''
    if args.authorized_by is not None:
        if not args.write:
            print('delegate: --authorized-by requires --write', file=sys.stderr)
            return 64
        granted, reason = run_state.authorization_file(args.authorized_by)
        if granted is None:
            print('delegate: authorization file not usable\n' + reason, file=sys.stderr)
            return 64
        auth_path, auth_sha = granted['path'], granted['sha256']

    rc_wt, out_wt = _git_stdout(Path.cwd(), 'rev-parse', '--is-inside-work-tree')
    if rc_wt != 0 or out_wt.strip() != 'true':
        print('delegate: 当前目录不是 Git 工作区；请进入业务 Git 项目后重试。', file=sys.stderr)
        return 64
    rc_root, out_root = _git_stdout(Path.cwd(), 'rev-parse', '--show-toplevel')
    if rc_root != 0 or not out_root.strip():
        print('delegate: 当前目录不是 Git 工作区；请进入业务 Git 项目后重试。', file=sys.stderr)
        return 64
    repo_root = out_root.strip()

    tmp_root = _prepare_tmp_root()
    if tmp_root is None:
        return 1

    resume_id = args.continue_from if args.continue_from is not None else args.resume
    resume_given = resume_id is not None
    kind = 'continue' if args.continue_from is not None else ('resume' if args.resume is not None else 'run')
    session_id = ''
    resumable = bool(args.resumable)
    model = args.model or ''
    effort = args.effort or ''
    parent_run_id = ''

    if resume_given:
        parent_run_id = resume_id
        check_mode = 'continue' if args.continue_from is not None else 'resume'
        reason, state = run_state.check_resume(
            str(tmp_root), resume_id, repo_root, args.write, check_mode, auth_sha or None, backend='agy'
        )
        if reason:
            print('delegate: ' + reason, file=sys.stderr)
            return 64
        session_id = state['sessionId']
        model = state.get('model') or ''
        effort = state.get('effort') or ''
        resumable = True
        model_source = 'resumed'
        effort_source = 'resumed'
    else:
        if not model:
            model_source = 'host_default'
        if not effort:
            effort_source = 'host_default'

    status, reason, _ = agy_backend.check_detailed()
    if status != 0:
        print('delegate: ' + reason, file=sys.stderr)
        return status
    agy_bin, _ = agy_backend.resolve_binary()

    if resume_given:
        if not run_state.claim_resume(str(tmp_root), resume_id):
            print('delegate: run already resumed', file=sys.stderr)
            return 64

    timeout_seconds = _timeout_budget(args.timeout)
    wrapup_seconds, main_seconds, threshold_seconds = run_state.deadlines(timeout_seconds)
    run_id = _unique_run_id(tmp_root)
    answer_path = tmp_root / (run_id + '.answer')
    log_path = tmp_root / (run_id + '.log')
    events_path = tmp_root / (run_id + '.events.jsonl')
    cleanup_path = tmp_root / (run_id + '.cleanup')
    baseline_path = tmp_root / (run_id + '.baseline')
    wrapup_events_path = tmp_root / (run_id + '.wrapup.events.jsonl')
    wrapup_log_path = tmp_root / (run_id + '.wrapup')

    baseline_head, baseline_changes = '', 0
    if args.write:
        rc_h, out_h = _git_stdout(repo_root, 'rev-parse', '--verify', 'HEAD')
        baseline_head = out_h.strip() if rc_h == 0 and out_h.strip() else '尚无提交'
        rc_s, out_s = _git_stdout(repo_root, 'status', '--porcelain')
        if rc_s != 0:
            return 1
        with _open_private_file(baseline_path, 'w') as base_h:
            base_h.write(out_s if out_s.endswith('\n') or not out_s else out_s + '\n')
        baseline_changes = len(out_s.splitlines())

    t0 = time.time()
    prompt_text = _build_prompt(args, rules_section, int(t0), main_seconds, threshold_seconds)
    mode_flag = 'auto' if args.write else 'plan'
    agy_cmd = [
        sys.executable, '-B', str(SCRIPTS / 'run_codex.py'),
        '--report', str(cleanup_path), str(main_seconds),
        agy_bin, '--mode', mode_flag, '--sandbox', '--output-format', 'json',
    ]
    if model:
        agy_cmd.extend(('--model', model))
    if effort:
        agy_cmd.extend(('--effort', effort))
    if resume_given:
        agy_cmd.extend(('-r', session_id))

    env = os.environ.copy()
    env['DELEGATE_REVIEW_DEPTH'] = '1'

    result_line = ''
    result_status = ''
    wrapup_mode = ''
    wrapup_reason = ''
    exit_status = 1

    try:
        child_status, interrupted = _run_subprocess(
            agy_cmd, repo_root, env, prompt_text, events_path, log_path, cleanup_path
        )
        exit_status = child_status

        if interrupted:
            result_status = 'interrupted'
            return exit_status

        if child_status == 124:
            print('delegate: agy 超过 %s 秒被中止。完整过程日志：%s' % (main_seconds, log_path), file=sys.stderr)
            fallback_reason = ''
            stopped_session = run_events.session_id(str(events_path)) if resumable else ''
            if not stopped_session and resume_given:
                stopped_session = session_id
            if not resumable:
                fallback_reason = '普通 run 不保留会话'
            elif not stopped_session:
                fallback_reason = '未取得会话 ID'
            elif wrapup_seconds <= 0:
                fallback_reason = '收尾轮超时'
            else:
                wrapup_cmd = [
                    sys.executable, '-B', str(SCRIPTS / 'run_codex.py'),
                    '--report', str(cleanup_path), str(wrapup_seconds),
                    agy_bin, '--mode', 'plan', '--sandbox', '--output-format', 'json',
                    '-r', stopped_session,
                ]
                if model:
                    wrapup_cmd.extend(('--model', model))
                if effort:
                    wrapup_cmd.extend(('--effort', effort))
                w_status, w_int = _run_subprocess(
                    wrapup_cmd, repo_root, env, WRAPUP_PROMPT, wrapup_events_path, wrapup_log_path, cleanup_path
                )
                if w_int or w_status == 124:
                    fallback_reason = '收尾轮超时'
                elif w_status != 0:
                    fallback_reason = '收尾轮失败（退出 %d）' % w_status
                else:
                    wrapup_text, w_state = _extract_response(wrapup_events_path)
                    if w_state != 'ok' or not wrapup_text.strip():
                        fallback_reason = '收尾轮答复为空'
                    else:
                        with _open_private_file(answer_path, 'w') as ans_h:
                            ans_h.write(wrapup_text)
            if fallback_reason:
                with _open_private_file(answer_path, 'w') as ans_h:
                    ans_h.write('')
            wrapup_mode = '兜底' if fallback_reason else '收尾轮'
            wrapup_reason = fallback_reason
            timeout_line = run_state.record(
                str(tmp_root), run_id, str(log_path), str(answer_path), repo_root,
                bool(args.write), model, effort, parent_run_id, resumable, 'timeout',
                events=str(events_path), strict=bool(args.strict),
                wrapup_events=str(wrapup_events_path), kind=kind,
                authorization=auth_path or None, backend='agy',
            )
            if fallback_reason:
                resumable_text = '是' if ' resumable=true' in timeout_line else '否'
                lines = [
                    'delegate: 已中止，未取得进度说明（%s）。会话 ID：%s；可续跑：%s。'
                    % (fallback_reason, stopped_session or '无', resumable_text)
                ]
                if args.write:
                    lines.append('改动的文件（与运行前比较）：')
                    try:
                        base_lines = baseline_path.read_text(encoding='utf-8', errors='replace').splitlines()
                        _, cur_s = _git_stdout(repo_root, 'status', '--porcelain')
                        diff_lines = run_state.changed_files(base_lines, cur_s.splitlines())
                        lines.append('\n'.join(diff_lines) if diff_lines else '无')
                    except OSError:
                        lines.append('无')
                else:
                    lines.append('只读运行，不列文件')
                with _open_private_file(answer_path, 'w') as ans_h:
                    ans_h.write('\n'.join(lines) + '\n')

            sys.stdout.write(answer_path.read_text(encoding='utf-8', errors='replace'))
            print('\n---')
            print('模型：%s / 推理档：%s' % (_source_label(model, model_source), _source_label(effort, effort_source)))
            log_size = log_path.stat().st_size if log_path.exists() else 0
            print('过程日志（未进入本会话上下文）：%s（%d 字节）' % (log_path, log_size))
            print('收尾：兜底（%s）' % fallback_reason if fallback_reason else '收尾：收尾轮')
            if args.check is not None:
                print('检查：跳过')
            if args.write:
                print('写入授权：文件 %s（sha256 %s）' % (auth_path, auth_sha[:12]) if auth_path else '写入授权：当轮')
            print(run_state.usage_line(str(tmp_root), str(events_path), str(wrapup_events_path), parent_run_id or None, backend='agy'))
            result_line = timeout_line
            exit_status = 124
            return 124

        if child_status != 0:
            print('delegate: agy 执行失败（退出 %s）。过程日志末尾（最后最多 40 行 / 16KiB）：' % child_status, file=sys.stderr)
            tail = _tail_log(log_path)
            if tail:
                print(tail, file=sys.stderr)
            recent = run_events.render_recent(str(events_path))
            if recent:
                print('最近的事件：\n%s' % '\n'.join(recent), file=sys.stderr)
            print('delegate: 完整过程日志：%s；事件流：%s' % (log_path, events_path), file=sys.stderr)
            return child_status

        response_text, extract_state = _extract_response(events_path)
        if extract_state == 'failed':
            result_status = 'failed'
            exit_status = 1
            print('delegate: agy 执行失败（返回状态异常）。完整过程日志：%s；事件流：%s' % (log_path, events_path), file=sys.stderr)
            return 1
        if extract_state != 'ok':
            result_status = 'empty'
            exit_status = 1
            print('delegate: 产出为空（答复文件缺失或为空）。完整过程日志：%s' % log_path, file=sys.stderr)
            return 1

        with _open_private_file(answer_path, 'w') as ans_h:
            ans_h.write(response_text)

        answer_bytes = answer_path.stat().st_size
        log_bytes = log_path.stat().st_size if log_path.exists() else 0
        recorded = run_state.record(
            str(tmp_root), run_id, str(log_path), str(answer_path), repo_root,
            bool(args.write), model, effort, parent_run_id, resumable,
            events=str(events_path), strict=bool(args.strict), kind=kind,
            authorization=auth_path or None, backend='agy',
        )
        check_line = ''
        if args.check is not None:
            check_line = '检查：跳过'
            if ' status=done ' in recorded:
                chk = subprocess.run(
                    [sys.executable, '-B', str(SCRIPTS / 'run_check.py'), 'run',
                     str(tmp_root), run_id, repo_root, args.check],
                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                )
                check_line = chk.stdout.strip() if chk.returncode == 0 and chk.stdout.strip() else '检查：跑不起来'

        sys.stdout.write(response_text)
        print('\n---')
        print('模型：%s / 推理档：%s' % (_source_label(model, model_source), _source_label(effort, effort_source)))
        print('过程日志（未进入本会话上下文）：%s（%d 字节；最终答复 %d 字节）' % (log_path, log_bytes, answer_bytes))
        if check_line:
            print(check_line)
        if args.write:
            print('写入授权：文件 %s（sha256 %s）' % (auth_path, auth_sha[:12]) if auth_path else '写入授权：当轮')
        print(run_state.usage_line(str(tmp_root), str(events_path), None, parent_run_id or None, backend='agy'))
        result_line = recorded
        if ' status=timeout ' in recorded:
            wrapup_mode = '主动停'
            print('收尾：主动停')
            exit_status = 124
            return 124
        if ' status=unmarked ' in recorded:
            exit_status = 1
            return 1
        exit_status = 0
        return 0
    finally:
        if args.write:
            _emit_git_acceptance(repo_root, baseline_head, baseline_changes, sys.stdout if exit_status == 0 else sys.stderr)
        if cleanup_path.exists() and cleanup_path.stat().st_size > 0:
            sys.stderr.write(cleanup_path.read_text(encoding='utf-8', errors='replace'))

        if result_line:
            res_resumable = result_line.endswith(' resumable=true')
            res_status = result_line.split(' status=', 1)[1].split(' ', 1)[0]
        elif result_status:
            res_status = result_status
            res_resumable = False
        else:
            res_status = 'unreaped' if exit_status == 125 else ('interrupted' if exit_status in (129, 130, 143) else 'failed')
            res_resumable = False

        opts = SimpleNamespace(
            directory=str(tmp_root),
            run_id=run_id,
            kind=kind,
            parent=parent_run_id,
            repository=repo_root,
            status=res_status,
            exit_code=exit_status,
            started=t0,
            answer=str(answer_path),
            events=str(events_path),
            log=str(log_path),
            wrapup_events=str(wrapup_events_path),
            wrapup_mode=wrapup_mode,
            wrapup_reason=wrapup_reason,
            baseline=str(baseline_path),
            cleanup=str(cleanup_path),
            model=model,
            effort=effort,
            model_source=model_source,
            effort_source=effort_source,
            write=bool(args.write),
            resumable=res_resumable,
            resumable_mode=resumable,
            strict=bool(args.strict),
            timeout_seconds=timeout_seconds,
            check_command=args.check,
            authorization_file=auth_path,
            rules_file=args.rules_file or '',
            backend='agy',
        )
        try:
            built = run_state.build_result(opts)
            built['authorization'] = run_state.authorization_entry(opts.authorization_file, opts.write)
            if opts.rules_file:
                import run_rules as rr
                built['rules'] = rr.identity(opts.rules_file)
            if opts.check_command is not None:
                import run_check as rc
                built['check'] = rc.recorded(opts.directory, opts.run_id, opts.check_command)
            rpath = run_state.write_result(opts.directory, built)
            out_stream = sys.stdout if result_line else sys.stderr
            print('delegate: result=%s' % rpath, file=out_stream)
        except OSError:
            print('delegate: 结果文件写入失败。', file=sys.stderr)
        if result_line:
            print(result_line)
        run_state.cleanup(str(tmp_root), time.time())
