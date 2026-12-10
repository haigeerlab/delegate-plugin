#!/bin/bash

set -u

usage() {
  printf 'usage: %s [--quick] [--jobs N]\n' "${0}" >&2
}

RUNNER_ARGS=()
while [ "${#}" -gt 0 ]; do
  case "${1}" in
    --quick)
      RUNNER_ARGS+=(--quick)
      shift
      ;;
    --jobs)
      if [ "${#}" -lt 2 ] || [[ ! "${2}" =~ ^[0-9]+$ ]] || [[ ! "${2}" =~ [1-9] ]]; then
        usage
        exit 64
      fi
      RUNNER_ARGS+=(--jobs "${2}")
      shift 2
      ;;
    *)
      usage
      exit 64
      ;;
  esac
done

ROOT_DIR="$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
RUNNER_ARGS+=(--root "${ROOT_DIR}")
STATUS=0

fail() {
  printf 'validate: %s\n' "${1}" >&2
  STATUS=1
}

check_json() {
  JSON_FILE="${1}"
  if ! python3 -m json.tool "${JSON_FILE}" >/dev/null 2>&1; then
    fail "invalid JSON: ${JSON_FILE#"${ROOT_DIR}/"}"
  fi
}

check_shell() {
  SHELL_FILE="${1}"
  RELATIVE_FILE="${SHELL_FILE#"${ROOT_DIR}/"}"

  if ! /bin/bash -n "${SHELL_FILE}"; then
    fail "bash syntax error: ${RELATIVE_FILE}"
  fi

  if [ ! -x "${SHELL_FILE}" ]; then
    fail "not executable: ${RELATIVE_FILE}"
  fi

  if ! python3 - "${SHELL_FILE}" <<'PY'
import re
import sys

path = sys.argv[1]
text = open(path, "rb").read()
bare_variable_before_multibyte = re.compile(rb'\$[A-Za-z_][A-Za-z0-9_]*[^\x00-\x7f]')
grep_quiet_pipeline = re.compile(rb'\|\s*(?:[A-Za-z0-9_./-]+\s+)*grep\s+-q(?:\s|$)')
bash4_only = re.compile(rb'^\s*(?:declare\s+-[a-zA-Z]*A|readarray\b|mapfile\b)')

for line_number, line in enumerate(text.splitlines(), 1):
    if bare_variable_before_multibyte.search(line):
        sys.stderr.write("%s:%d: bare variable directly before multibyte text\n" % (path, line_number))
        sys.exit(1)
    if grep_quiet_pipeline.search(line):
        sys.stderr.write("%s:%d: grep -q in a pipeline is forbidden\n" % (path, line_number))
        sys.exit(1)
    stripped = line.lstrip()
    if not stripped.startswith(b'#') and bash4_only.search(line):
        sys.stderr.write("%s:%d: Bash 4+ construct is forbidden (macOS uses Bash 3.2)\n" % (path, line_number))
        sys.exit(1)
PY
  then
    fail "unsafe shell pattern: ${RELATIVE_FILE}"
  fi
}

while IFS= read -r -d '' JSON_FILE; do
  check_json "${JSON_FILE}"
done < <(find "${ROOT_DIR}" \( -path "${ROOT_DIR}/.git" -o -path "${ROOT_DIR}/.agent/acceptance" \) -prune -o -type f -name '*.json' -print0)

# 只按 .sh 后缀找会漏掉 stub-codex 这类没有扩展名的 shell 脚本 ——
# 它照样是 bash，照样会踩 bash 3.2 的坑，必须一起查。
is_shell() {
  case "${1}" in
    *.sh) return 0 ;;
  esac
  FIRST_LINE=$(head -1 "${1}" 2>/dev/null || true)
  case "${FIRST_LINE}" in
    '#!'*bash*|'#!'*/sh|'#!'*/sh\ *|'#!'*env\ sh*) return 0 ;;
  esac
  return 1
}

while IFS= read -r -d '' CANDIDATE_FILE; do
  if is_shell "${CANDIDATE_FILE}"; then
    check_shell "${CANDIDATE_FILE}"
  fi
done < <(find "${ROOT_DIR}" \( -path "${ROOT_DIR}/.git" -o -path "${ROOT_DIR}/.agent/acceptance" \) -prune -o -type f -print0)

# 只查 JSON 语法是不够的：0.1.0 的 marketplace.json 语法完全合法、
# 却因为缺 owner 字段而**装不上**（claude plugin marketplace add 报 Invalid schema）。
# 一份装不上的清单通过了校验 —— 必填字段必须单独查。
# eval 的判决器自己也要被测：首版 _preflight 的解析器把 Version 找丢了，
# 恒报「没跑起来」—— 那是安全结局，不会吵到人，eval 会安静地一直没用。
if ! /bin/bash "${ROOT_DIR}/evals/_preflight.sh" --selftest >/dev/null 2>&1; then
  fail "_preflight 自检未通过"
fi

if ! python3 "${ROOT_DIR}/scripts/check-manifests.py" "${ROOT_DIR}"; then
  fail "清单必填字段校验未通过"
fi

if ! python3 -B "${ROOT_DIR}/scripts/check-shared-sections.py" "${ROOT_DIR}"; then
  fail "CLAUDE.md 与 AGENTS.md 的共享段不一致"
fi

if ! python3 -B - "${ROOT_DIR}" <<'PY'
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
skills = sorted((root / "plugins" / "delegate" / "skills").glob("*/SKILL.md"))
for skill in skills:
    text = skill.read_text(encoding="utf-8")
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", text, re.S)
    if not match:
        sys.stderr.write("frontmatter: %s 缺少有效 YAML frontmatter\n" % skill.relative_to(root))
        sys.exit(1)
    header = match.group(1)
    for key in ("name", "description"):
        if not re.search(r"^%s:\s*\S" % key, header, re.MULTILINE):
            sys.stderr.write("frontmatter: %s 缺少必填字段 %s\n" % (skill.relative_to(root), key))
            sys.exit(1)
PY
then
  fail "Skill frontmatter 基础校验未通过"
fi

if ! /bin/bash "${ROOT_DIR}/evals/propose-not-auto.sh" --selftest; then
  fail "propose-not-auto 自检未通过"
fi

if ! /bin/bash "${ROOT_DIR}/evals/routing-fitness.sh" --selftest; then
  fail "routing-fitness 自检未通过"
fi

# Parse Python without producing __pycache__ in the checkout.
if ! python3 -B - "${ROOT_DIR}" <<'PYTHON'
import ast
from pathlib import Path
import sys
root = Path(sys.argv[1])
for path in root.rglob('*.py'):
    if '.git' not in path.parts and path.relative_to(root).parts[:2] != ('.agent', 'acceptance'):
        ast.parse(path.read_bytes(), filename=str(path))
PYTHON
then
  fail "Python 语法校验未通过"
fi

if ! python3 -B "${ROOT_DIR}/scripts/tests/test-validation-discovery.py"; then
  fail "验证文件发现回归未通过"
fi

if ! python3 -B "${ROOT_DIR}/scripts/tests/test-release-prepare.py"; then
  fail "发版准备回归未通过"
fi

if ! python3 -B "${ROOT_DIR}/scripts/tests/test-run-suites.py"; then
  fail "套件执行器回归未通过"
fi

if ! python3 -B "${ROOT_DIR}/scripts/tests/test-local-paths.py"; then
  fail "本机路径检查回归未通过"
fi

if ! python3 -B "${ROOT_DIR}/scripts/tests/test-autopilot-release.py"; then
  fail "autopilot 发版入口回归未通过"
fi

if ! python3 -B "${ROOT_DIR}/scripts/tests/test-manifests.py"; then
  fail "清单多宿主一致性回归未通过"
fi

if ! /bin/bash "${ROOT_DIR}/scripts/check-local-paths.sh" "${ROOT_DIR}"; then
  fail "仓库文件含本机绝对路径"
fi

SUITE_FIELDS=()
add_suite() {
  local LABEL="${1}" FAILURE="${2}"
  shift 2
  SUITE_FIELDS+=("${LABEL}" "${FAILURE}" "${#}" "${@}")
}

for SUITE in channel detection routing; do
  add_suite "${SUITE}" "${SUITE} 产品测试未通过" /bin/bash "${ROOT_DIR}/plugins/delegate/tests/test-${SUITE}.sh"
done
for SUITE in backend channel-regressions command-migration review-backends review-cli claude-review review-context review-result review-execution review-native review-macos review-staging review-trust review-fingerprint review-recheck reviewer-select review-transport review-guest-entry review-artifacts review-service review-guest interface run-resume run-timeout write-trust reap-fake-endpoint run-result run-continue run-longrun run-check run-rules default-model agy agy-backend; do
  add_suite "${SUITE}" "${SUITE} 回归测试未通过" python3 -B "${ROOT_DIR}/plugins/delegate/tests/test-${SUITE}.py"
done
add_suite "claude-isolation-policy" "Claude 隔离策略基础测试未通过" python3 -B "${ROOT_DIR}/plugins/delegate/tests/test-claude-isolation.py" --policy-only
if ! printf '%s\0' "${SUITE_FIELDS[@]+"${SUITE_FIELDS[@]}"}" |
    python3 -B "${ROOT_DIR}/scripts/run_suites.py" "${RUNNER_ARGS[@]+"${RUNNER_ARGS[@]}"}"; then
  STATUS=1
fi
# Actual OS/SSH/live suites require a separately prepared and authorized guest.
# Keep their red/actual evidence separate; never relabel them as offline passes.

if [ "${STATUS}" -ne 0 ]; then
  exit 1
fi

printf 'validate: ok\n'
