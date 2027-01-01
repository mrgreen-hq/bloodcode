"""Promote only the three tested packages of a merged, internal PR. No builds here."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

REPO = "mrgreen-hq/bloodcode"
PACKAGES = {"linux": "linux-x64.tar.gz", "macos": "macos-arm64.zip", "windows": "windows-x64.zip"}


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
    files = [folder / f"BloodCode-{version}-{suffix}" for suffix in PACKAGES.values()]
    require(set(folder.iterdir()) == set(files), "Unexpected release assets")
    lines = []
    for file in files:
        require(file.is_file() and not file.is_symlink() and file.stat().st_size, "Invalid asset")
        digest = hashlib.sha256()
        with file.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        lines.append(f"{digest.hexdigest()}  {file.name}\n")
    sums = folder / "SHA256SUMS"
    sums.write_bytes("".join(lines).encode("ascii"))
    return [*files, sums]


def download_assets(run, folder, version):
    # Keep each CI artifact separate until it has exactly its intended package.
    for name, suffix in PACKAGES.items():
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            command("gh", "run", "download", str(run), "--repo", REPO, "--name", name, "--dir", tmp)
            package = Path(tmp) / f"BloodCode-{version}-{suffix}"
            require(list(Path(tmp).iterdir()) == [package] and package.is_file() and not package.is_symlink(),
                    f"Unexpected {name} artifact")
            package.rename(folder / package.name)
    return assets(folder, version)


def main():
    version = Path("VERSION").read_text().strip()
    tag = "v" + version
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) and os.environ["GITHUB_REF"] == "refs/tags/" + tag,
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
        files = download_assets(run, Path(tmp), version)
        subprocess.run(["gh", "release", "create", tag, "--repo", REPO, "--verify-tag", "--prerelease",
                        "--title", f"BloodCode {version} · Versión preliminar",
                        "--notes-file", f"docs/releases/{version}.md", *files], check=True)


if __name__ == "__main__":
    main()
