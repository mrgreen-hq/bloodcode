"""Promote only the three tested packages of a merged, internal PR. No builds here."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

if __package__:
    from . import sbom
else:
    import sbom

REPO = "mrgreen-hq/bloodcode"
PACKAGES = {"linux": "linux-x64.tar.gz", "macos": "macos-arm64.zip", "windows": "windows-x64.zip"}
JOBS = {
    "changes": ("Detect package changes",),
    "desktop": ("Prepare Linux toolchain", "Verify desktop and release checks", "Build and test native Linux",
                "Package and launch Linux", "Store Linux"),
    "windows": ("Prepare Windows toolchain", "Build and test native Windows", "Package and launch Windows",
                "Store Windows"),
    "macos": ("Verify and package native macOS", "Store macOS"),
    "verify": ("Require all applicable jobs",),
}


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
    # A documentation-only run can pass verify but cannot supply a release.
    require(sorted(j["name"] for j in jobs) == sorted(JOBS), "Unexpected CI jobs")
    for job in jobs:
        passed = {step["name"] for step in job.get("steps", []) if step["conclusion"] == "success"}
        require(job["conclusion"] == "success" and passed.issuperset(JOBS[job["name"]]), "Incomplete CI")


def package_paths(folder, version):
    return [folder / f"BloodCode-{version}-{suffix}" for suffix in PACKAGES.values()]


def check_files(folder, files):
    require(not folder.is_symlink() and set(folder.iterdir()) == set(files), "Unexpected release assets")
    for file in files:
        require(file.is_file() and not file.is_symlink() and file.stat().st_size, "Invalid asset")


def checksums(files):
    return "".join(f"{sbom.sha256(file)}  {file.name}\n" for file in files).encode("ascii")


def assets(folder, version):
    files = package_paths(folder, version)
    check_files(folder, files)
    inventories = sbom.generate(files, version)
    sums = folder / "SHA256SUMS"
    sums.write_bytes(checksums(files))
    return [*files, *inventories, sums]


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


def release_target():
    version = Path("VERSION").read_text().strip()
    tag = "v" + version
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) and os.environ["GITHUB_REF"] == "refs/tags/" + tag,
            "Tag must match VERSION")
    commit, base, head = command("git", "rev-list", "--parents", "-1", "HEAD").split()
    require(commit == command("git", "rev-parse", tag + "^{commit}")
            and commit == api("branches/main")["commit"]["sha"], "Tag is not the tip of main")
    require(command("git", "rev-parse", "HEAD^{tree}") == command("git", "rev-parse", head + "^{tree}"),
            "Merge tree differs from the tested head")
    return version, commit, base, head


def prepare(folder, version, commit, base, head):
    branch = validate_pr(api(f"commits/{commit}/pulls"), commit, head, base)
    runs = api(f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={head}&per_page=100")
    run = select_run(runs["workflow_runs"], head, branch)
    data = api(f"actions/runs/{run}/jobs?per_page=100")
    require(data["total_count"] == len(JOBS), "Unexpected job count")
    validate_jobs(data["jobs"])
    folder.mkdir()
    download_assets(run, folder, version)


def publish(folder, version, commit, bundle):
    tag = "v" + version
    packages = package_paths(folder, version)
    sums = folder / "SHA256SUMS"
    files = [*packages, *(path.with_name(path.name + ".cdx.json") for path in packages), sums]
    check_files(folder, files)
    require(sums.read_bytes() == checksums(packages), "Changed packages or checksums")
    require(bundle.is_file() and not bundle.is_symlink() and bundle.stat().st_size, "Missing attestation")
    for file in files:
        command("gh", "attestation", "verify", str(file), "--repo", REPO, "--bundle", str(bundle),
                "--signer-workflow", REPO + "/.github/workflows/release.yml",
                "--source-ref", "refs/tags/" + tag, "--source-digest", commit)
    signature = folder / "provenance.sigstore.json"
    signature.write_bytes(bundle.read_bytes())
    files.append(signature)
    digests = {p.name: "sha256:" + sbom.sha256(p) for p in files}

    # On failure leave the draft for inspection. Never overwrite an asset.
    def matching():
        return [r for r in api("releases?per_page=100") if r["tag_name"] == tag]

    require(not matching(), "Release already exists")
    command("gh", "release", "create", tag, "--repo", REPO, "--verify-tag", "--draft", "--prerelease",
            "--title", f"BloodCode {version} · Versión preliminar", "--notes-file", f"docs/releases/{version}.md")
    command("gh", "release", "upload", tag, "--repo", REPO, *map(str, files))
    drafts = matching()
    require(len(drafts) == 1 and drafts[0]["draft"] and drafts[0]["prerelease"], "Unexpected release")
    uploaded = drafts[0]["assets"]
    require(len(uploaded) == len(files) and
            {a["name"]: a["digest"] for a in uploaded if a["state"] == "uploaded"} == digests,
            "Incomplete or changed draft assets")
    require(api("commits/" + tag)["sha"] == commit == api("branches/main")["commit"]["sha"],
            "Release target changed")
    command("gh", "release", "edit", tag, "--repo", REPO, "--draft=false")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "publish"))
    args = parser.parse_args()
    folder = Path(os.environ["RUNNER_TEMP"]) / "promotion"
    version, commit, base, head = release_target()
    if args.phase == "prepare":
        prepare(folder, version, commit, base, head)
    else:
        publish(folder, version, commit, Path(os.environ["BUNDLE"]))


if __name__ == "__main__":
    main()
