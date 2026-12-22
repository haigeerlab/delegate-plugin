#!/usr/bin/env python3
"""Backend-specific model-free diagnostics; old Codex doctor remains intact."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from claude_review import PreflightError, preflight
from review_native import BoundaryError, NativeRunner, native_temporary
from delegate_capabilities import describe
import delegate_defaults


def defaults_section():
    """spec/default-model.md E7: the default model each backend would get; True when the file is usable."""
    path = delegate_defaults.config_path()
    error, config = None, {}
    try:
        config = delegate_defaults.load(path)
    except delegate_defaults.ConfigError as problem:
        error = problem
    print('默认模型：配置文件 %s（%s）' % (path, '存在' if os.path.lexists(str(path)) else '不存在'))
    print('默认审查后端：%s（%s）' % (delegate_defaults.review_backend(config), 'delegate 配置' if 'review_backend' in config else '内置默认'))
    by_host = config.get('review_backend_by_host') or {}
    if by_host:
        pairs = '，'.join('%s->%s' % (host, by_host[host]) for host in ('codex', 'claude-code', 'agy') if host in by_host)
        print('按宿主审查后端：%s（delegate 配置）' % pairs)
    for name in ('codex', 'claude-code', 'agy'):
        model, model_source, effort, effort_source = delegate_defaults.resolve(name, None, None, config)
        labels = [value + '（delegate 配置）' if source == 'config' else '宿主默认'
                  for value, source in ((model, model_source), (effort, effort_source))]
        print('  %s：模型 %s；推理档 %s' % (name, labels[0], '不支持' if name == 'claude-code' else labels[1]))
    if error is not None:
        print('配置无效：' + error.line(path) + '；review／run 会退出 64，改正或删掉该文件后恢复。', flush=True)
    sys.stdout.flush()
    return error is None


def agy_doctor(usable):
    import agy_backend
    print('delegate: host=unknown backend=agy（无模型体检）')
    status, reason, _ = agy_backend.check_detailed()
    if status == 0:
        print('本机 CLI 与参数预检通过：' + reason)
        print('认证、模型、额度、审查工具和跨宿主实际任务：未验证（agy 无独立无模型登录探针）。')
        print('诊断完成；发现 0 个配置问题，不代表远端连接、登录或额度可用。')
    else:
        print('条件不足：' + reason)
        print('诊断完成；发现 1 个配置问题。未检查 Codex／Claude Code，未启动模型。')
    return 0 if usable else 1


def main():
    if os.environ.get('DELEGATE_REVIEW_DEPTH', '0') != '0':
        print('delegate: recursive delegation is not supported.', file=sys.stderr)
        return 64
    args = sys.argv[1:]
    if args in (['--reviewers'], ['--reviewers', '--json']):
        return reviewers(json_output=len(args) == 2)
    usable = True
    if args in ([], ['--backend', 'codex'], ['--backend', 'claude-code'], ['--backend', 'agy']):
        usable = defaults_section()
        print('后端能力（非可用性结论）：\n' + describe(), flush=True)
    if args in ([], ['--backend', 'codex']):
        path = Path(__file__).resolve().parents[1] / 'hooks/doctor.sh'
        if usable:
            os.execv('/bin/bash', ['/bin/bash', str(path)])
        # A bad configuration: finish the other checks, then report it through the exit status.
        subprocess.run(['/bin/bash', str(path)], stdin=subprocess.DEVNULL)
        return 1
    if args == ['--backend', 'agy']:
        return agy_doctor(usable)
    if args != ['--backend', 'claude-code']:
        print('用法：review_doctor.py [--backend codex|claude-code|agy] | --reviewers [--json]', file=sys.stderr)
        return 64
    print('delegate: host=unknown backend=claude-code（无模型体检）')
    temporary = None
    retained = False
    try:
        context = {'repository': str(Path.cwd().resolve()), 'files': {}, 'file_sha256': {},
                   'allowed_tools': ['Read']}
        temporary = native_temporary(context, 'delegate-doctor.')
        runner = NativeRunner(temporary, context)
        runner.runtime_preflight()
        facts = preflight(str(runner.claude), runner.invoke)
        print('本机 CLI、原有认证和进程边界预检通过：Claude ' + facts['version'])
        print('认证方式：' + facts['auth_method'] + '；提供者：' + facts['provider'])
        print('已登录只说明本机存有凭据，不代表登录令牌仍然有效；审查若报 claude_api_authentication_failed，'
              '请在沙箱外的终端运行一次 `claude`（例如 claude -p "ok"）刷新登录后重试；'
              '仍失败时运行 claude /login 重新登录。')
        print('模型、额度、审查工具和跨宿主实际任务：未验证。')
        print('诊断完成；发现 0 个配置问题，不代表后端审查可用或远端/额度可用。')
    except (BoundaryError, PreflightError, ValueError, OSError) as error:
        code = str(error) if isinstance(error, (BoundaryError, PreflightError)) else 'native_environment_unavailable'
        retained = code in ('runtime_cleanup_unverified', 'probe_cleanup_unverified')
        print('条件不足：' + code)
        print('诊断完成；发现 1 个配置问题。未检查 Codex，未启动模型。')
        if retained:
            print('清理未核实；私有控制证据：' + str(temporary))
    finally:
        if temporary is not None and not retained:
            shutil.rmtree(temporary)
    return 0 if usable else 1


def reviewers(*, json_output):
    """spec/reviewer-selection.md E5: list usable second reviewers; never blocks, always exits 0."""
    import json
    import reviewer_select
    checks = reviewer_select.real_checks()
    rows = []
    for name, vendor in reviewer_select.VENDORS.items():
        problem = checks[name]()
        if isinstance(problem, (tuple, list)):
            problem = problem[0]  # the listing shows the main code only; stages stay in review reports
        rows.append({'backend': name, 'vendor': vendor, 'available': problem is None, 'diagnostic': problem})
    usable = sum(row['available'] for row in rows)
    hint = None if usable >= 2 else 'add_second_vendor' if usable == 1 else 'no_reviewer_available'
    if json_output:
        print(json.dumps({'schema': 'delegate.reviewers/v1', 'reviewers': rows, 'hint': hint}, ensure_ascii=False))
        return 0
    print('delegate: 第二审查者（无模型检查，不发请求）')
    for row in rows:
        state = '可用' if row['available'] else '不可用（%s）' % row['diagnostic']
        print('%s（%s）：%s' % (row['backend'], row['vendor'], state))
    if hint == 'add_second_vendor':
        print('只有一家可用：技术方案会由同厂商的独立会话审查。建议再开通一家，以便异厂商审查。')
    elif hint == 'no_reviewer_available':
        print('所有审查后端都不可用：技术方案审查会记为「未审」，由回归测试兜底。')
    print('不阻止任何操作；模型、额度与真实审查未验证。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
