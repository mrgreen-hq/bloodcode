import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import release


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
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for suffix in ("linux-x64.tar.gz", "macos-arm64.zip", "windows-x64.zip"):
                (folder / f"BloodCode-1.0.0-{suffix}").write_bytes(b"fixture")
            self.assertRaises(ValueError, release.assets, folder, "1.0.0")
            (folder / release.SOURCE).write_bytes(b"fixture")
            self.assertRaises(ValueError, release.assets, folder, "1.0.0")
            digest = hashlib.sha256(b"fixture").hexdigest()
            with patch.object(release, "SOURCE_SHA", digest):
                files = release.assets(folder, "1.0.0")
                self.assertEqual(files[-1].read_text().count(digest), 4)
                self.assertRaises(ValueError, release.assets, folder, "1.0.0")
