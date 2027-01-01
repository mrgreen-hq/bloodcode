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
        for name in ("desktop/build.py", "desktop/package.py", "scripts/macos.sh", "scripts/release.py",
                     ".github/workflows/ci.yml", ".github/workflows/release.yml"):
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
        self.reject("desktop/build.py", "DEPS = {", "DEPS = { 'private-fixture': f(),")
        self.reject("desktop/build.py", "DEPS = {", "DEPS = { 'private-fixture':")

    def test_maven_sources_and_cache(self):
        file = "desktop/build.py"
        self.reject(file, next(iter(policy.JARS.values())), "a" * 64)
        self.reject(file, "repo.maven.apache.org", "fixture.invalid")
        self.reject(file, "sha256(dep.read_bytes())", "sha256(data)")
        self.reject(file, "!= digest", "== digest")

    def test_runtime_downloads_and_publication(self):
        file = "desktop/package.py"
        self.reject(file, policy.JAVA, "21.0.0")
        self.reject(file, "download.bell-sw.com", "fixture.invalid")
        self.reject(file, "urlopen(BASE_URL + name", "urlopen(name")
        self.reject(file, policy.LIBERICA["WINDOWS"], "b" * 64)
        self.reject(file, "verify(target, SHA256[name])", "pass")
        self.reject(file, "verify(partial, SHA256[name])", "pass")
        self.reject(file, "digest.hexdigest() != expected", "False")
        self.reject("scripts/release.py", policy.LIBERICA["SOURCE"], "c" * 64)

    def test_mac_compiler_before_extraction(self):
        self.reject("scripts/macos.sh", policy.BLOOD, "d" * 64)
        self.reject("scripts/macos.sh", "shasum -a 256 -c -", "true")
        self.reject("scripts/macos.sh", "set -eu", "set -u")

    def test_workflow_boundaries(self):
        ci = ".github/workflows/ci.yml"
        release = ".github/workflows/release.yml"
        self.reject(ci, "pull_request:", "pull_request_target:")
        self.reject(ci, "  pull_request:", '  "push": {}\n  pull_request:')
        self.reject(ci, "contents: read", "contents: write")
        self.reject(ci, "draft == false", "draft == true")
        self.reject(ci, "actions/checkout@", "actions/checkout@v6 # ")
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
