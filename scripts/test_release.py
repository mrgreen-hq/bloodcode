import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import release
else:
    import release


PACKAGES = {
    "linux": "BloodCode-1.0.0-linux-x64.tar.gz",
    "macos": "BloodCode-1.0.0-macos-arm64.zip",
    "windows": "BloodCode-1.0.0-windows-x64.zip",
}


class ReleaseTest(unittest.TestCase):
    def test_internal_merge(self):
        repo = {"full_name": release.REPO}
        pr = {"head": {"sha": "h", "ref": "feature", "repo": repo},
              "base": {"sha": "b", "ref": "main", "repo": repo},
              "merged_at": "2027-01-01", "merge_commit_sha": "m"}
        self.assertEqual("feature", release.validate_pr([pr], "m", "h", "b"))
        for update in [{"merged_at": None}, {"merge_commit_sha": "other"},
                       {"base": dict(pr["base"], ref="feature")},
                       {"head": dict(pr["head"], repo={"full_name": "fork/bloodcode"})}]:
            self.assertRaises(ValueError, release.validate_pr, [dict(pr, **update)], "m", "h", "b")

    def test_run(self):
        run = {"id": 4, "head_branch": "pr", "head_repository": {"full_name": release.REPO},
               "head_sha": "h", "path": ".github/workflows/ci.yml", "event": "pull_request",
               "status": "completed", "conclusion": "success"}
        self.assertEqual(release.select_run([run], "h", "pr"), 4)
        for key in ("status", "conclusion", "head_sha", "head_branch", "path", "event"):
            self.assertRaises(ValueError, release.select_run, [dict(run, **{key: "other"})], "h", "pr")

    @staticmethod
    def full_run():
        return [{"name": name, "conclusion": "success",
                 "steps": [{"name": step, "conclusion": "success"} for step in steps]}
                for name, steps in release.JOBS.items()]

    def test_only_full_builds_are_releasable(self):
        jobs = self.full_run()
        self.assertCountEqual(release.JOBS, ["changes", "desktop", "macos", "windows", "verify"])
        release.validate_jobs(jobs)
        self.assertRaises(ValueError, release.validate_jobs, jobs[:-1])
        self.assertRaises(ValueError, release.validate_jobs, [*jobs, jobs[0]])
        for job in jobs:
            for result in ("skipped", "failure", "cancelled"):
                with self.subTest(name=job["name"], result=result):
                    with patch.dict(job, conclusion=result):
                        self.assertRaises(ValueError, release.validate_jobs, jobs)
                    with patch.dict(job["steps"][-1], conclusion=result):
                        self.assertRaises(ValueError, release.validate_jobs, jobs)
        workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml").read_text()
        for job, steps in release.JOBS.items():
            section = workflow.split(f"\n  {job}:\n")[1].split("\n\n")[0]
            for step in steps:
                self.assertIn(f"- name: {step}\n", section)

    def test_prepare_downloads_only_after_validating_the_full_run(self):
        repo = {"full_name": release.REPO}
        pr = {"head": {"sha": "h", "ref": "pr", "repo": repo}, "merged_at": "2027-01-01",
              "base": {"sha": "b", "ref": "main", "repo": repo}, "merge_commit_sha": "m"}
        run = {"id": 33, "head_branch": "pr", "head_repository": repo, "head_sha": "h",
               "path": ".github/workflows/ci.yml", "event": "pull_request",
               "status": "completed", "conclusion": "success"}
        jobs = self.full_run()
        responses = {
            "commits/m/pulls": [pr],
            "actions/workflows/ci.yml/runs?event=pull_request&head_sha=h&per_page=100": {"workflow_runs": [run]},
            "actions/runs/33/jobs?per_page=100": {"total_count": 5, "jobs": jobs},
        }
        with tempfile.TemporaryDirectory() as root, patch.object(release, "api", responses.__getitem__), \
                patch.object(release, "download_assets") as download:
            folder = Path(root) / "promotion"
            with patch.dict(responses["actions/runs/33/jobs?per_page=100"], total_count=6):
                self.assertRaises(ValueError, release.prepare, folder, "1.0.0", "m", "b", "h")
            with patch.dict(jobs[1], conclusion="skipped"):
                self.assertRaises(ValueError, release.prepare, folder, "1.0.0", "m", "b", "h")
            download.assert_not_called()
            release.prepare(folder, "1.0.0", "m", "b", "h")
            download.assert_called_once_with(33, folder, "1.0.0")

    def test_files_and_checksums(self):
        def download(*args):
            self.assertEqual(args[:7], ("gh", "run", "download", "33", "--repo", release.REPO, "--name"))
            name = args[7]
            self.assertEqual(args[8], "--dir")
            (Path(args[9]) / PACKAGES[name]).write_bytes(name.encode())

        with tempfile.TemporaryDirectory() as temp, patch.object(release, "command", download):
            folder = Path(temp)
            files = release.download_assets(33, folder, "1.0.0")
            expected_names = [*PACKAGES.values(), *(name + ".cdx.json" for name in PACKAGES.values()), "SHA256SUMS"]
            self.assertEqual([file.name for file in files], expected_names)
            self.assertCountEqual(folder.iterdir(), files)
            expected = "".join(f"{hashlib.sha256(name.encode()).hexdigest()}  {file}\n"
                               for name, file in PACKAGES.items())
            self.assertEqual(files[-1].read_bytes(), expected.encode())
            self.assertRaises(ValueError, release.assets, folder, "1.0.0")

    def test_incomplete_or_extra_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for file in PACKAGES.values():
                (folder / file).write_bytes(b"fixture")
            windows = folder / PACKAGES["windows"]
            windows.unlink()
            self.assertRaises(ValueError, release.assets, folder, "1.0.0")
            windows.touch()
            self.assertRaises(ValueError, release.assets, folder, "1.0.0")
            windows.write_bytes(b"fixture")
            for extra in ("runtime-src.tar.gz", "BloodCode-dev.zip", "SHA256SUMS"):
                (folder / extra).write_bytes(b"unexpected")
                self.assertRaises(ValueError, release.assets, folder, "1.0.0")
                (folder / extra).unlink()
            self.assertFalse((folder / "SHA256SUMS").exists())

    def test_artifact_cannot_supply_another_platform(self):
        def download(*args):
            destination = Path(args[-1])
            (destination / PACKAGES["linux"]).write_bytes(b"fixture")
            (destination / PACKAGES["macos"]).write_bytes(b"fixture")

        with tempfile.TemporaryDirectory() as temp, patch.object(release, "command", download):
            with self.assertRaisesRegex(ValueError, "Unexpected linux artifact"):
                release.download_assets(1, Path(temp), "1.0.0")
            self.assertFalse(list(Path(temp).iterdir()))


class PromotionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "promotion"
        self.folder.mkdir()
        for name in PACKAGES.values():
            (self.folder / name).write_bytes(name.encode())
        self.subjects = release.assets(self.folder, "1.0.0")
        self.bundle = self.root / "attestation.jsonl"
        self.bundle.write_bytes(b"synthetic")
        self.drafts = []
        self.fail = ""
        self.operations = []

    def command(self, gh, group, verb, *args):
        self.assertEqual(gh, "gh")
        self.assertEqual(args[1:3], ("--repo", release.REPO))
        self.operations.append(verb)
        if self.fail == verb:
            raise ValueError("interrupted")
        if group == "attestation":
            self.assertEqual(verb, "verify")
            self.assertEqual(Path(args[0]), self.subjects[len(self.operations) - 1])
            self.assertEqual(args[3:], ("--bundle", str(self.bundle), "--signer-workflow",
                                        release.REPO + "/.github/workflows/release.yml",
                                        "--source-ref", "refs/tags/v1.0.0", "--source-digest", "m"))
            return
        self.assertEqual((group, args[0]), ("release", "v1.0.0"))
        if verb == "create":
            for flag in ("--draft", "--prerelease", "--verify-tag"):
                self.assertIn(flag, args)
            self.drafts.append({"tag_name": args[0], "draft": True, "prerelease": True, "assets": []})
        elif verb == "upload":
            signature = self.folder / "provenance.sigstore.json"
            self.assertEqual(signature.read_bytes(), self.bundle.read_bytes())
            self.assertCountEqual(list(map(Path, args[3:])), [*self.subjects, signature])
            for path in map(Path, args[3:]):
                self.drafts[0]["assets"].append({"state": "uploaded", "name": path.name,
                                                  "digest": "sha256:" + release.sbom.sha256(path)})
            if self.fail == "digest":
                self.drafts[0]["assets"][0]["digest"] = "different"
            if self.fail == "incomplete":
                self.drafts[0]["assets"].pop()
        else:
            self.assertEqual((verb, args[3:]), ("edit", ("--draft=false",)))

    def api(self, endpoint):
        return {"releases?per_page=100": self.drafts, "commits/v1.0.0": {"sha": "m"},
                "branches/main": {"commit": {"sha": "other" if self.fail == "main" else "m"}}}[endpoint]

    def publish(self):
        with patch.object(release, "command", self.command), patch.object(release, "api", self.api):
            release.publish(self.folder, "1.0.0", "m", self.bundle)

    def test_verify_before_draft_and_publish_last(self):
        self.publish()
        self.assertEqual(self.operations, ["verify"] * 7 + ["create", "upload", "edit"])

    def test_failed_promotion_never_publishes(self):
        for self.fail in ("verify", "create", "upload", "digest", "incomplete", "main"):
            with self.subTest(failure=self.fail):
                self.operations.clear()
                self.drafts.clear()
                (self.folder / "provenance.sigstore.json").unlink(missing_ok=True)
                with self.assertRaises(ValueError):
                    self.publish()
                self.assertNotIn("edit", self.operations)
                if self.fail == "verify":
                    self.assertNotIn("create", self.operations)

    def test_existing_draft_is_not_replaced(self):
        self.drafts.append({"tag_name": "v1.0.0"})
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.publish()
        self.assertNotIn("create", self.operations)

    def test_missing_bundle_and_changed_package(self):
        self.assertRaises(ValueError, release.publish, self.folder, "1.0.0", "m", self.root / "missing")
        self.subjects[0].write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "checksums"):
            self.publish()
        self.assertFalse(self.operations)
