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
        jobs = [{"name": name, "conclusion": "success"} for name in ["macos", "desktop", "windows"]]
        release.validate_jobs(jobs)
        self.assertRaises(ValueError, release.validate_jobs, jobs[:-1])
        jobs[1]["conclusion"] = "skipped"
        self.assertRaises(ValueError, release.validate_jobs, jobs)

    def test_files_and_checksums(self):
        def download(*args):
            self.assertEqual(args[:7], ("gh", "run", "download", "33", "--repo", release.REPO, "--name"))
            name = args[7]
            self.assertEqual(args[8], "--dir")
            (Path(args[9]) / PACKAGES[name]).write_bytes(name.encode())

        with tempfile.TemporaryDirectory() as temp, patch.object(release, "command", download):
            folder = Path(temp)
            files = release.download_assets(33, folder, "1.0.0")
            self.assertEqual([file.name for file in files], [*PACKAGES.values(), "SHA256SUMS"])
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
