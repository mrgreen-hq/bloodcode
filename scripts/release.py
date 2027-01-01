"""Promote only the three tested packages of a merged, internal PR. No builds here."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

REPO = "mrgreen-hq/bloodcode"
SOURCE = "bellsoft-jdk21.0.13.1+5-src.tar.gz"
SOURCE_SHA = "8c4d51dfd9e629330ff009f796f34a7e421d99af6d62e72817e316bc6cc0a687"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def api(endpoint):
    return json.loads(command("gh", "api", f"repos/{REPO}/{endpoint}"))


def validate_pr(prs, commit, head, base):
    candidates = [p for p in prs if p["merged_at"] and p["merge_commit_sha"] == commit
                  and p["base"]["ref"] == "main" and p["base"]["repo"]["full_name"] == REPO
                  and p["base"]["sha"] == base and p["head"]["sha"] == head
                  and p["head"]["repo"]["full_name"] == REPO]
    require(len(candidates) == 1, "Expected a single internal PR merged into main")
    return candidates[0]["head"]["ref"]


def select_run(runs, head, branch):
    matches = [r for r in runs if r["head_sha"] == head and r["head_branch"] == branch
               and r["head_repository"]["full_name"] == REPO and r["event"] == "pull_request"
               and r["path"] == ".github/workflows/ci.yml" and r["status"] == "completed"
               and r["conclusion"] == "success"]
    require(matches, "Missing successful PR run")
    return max(r["id"] for r in matches)


def validate_jobs(jobs):
    require(sorted(j["name"] for j in jobs) == ["desktop", "macos", "windows"]
            and all(j["conclusion"] == "success" for j in jobs), "Incomplete CI")


def assets(folder, version):
    names = [f"BloodCode-{version}-{suffix}" for suffix in
             ("linux-x64.tar.gz", "macos-arm64.zip", "windows-x64.zip")] + [SOURCE]
    files = [folder / name for name in names]
    require(set(folder.iterdir()) == set(files), "Unexpected release assets")
    lines = []
    for file in files:
        require(file.is_file() and not file.is_symlink() and file.stat().st_size, "Invalid asset")
        digest = hashlib.sha256()
        with file.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        if file.name == SOURCE:
            require(digest.hexdigest() == SOURCE_SHA, "Wrong runtime sources")
        lines.append(f"{digest.hexdigest()}  {file.name}\n")
    sums = folder / "SHA256SUMS"
    sums.write_text("".join(lines), encoding="ascii")
    return [*files, sums]


def main():
    version = Path("VERSION").read_text().strip()
    tag = "v" + version
    require(re.fullmatch(r"\d+\.\d+\.\d+", version) and os.environ["GITHUB_REF"] == "refs/tags/" + tag,
            "Tag must match VERSION")
    commit, base, head = command("git", "rev-list", "--parents", "-1", "HEAD").split()
    require(commit == command("git", "rev-parse", tag + "^{commit}")
            and commit == api("branches/main")["commit"]["sha"], "Tag is not the tip of main")
    require(command("git", "rev-parse", "HEAD^{tree}") == command("git", "rev-parse", head + "^{tree}"),
            "Merge tree differs from the tested head")
    branch = validate_pr(api(f"commits/{commit}/pulls"), commit, head, base)
    runs = api(f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={head}&per_page=100")
    run = select_run(runs["workflow_runs"], head, branch)
    data = api(f"actions/runs/{run}/jobs?per_page=100")
    require(data["total_count"] == 3, "Unexpected job count")
    validate_jobs(data["jobs"])
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("linux", "macos", "windows"):
            command("gh", "run", "download", str(run), "--repo", REPO, "--name", name, "--dir", tmp)
        files = assets(Path(tmp), version)
        subprocess.run(["gh", "release", "create", tag, "--repo", REPO, "--verify-tag", "--prerelease",
                        "--title", f"BloodCode {version} · Versión preliminar",
                        "--notes-file", f"docs/releases/{version}.md", *files], check=True)


if __name__ == "__main__":
    main()
