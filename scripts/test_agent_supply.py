"""Offline regression cases using modified copies of the reviewed inputs."""
from pathlib import Path
import tempfile
import unittest

import agent_supply as policy


class SupplyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name in ("desktop/build.py", "desktop/package.py", "desktop/toolchain.py", "scripts/macos.sh",
                     "scripts/release.py", ".github/workflows/ci.yml", ".github/workflows/release.yml"):
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(policy.load(policy.ROOT, name), encoding="utf-8")

    def reject(self, name, before, after):
        path = self.root / name
        original = path.read_text(encoding="utf-8")
        self.assertIn(before, original)
        path.write_text(original.replace(before, after, 1), encoding="utf-8")
        try:
            with self.assertRaises(policy.SupplyError) as caught:
                policy.check(self.root)
            self.assertNotIn("private-fixture", str(caught.exception))
        finally:
            path.write_text(original, encoding="utf-8")

    def test_checked_in_policy(self):
        policy.check()

    def test_build_code_is_never_executed(self):
        build = self.root / "desktop/build.py"
        with build.open("a", encoding="utf-8") as stream:
            stream.write("\nraise RuntimeError('private-fixture')\n")
        policy.check(self.root)
        self.reject("desktop/build.py", "SHARED = (", "SHARED = (f('private-fixture'),")
        self.reject("desktop/build.py", "SHARED = (", "SHARED = ('private-fixture':")

    def test_offline_build_and_shared_agent_sources(self):
        file = "desktop/build.py"
        self.reject(file, "agent_safety", "alternative")
        self.reject(file, '"agents"', '"alternative"')
        self.reject(file, 'BLOOD_OFFLINE="1"', 'BLOOD_OFFLINE="0"')
        self.reject(file, 'startswith("blood 0.0.28 "', 'startswith("blood "')
        self.reject(file, ', "--guard"', '')
        self.reject(file, '"bloodcode.main"', '"alternative.main"')

    def test_native_archives_and_download_order(self):
        file = "desktop/toolchain.py"
        for pin in (policy.LINUX, policy.WINDOWS, policy.TK_MSI):
            self.reject(file, pin, "b" * 64)
        for source in ("github.com/anomalyco/blood", "www.python.org", "linux-x86_64.tar.gz",
                       "windows-x86_64.zip", "3.13.7/amd64/tcltk.msi"):
            self.reject(file, source, "fixture.invalid")
        self.reject(file, "--proto-redir", "--any-protocol")
        self.reject(file, "sha256()", "md5()")
        self.reject(file, "!= expected", "== expected")
        self.reject(file, "digest.update(block)", "pass")
        self.reject(file, "verify(dest, digest)", "return dest\n    verify(dest, digest)")
        self.reject(file, "fetch(output, TK)", 'output / "other.msi"')
        self.reject(file, '"/a", archive', '"/i", archive')
        self.reject(file, '["tar", "-xf", package', '["tar", "-xf", "unverified.tar.gz"')

    def test_runtime_and_publication(self):
        file = "desktop/package.py"
        self.reject(file, "tk86t.dll", "other.dll")
        self.reject(file, "msgcat-1.6.1.tm", "msgcat-0.tm")
        self.reject(file, "tk8.6/license.terms", "tk8.6/other")
        self.reject(file, "UNICODE-LICENSE.txt", "unrelated")
        self.reject(file, "triage", "other")
        self.reject(file, "import argparse", "import argparse\nurlopen('private-fixture')")
        self.reject("scripts/release.py", "windows-x64.zip", "other.zip")

    def test_mac_compiler_before_extraction(self):
        self.reject("scripts/macos.sh", policy.BLOOD, "d" * 64)
        self.reject("scripts/macos.sh", "shasum -a 256 -c -", "true")
        self.reject("scripts/macos.sh", "set -eu", "set -u")
        self.reject("scripts/macos.sh", "scripts/security.py", "scripts/other.py")

    def test_workflow_boundaries(self):
        ci = ".github/workflows/ci.yml"
        release = ".github/workflows/release.yml"
        self.reject(ci, "pull_request:", "pull_request_target:")
        self.reject(ci, "  pull_request:", '  "push": {}\n  pull_request:')
        self.reject(ci, "contents: read", "contents: write")
        self.reject(ci, "draft == false", "draft == true")
        self.reject(ci, "actions/checkout@", "actions/checkout@v6 # ")
        self.reject(ci, "xvfb-run -a python3", "python3")
        self.reject(ci, "    steps:", "    continue-on-error: true\n    steps:")
        self.reject(ci, r'--package "$dir\BloodCode"', r'--package "$dir\other"')
        self.reject(release, "actions/checkout@", "unapproved/checkout@")
        self.reject(release, "persist-credentials: false", "persist-credentials: true")
        self.reject(release, "permissions: {}", "permissions: write-all")
        self.reject(release, "tags:", "branches:")
        self.reject(release, "actions: read", 'actions: "write"')
        self.reject(release, "    tags:", "    branches: [main]\n    tags:")
        (self.root / ".github/workflows/unknown.yaml").touch()
        with self.assertRaises(policy.SupplyError):
            policy.check(self.root)

    def test_missing_input(self):
        (self.root / "scripts/macos.sh").unlink()
        with self.assertRaises(policy.SupplyError):
            policy.check(self.root)
