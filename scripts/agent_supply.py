"""Offline checks for BloodCode's reviewed dependency pins and workflow layout.

The inputs are data. Never import a build module or execute shell or YAML.
These checks complement the download-time hash checks and workflow review.
"""
import ast
from pathlib import Path
import re
import sys
from textwrap import dedent

ROOT = Path(__file__).resolve().parents[1]
# Keep the independent review record explicit. Change a pin here only after
# checking the upstream release and the matching change in the build script.
BLOOD_RELEASE = "https://github.com/anomalyco/blood/releases/download/v0.0.28/"
LINUX = "6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b"
WINDOWS = "096ab95093b94792736121437f43f5eed7a240d14030196c126db79dd1f6aa0b"
TK_MSI = "86f7c339a885a19306877281c058c8d49df713624b7ed686f66993e0d16ce5b1"
# SHA-256 of security.encode({relative_posix_path: sha256_hex}) for the
# 925 runtime files selected from the verified Windows Tcl/Tk installation.
TK_FILES = "eef462a6886daccf6f3095ab33fd56d2843b4dcf4507a684702c623288a26440"
BLOOD = "67037f4b13d6e8eacfd9f320dac2a02f9f6fe393263bed06d02ba281db2d9ee1"
WORKFLOWS = {"ci.yml", "release.yml", "scorecard.yml"}
ACTIONS = {
    "actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6",  # v4.2.2
    "ossf/scorecard-action@23f22cd43608bae7a1f1fa2603d7314dee9538a5",  # v2.6.0
    "actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803",
    "actions/upload-artifact@b7c566a772e6b6bfb58ed0dc250532a479d7789f",
}


class SupplyError(ValueError):
    """Only fixed diagnostics from the policy may reach the console."""


def require(ok, message):
    if not ok:
        raise SupplyError(message)


def load(root, name):
    path = root / name
    require(path.resolve() == path and path.is_file() and path.stat().st_size <= 262144,
            "Missing, linked or oversized input: " + name)
    return path.read_text(encoding="utf-8")


def binding(tree, name):
    values = [node.value for node in tree.body if isinstance(node, ast.Assign)
              and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
              and node.targets[0].id == name]
    require(len(values) == 1, "Expected one declaration of " + name)
    return values[0]


def literal(tree, name, expected):
    value = binding(tree, name)
    require(ast.literal_eval(value) == expected and
            (not isinstance(value, ast.Dict) or len(value.keys) == len(expected)), "Mismatch in " + name)


def ensure_calls(tree, expected):
    calls = {ast.dump(node) for node in ast.walk(tree) if isinstance(node, ast.Call)}
    for expression in expected:
        require(ast.dump(ast.parse(expression, mode="eval").body) in calls, "Missing verification or build step")


def toolchain(root):
    tree = ast.parse(load(root, "desktop/toolchain.py"))
    literal(tree, "BASE", BLOOD_RELEASE + "blood-0.0.28-")
    literal(tree, "TK", ("https://www.python.org/ftp/python/3.13.7/amd64/tcltk.msi", TK_MSI))
    for name, suffix, sha in (("LINUX", "linux-x86_64.tar.gz", LINUX), ("WINDOWS", "windows-x86_64.zip", WINDOWS)):
        pin = ast.parse(f'(BASE + "{suffix}", "{sha}")', mode="eval").body
        require(ast.dump(binding(tree, name)) == ast.dump(pin), "Unexpected compiler origin or SHA-256")

    # Check entire download and verification sequences in order. Merely finding
    # a call to verify somewhere would also accept extraction before verification.
    def procedure(name):
        matches = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
        require(len(matches) == 1, "Expected one definition of " + name)
        return matches[0].body

    def statements(body, source):
        return [ast.dump(n) for n in body] == [ast.dump(n) for n in ast.parse(dedent(source)).body]

    verify = procedure("verify")
    require(verify and isinstance(verify[-1], ast.If) and isinstance(verify[-1].body[0], ast.Raise)
            and ast.unparse(verify[-1].test) == "digest.hexdigest() != expected"
            and statements(verify[:-1], '''
                digest = hashlib.sha256()
                with path.open("rb") as data:
                    for block in iter(lambda: data.read(1024 * 1024), b""):
                        digest.update(block)
            '''), "Expected SHA-256 of the downloaded file")
    require(statements(procedure("fetch"), '''
        url, digest = pin
        dest = folder / url.rsplit("/", 1)[1]
        subprocess.run(["curl", "--disable", "--proto", "=https", "--proto-redir", "=https",
                        "-fsSL", "--retry", "3", "-o", dest, url], check=True)
        verify(dest, digest)
        return dest
    '''), "Expected HTTPS download and digest verification before extraction")
    prepare = procedure("prepare")
    require(len(prepare) >= 3 and statements(prepare[-3:-1], '''
        package = fetch(output, WINDOWS if os.name == "nt" else LINUX)
        subprocess.run(["tar", "-xf", package, "-C", compiler], check=True)
    '''), "Expected verified compiler archive before extraction")
    require(isinstance(prepare[-1], ast.If) and statements(prepare[-1].body[:2], '''
        archive = fetch(output, TK)
        subprocess.run(["msiexec.exe", "/a", archive, "/qn", "/norestart",
                        "TARGETDIR=" + str(output / "tk")], check=True)
    '''), "Expected verified Tcl/Tk administrative extraction")
    require(sum(isinstance(n, ast.Call) and ast.unparse(n.func) == "subprocess.run"
                for n in ast.walk(tree)) == 3, "Unexpected toolchain extraction steps")


def desktop(root):
    build = ast.parse(load(root, "desktop/build.py"))
    literal(build, "SHARED", ("agent_safety", "cyber_tools", "cyber_mcp", "disk", "lex", "mrgreen", "transport"))
    literal(build, "VIEWS", ("explorer", "editor", "agents", "cyber", "shell"))
    ensure_calls(build, [
        'os.environ.update(BLOOD_OFFLINE="1", BLOOD_CPU="generic")',
        'subprocess.check_output([blood, "version"], text=True).startswith("blood 0.0.28 ")',
        'run(blood, "test", "--release", "--engine", "native", "--guard")',
        'run(blood, "build", "--release", "bloodcode.main", "-o", str(folder / name))',
    ])
    package = ast.parse(load(root, "desktop/package.py"))
    literal(package, "SKILLS", ("triage", "timeline", "remediation"))
    literal(package, "DLLS", ("tcl86t.dll", "tk86t.dll", "zlib1.dll"))
    literal(package, "BLOOD_NOTICES", ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"))
    literal(package, "TK_REQUIRED", ("tcl8.6/init.tcl", "tk8.6/tk.tcl", "tk8.6/ttk/ttk.tcl", "tk8.6/license.terms"))
    literal(package, "MSGCAT", "tcl8/8.5/msgcat-1.6.1.tm")
    for tree in (build, package):
        require(not any(isinstance(node, ast.Call) and ast.unparse(node.func).split(".")[-1] == "urlopen"
                        for node in ast.walk(tree)), "Only toolchain setup should download files")
    release = ast.parse(load(root, "scripts/release.py"))
    literal(release, "PACKAGES",
            {"linux": "linux-x64.tar.gz", "windows": "windows-x64.zip", "macos": "macos-arm64.zip"})


def macos(text):
    steps = [line.strip() for line in text.replace("\\\n", "").splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    commands = [" ".join(line.split()) for line in steps]
    download = ('curl -fLsS --retry 3 -o "$archive" https://github.com/anomalyco/blood/'
                'releases/download/v0.0.28/blood-0.0.28-macos-arm64.tar.gz')
    require(commands[:1] == ["set -eu"] and download in commands,
            "Expected pinned Blood compiler download with error handling")
    pos = commands.index(download)
    require(steps[pos + 1:pos + 3] == [f'echo "{BLOOD}  $archive" | shasum -a 256 -c -',
                                      'tar -xzf "$archive" -C "$tool"'],
            "Expected Blood SHA-256 verification before extraction")
    require("python3 -B scripts/security.py --profile macos" in commands, "Missing macOS MCP check")


def ci_jobs(lines):
    for name in ("desktop", "windows", "macos"):
        start = lines.index(f"  {name}:")
        require(lines[start + 1:start + 3] == ["    needs: changes", "    if: needs.changes.outputs.build == 'true'"],
                "Unexpected platform guard")
    changes = lines[lines.index("  changes:"):lines.index("  desktop:")]
    gate = lines[lines.index("  verify:"):]
    require(changes[1:3] == ["    if: github.event.pull_request.draft == false", "    runs-on: ubuntu-slim"]
            and "      build: ${{ steps.scope.outputs.build }}" in changes
            and '          git diff --name-only --no-renames -z "$BASE" "$GITHUB_SHA" > "$RUNNER_TEMP/paths"' in changes
            and "          python3 -B scripts/check.py" in changes, "Expected PR scope detection")
    require(gate[1:4] == ["    needs: [changes, desktop, windows, macos]",
                           "    if: always() && github.event.pull_request.draft == false",
                           "    runs-on: ubuntu-slim"]
            and "            success/true/success/success/success|success/false/skipped/skipped/skipped) exit 0 ;;" in gate
            and gate[-2:] == ['            *) echo "Incomplete CI" >&2; exit 1 ;;', '          esac'],
            "Expected final CI verdict")
    require(not any("uses:" in line for line in changes + gate), "Unexpected action in lightweight job")
    harness = "-B scripts/security.py --profile desktop --package"
    for current, following, command in (
            ("desktop", "windows", f'xvfb-run -a python3 {harness} "$RUNNER_TEMP/BloodCode"'),
            ("windows", "macos", rf'python {harness} "$dir\BloodCode"')):
        job = lines[lines.index(f"  {current}:"):lines.index(f"  {following}:")]
        test = "          " + command
        upload = next((i for i, line in enumerate(job) if "uses: actions/upload-artifact@" in line), -1)
        require(test in job and job.index(test) < upload, "Expected extracted package tests before upload")


def workflow(name, text):
    # These workflows use block-style YAML. Reject alternate layouts for review.
    lines = [line.rstrip() for line in text.splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    headers = [line for line in lines if re.match(r"^(on:|  \S)", line)]
    permissions = [line for line in lines if re.search(r"""\bpermissions['"]?\s*:|:\s*['"]?write\b""", line)]
    job_permissions = [line.strip() for line in lines if re.match(r"^      [a-z-]+: (read|write|none)$", line)]
    require(not any("pull_request_target" in line or "continue-on-error:" in line for line in lines),
            "Unexpected trigger or error handling")
    start = lines.index("on:") + 2
    filters = lines[start:next(i for i in range(start, len(lines)) if not lines[i].startswith(" "))]
    if name == "ci.yml":
        require(headers == ["on:", "  pull_request:", "  contents: read",
                            "  group: ci-${{ github.event.pull_request.number }}", "  cancel-in-progress: true",
                            "  changes:", "  desktop:", "  windows:", "  macos:", "  verify:"]
                and filters == ["    types: [opened, synchronize, reopened, ready_for_review]", "    branches: [main]"]
                and not job_permissions
                and permissions == ["permissions:", "    permissions: {}", "    permissions: {}"],
                "Unexpected CI triggers, jobs or permissions")
        ci_jobs(lines)
        expected = ["actions/checkout", "actions/upload-artifact"] * 3
    elif name == "release.yml":
        require(headers == ["on:", "  push:", "  group: prerelease-${{ github.ref }}",
                            "  cancel-in-progress: false", "  publish:"]
                and filters == ["    tags: ['v*.*.*']"]
                and job_permissions == ["contents: write", "actions: read", "pull-requests: read",
                                        "id-token: write", "attestations: write"]
                and "    if: github.repository == 'mrgreen-hq/bloodcode' && github.ref_type == 'tag' && !github.event.deleted"
                in lines and permissions == ["permissions: {}", "    permissions:", "      contents: write",
                                             "      id-token: write", "      attestations: write"],
                "Unexpected release triggers, jobs or permissions")
        require([line for line in lines if "run:" in line or "subject-" in line or "BUNDLE:" in line] == [
            "        run: python3 -B scripts/release.py prepare",
            "          subject-path: ${{ runner.temp }}/promotion/*",
            "          BUNDLE: ${{ steps.provenance.outputs.bundle-path }}",
            "        run: python3 -B scripts/release.py publish",
        ], "Expected attestation before publication")
        expected = ["actions/checkout", "actions/attest"]
    else:
        require(headers == ["on:", "  push:", "  group: scorecard-${{ github.ref }}",
                            "  cancel-in-progress: true", "  analysis:"]
                and filters == ["    branches: [main]"]
                and job_permissions == ["contents: read", "id-token: write"]
                and permissions == ["permissions: {}", "    permissions:", "      id-token: write"]
                and "    if: github.repository == 'mrgreen-hq/bloodcode'" in lines
                and "          publish_results: true" in lines
                and "          fail_on_publish_error: true" in lines
                and not any("run:" in line or "env:" in line for line in lines),
                "Unexpected Scorecard configuration")
        expected = ["actions/checkout", "ossf/scorecard-action"]
    uses = [i for i, line in enumerate(lines) if re.search(r"""\buses['"]?\s*:""", line)]
    require(len(uses) == len(expected), "Unexpected number of workflow actions")
    for i, origin in zip(uses, expected):
        action = re.fullmatch(r"      (?:- |  )uses: ([a-z-]+/[a-z-]+@[0-9a-f]{40})", lines[i])
        require(action and action[1] in ACTIONS and action[1].split("@")[0] == origin,
                "Expected an approved GitHub Action pinned to a full SHA")
        if origin == "actions/checkout":
            require("          persist-credentials: false" in lines[i + 1:i + 4], "Checkout must discard credentials")


def dependabot(text):
    require(text.splitlines() == [
        "version: 2", "updates:", '  - package-ecosystem: "github-actions"', '    directory: "/"',
        "    schedule:", '      interval: "weekly"', "    groups:", "      github-actions:",
        "        patterns:", '          - "*"',
    ], "Expected weekly grouped Actions updates")


def check(root=ROOT):
    try:
        root = root.resolve()
        toolchain(root)
        desktop(root)
        macos(load(root, "scripts/macos.sh"))
        dependabot(load(root, ".github/dependabot.yml"))
        directory = root / ".github/workflows"
        require(directory.resolve() == directory and
                {path.name for path in directory.iterdir() if path.suffix.lower() in {".yml", ".yaml"}} == WORKFLOWS,
                "Unexpected workflow inventory")
        for name in sorted(WORKFLOWS):
            workflow(name, load(root, ".github/workflows/" + name))
    except SupplyError:
        raise
    except (OSError, SyntaxError, ValueError, RuntimeError, StopIteration):
        raise SupplyError("Unreadable or invalid supply-chain input") from None


if __name__ == "__main__":
    try:
        check()
    except SupplyError as error:
        sys.exit(f"BloodCode supply checks failed: {error}")
    print("BloodCode supply checks OK: Blood, Tcl/Tk, native packages, Dependabot, PR, release and Scorecard workflows")
