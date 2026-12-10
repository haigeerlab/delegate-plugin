#!/usr/bin/env python3
"""Unit tests for scripts/check-manifests.py (Claude + Antigravity manifest parity)."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check-manifests.py"


class ManifestCheckTests(unittest.TestCase):
    def _fixture(self):
        tmp = tempfile.TemporaryDirectory(prefix="delegate-manifests.")
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for rel in (
            ".claude-plugin/marketplace.json",
            "plugins/delegate/.claude-plugin/plugin.json",
            "plugins/delegate/.codex-plugin/plugin.json",
            "plugins/delegate/.antigravity-plugin/plugin.json",
        ):
            dst = root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, dst)
        (root / "plugins/delegate/skills").mkdir(parents=True, exist_ok=True)
        return root

    def _run(self, root):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(root)],
            capture_output=True, text=True, timeout=15,
        )

    def test_repo_manifests_pass(self):
        res = self._run(ROOT)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_missing_agy_manifest_fails(self):
        root = self._fixture()
        (root / "plugins/delegate/.antigravity-plugin/plugin.json").unlink()
        res = self._run(root)
        self.assertEqual(res.returncode, 1)
        self.assertIn(".antigravity-plugin/plugin.json", res.stderr)

    def test_version_or_description_mismatch_fails(self):
        root = self._fixture()
        agy_path = root / "plugins/delegate/.antigravity-plugin/plugin.json"
        data = json.loads(agy_path.read_text(encoding="utf-8"))
        data["version"] = "0.0.1"
        agy_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        res = self._run(root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("version", res.stderr)

    def test_missing_codex_manifest_fails(self):
        root = self._fixture()
        (root / "plugins/delegate/.codex-plugin/plugin.json").unlink()
        res = self._run(root)
        self.assertEqual(res.returncode, 1)
        self.assertIn(".codex-plugin/plugin.json", res.stderr)

    def test_unknown_agy_field_fails(self):
        root = self._fixture()
        agy_path = root / "plugins/delegate/.antigravity-plugin/plugin.json"
        data = json.loads(agy_path.read_text(encoding="utf-8"))
        data["unsupportedKey"] = True
        agy_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        res = self._run(root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("unsupportedKey", res.stderr)


if __name__ == "__main__":
    unittest.main()
