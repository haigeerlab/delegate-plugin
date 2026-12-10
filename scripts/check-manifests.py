#!/usr/bin/env python3
"""清单必填字段与多宿主一致性校验。

存在的理由：0.1.0 的 marketplace.json JSON 语法完全合法，却因为缺 owner
而装不上（`claude plugin marketplace add` 报 Invalid schema）。
只查语法的校验器放行了一份装不上的清单。
"""
import json
import os
import sys

ALLOWED_AGY_FIELDS = frozenset({
    "name", "displayName", "version", "description", "author",
    "homepage", "repository", "logo", "suggestedPrompts", "disabled",
})


def check_manifests(root):
    problems = []

    def need(obj, key, where, kind=None):
        if key not in obj:
            problems.append("%s 缺字段 %s" % (where, key))
            return False
        if kind is not None and not isinstance(obj[key], kind):
            problems.append("%s 的 %s 类型不对" % (where, key))
            return False
        if kind is str and not obj[key].strip():
            problems.append("%s 的 %s 不能为空" % (where, key))
            return False
        return True

    mp = os.path.join(root, ".claude-plugin", "marketplace.json")
    try:
        with open(mp, encoding="utf-8") as fh:
            m = json.load(fh)
    except Exception as exc:
        return ["读不到 marketplace.json：%s" % exc]

    need(m, "name", "marketplace.json", str)
    if need(m, "owner", "marketplace.json", dict):
        need(m["owner"], "name", "marketplace.json owner", str)
    if need(m, "plugins", "marketplace.json", list):
        for i, entry in enumerate(m["plugins"]):
            where = "marketplace.json plugins[%d]" % i
            need(entry, "name", where, str)
            if need(entry, "source", where, str):
                src = os.path.join(root, entry["source"], ".claude-plugin", "plugin.json")
                pj = None
                if not os.path.isfile(src):
                    problems.append("%s 的 source 指向的 plugin.json 不存在" % where)
                else:
                    with open(src, encoding="utf-8") as fh:
                        pj = json.load(fh)
                    for key in ("name", "version", "description"):
                        need(pj, key, entry["source"] + "/plugin.json", str)
                    if pj.get("name") != entry.get("name"):
                        problems.append("%s 的 name 与 plugin.json 的 name 不一致" % where)

                codex = os.path.join(root, entry["source"], ".codex-plugin", "plugin.json")
                if not os.path.isfile(codex):
                    problems.append("%s 缺少 .codex-plugin/plugin.json" % where)
                else:
                    with open(codex, encoding="utf-8") as fh:
                        cj = json.load(fh)
                    for key in ("name", "version", "description", "skills"):
                        need(cj, key, entry["source"] + "/.codex-plugin/plugin.json", str)
                    skills_dir = cj.get("skills")
                    if isinstance(skills_dir, str) and skills_dir.strip():
                        if not os.path.isdir(os.path.join(root, entry["source"], skills_dir)):
                            problems.append("%s/.codex-plugin/plugin.json 的 skills 目录不存在" % entry["source"])
                    if pj is not None:
                        for key in ("name", "version", "description"):
                            if cj.get(key) != pj.get(key):
                                problems.append("%s/.codex-plugin/plugin.json 的 %s 与 Claude 清单不一致" % (entry["source"], key))

                agy = os.path.join(root, entry["source"], ".antigravity-plugin", "plugin.json")
                if not os.path.isfile(agy):
                    problems.append("%s 缺少 .antigravity-plugin/plugin.json" % where)
                else:
                    with open(agy, encoding="utf-8") as fh:
                        aj = json.load(fh)
                    unknown = sorted(set(aj) - ALLOWED_AGY_FIELDS)
                    if unknown:
                        problems.append("%s/.antigravity-plugin/plugin.json 含非法字段 %s" % (entry["source"], ", ".join(unknown)))
                    for key in ("name", "version", "description"):
                        need(aj, key, entry["source"] + "/.antigravity-plugin/plugin.json", str)
                    if pj is not None:
                        for key in ("name", "version", "description"):
                            if aj.get(key) != pj.get(key):
                                problems.append("%s/.antigravity-plugin/plugin.json 的 %s 与 Claude 清单不一致" % (entry["source"], key))
    return problems


def main(argv=None):
    args = argv if argv is not None else sys.argv[1:]
    root = args[0] if args else "."
    problems = check_manifests(root)
    for line in problems:
        sys.stderr.write("manifest: %s\n" % line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
