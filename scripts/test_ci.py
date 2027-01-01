"""Exercise the Bash steps of the Linux gate against local, synthetic PRs."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
from textwrap import dedent
import unittest


def step(name):
    workflow = Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml"
    block = workflow.read_text(encoding="utf-8").split(f"      - name: {name}\n", 1)[1]
    body = block.split("        run: |\n", 1)[1]
    return dedent(re.match(r"(?:(?:          .*)?\n)+", body + "\n")[0])


@unittest.skipUnless(os.name == "posix", "The gate runs on Linux with Bash and Git")
class GateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.root), GIT_CONFIG_NOSYSTEM="1",
                        GIT_ALLOW_PROTOCOL="file", GITHUB_SERVER_URL=self.root.as_uri(),
                        GITHUB_REPOSITORY="fixture", RUNNER_TEMP=str(self.root),
                        GITHUB_OUTPUT=str(self.root / "output"))

    def shell(self, name, **env):
        return subprocess.run(["bash", "-eo", "pipefail", "-c", step(name)], cwd=self.root,
                              env={**self.env, **env}, capture_output=True, text=True, timeout=10)

    def merge(self, *paths, remove=False):
        repo = self.root / "fixture.git"
        repo.mkdir()

        def git(*args):
            return subprocess.check_output(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                            *args], env=self.env, cwd=repo, text=True).strip()

        def write(name, text="sample"):
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        git("init", "-q")
        write("src/demo.blood")
        write("scripts/check.py", "from pathlib import Path\nprint(Path('README.md').read_text())\n")
        git("add", ".")
        git("commit", "-qm", "base")
        self.env["BASE"] = git("rev-parse", "HEAD")
        git("branch", "base")
        if remove:
            (repo / "src/demo.blood").unlink()
        for name in paths:
            write(name)
        git("add", "-A")
        git("commit", "-qm", "head")
        self.env["HEAD_SHA"] = git("rev-parse", "HEAD")
        git("checkout", "-q", "base")
        git("merge", "--no-ff", "-qm", "merge", self.env["HEAD_SHA"])
        self.env["GITHUB_SHA"] = git("rev-parse", "HEAD")

    def scope(self, expected):
        result = self.shell("Detect package changes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "output").read_text(), f"build={expected}\n")

    def test_docs_check_the_merge_even_with_unusual_names(self):
        self.merge("README.md", "docs/guía \nsource.md", ".github/labels.yml")
        self.scope("false")
        result = self.shell("Check documentation without building")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "sample")

    def test_failed_documentation_check_blocks_the_job(self):
        self.merge("docs/intro.md")  # The synthetic check requires a README.
        self.scope("false")
        self.assertNotEqual(self.shell("Check documentation without building").returncode, 0)

    def test_rename_from_source_to_docs(self):
        self.merge("docs/demo.md", remove=True)
        self.scope("true")

    def test_mixed_changes(self):
        self.merge("README.md", "docs/a.md", "src/name with spaces\nand tabs\t.blood")
        self.scope("true")

    def test_blood_scans_sources_even_in_docs(self):
        self.merge("docs/example.blood")
        self.scope("true")

    def test_release_notes_require_packages(self):
        self.merge("docs/releases/1.2.3.md")
        self.scope("true")

    def test_notices_are_packaged(self):
        self.merge("THIRD_PARTY_NOTICES.md")
        self.scope("true")

    def test_missing_commit_or_unexpected_parent_cannot_skip_builds(self):
        self.merge("README.md")
        for key in ("GITHUB_SHA", "BASE", "HEAD_SHA"):
            with self.subTest(key=key):
                result = self.shell("Detect package changes", **{key: "0" * 40})
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((self.root / "output").exists())

    def test_verify_only_accepts_the_two_complete_outcomes(self):
        for build, expected in (("true", "success"), ("false", "skipped")):
            valid = dict(CHANGES="success", BUILD=build, LINUX=expected, WINDOWS=expected, MACOS=expected)
            name = "Require all applicable jobs"
            self.assertEqual(self.shell(name, **valid).returncode, 0)
            for key in valid:
                values = ("true", "false", "") if key == "BUILD" else ("failure", "cancelled", "skipped", "success", "")
                for value in values:
                    if value != valid[key]:
                        with self.subTest(build=build, key=key, value=value):
                            self.assertNotEqual(self.shell(name, **{**valid, key: value}).returncode, 0)
