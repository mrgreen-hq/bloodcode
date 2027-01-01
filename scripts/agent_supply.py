"""Offline checks for BloodCode's reviewed dependency pins and workflow layout.

The inputs are data. Never import a build module or execute shell or YAML.
These checks complement the download-time hash checks and workflow review.
"""
import ast
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
# Keep the independent review record explicit. Change a pin here only after
# checking the upstream release and the matching change in the build script.
JARS = {
    "com/fifesoft/rsyntaxtextarea/3.6.0/rsyntaxtextarea-3.6.0.jar":
        "bf00ec1015798edd433c3dfadf0c34a12a395b8c010f8f9fd8ec6ff4f44eb94c",
    "com/google/code/gson/gson/2.13.2/gson-2.13.2.jar":
        "dd0ce1b55a3ed2080cb70f9c655850cda86c206862310009dcb5e5c95265a5e0",
    "com/formdev/flatlaf/3.6.2/flatlaf-3.6.2.jar":
        "32c79dee6d51341a3f8603598415841b4461fe535de2c34bcc8ee40e91e72267",
    "com/google/errorprone/error_prone_annotations/2.41.0/error_prone_annotations-2.41.0.jar":
        "a56e782b5b50811ac204073a355a21d915a2107fce13ec711331ad036f660fcc",
}
JAVA = "21.0.13.1+5"
LIBERICA = {
    "WINDOWS": "254c3c25cfa7320011a549ff2cdb5211c6a25b2499f6b9153d34c870a0ee4bd4",
    "LINUX": "99d36865ef3d3ba73ce5a95cf59bef3f651e5fe29b5dffb3447a05d8426a13d8",
    "SOURCE": "8c4d51dfd9e629330ff009f796f34a7e421d99af6d62e72817e316bc6cc0a687",
}
BLOOD = "67037f4b13d6e8eacfd9f320dac2a02f9f6fe393263bed06d02ba281db2d9ee1"
WORKFLOWS = {"ci.yml", "release.yml"}
ACTIONS = {
    "actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803",
    "actions/upload-artifact@b7c566a772e6b6bfb58ed0dc250532a479d7789f",
    "actions/download-artifact@37930b1c2abaa49bbe596cd826c3c89aef350131",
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


def download(tree, expected):
    urls = [ast.unparse(node.args[0]) if node.args else "" for node in ast.walk(tree)
            if isinstance(node, ast.Call) and ast.unparse(node.func).split(".")[-1] == "urlopen"]
    require(urls == [expected], "Unexpected download source")


def checks_digest(tree, comparison):
    require(any(isinstance(node, ast.If) and isinstance(node.body[0], ast.Raise)
                and ast.unparse(node.test) == comparison for node in ast.walk(tree)),
            "Missing SHA-256 verification")


def desktop(root):
    build = ast.parse(load(root, "desktop/build.py"))
    deps = binding(build, "DEPS")
    require(isinstance(deps, ast.Dict) and len(deps.keys) == len(JARS)
            and ast.literal_eval(deps) == JARS, "Maven pin mismatch")
    download(build, "'https://repo.maven.apache.org/maven2/' + path")
    for value in ["data", "dep.read_bytes()"]:
        checks_digest(build, f"hashlib.sha256({value}).hexdigest() != digest")

    package = ast.parse(load(root, "desktop/package.py"))
    declarations = {
        "JAVA": repr(JAVA),
        "BASE_URL": 'f"https://download.bell-sw.com/java/{JAVA}/"',
        "WINDOWS": 'f"bellsoft-jre{JAVA}-windows-amd64.zip"',
        "LINUX": 'f"bellsoft-jre{JAVA}-linux-amd64.tar.gz"',
        "SOURCE": 'f"bellsoft-jdk{JAVA}-src.tar.gz"',
    }
    for name, expected in declarations.items():
        require(ast.dump(binding(package, name)) == ast.dump(ast.parse(expected, mode="eval").body),
                "Unexpected Liberica declaration: " + name)
    pins = binding(package, "SHA256")
    require(isinstance(pins, ast.Dict) and len(pins.keys) == len(LIBERICA)
            and all(isinstance(k, ast.Name) and isinstance(v, ast.Constant)
                    and LIBERICA.get(k.id) == v.value for k, v in zip(pins.keys, pins.values))
            and {k.id for k in pins.keys} == LIBERICA.keys(), "Liberica pin mismatch")
    download(package, "BASE_URL + name")
    checks_digest(package, "digest.hexdigest() != expected")
    for value in ["target", "partial"]:
        require(any(isinstance(node, ast.Expr) and ast.unparse(node.value) == f"verify({value}, SHA256[name])"
                    for node in ast.walk(package)), "Missing Liberica download or cache check")
    release = ast.parse(load(root, "scripts/release.py"))
    require(ast.literal_eval(binding(release, "SOURCE_SHA")) == LIBERICA["SOURCE"]
            and ast.literal_eval(binding(release, "SOURCE")) == f"bellsoft-jdk{JAVA}-src.tar.gz",
            "Published runtime source differs from build")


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


def workflow(name, text):
    # The two workflows use block-style YAML. Keep policy-sensitive fields
    # explicit and reject alternate layouts for review instead of parsing YAML.
    lines = [line.rstrip() for line in text.splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    ci = name == "ci.yml"
    events = [line for line in lines if re.match(r"^(on:|  \S)", line)]
    expected = (["on:", "  pull_request:", "  contents: read", "  group: ci-${{ github.event.pull_request.number }}",
                 "  cancel-in-progress: true", "  desktop:", "  windows:", "  macos:"] if ci else
                ["on:", "  push:", "  group: prerelease-${{ github.ref }}", "  cancel-in-progress: false", "  publish:"])
    require(events == expected and not any("pull_request_target" in line for line in lines),
            "Unexpected workflow triggers or jobs")
    permissions = [line for line in lines if re.search(r"""\bpermissions['"]?\s*:|:\s*['"]?write\b""", line)]
    require(permissions == (["permissions:"] if ci else
                            ["permissions: {}", "    permissions:", "      contents: write"]),
            "Unexpected workflow permissions")
    handlers = lines[lines.index("on:") + 2:]
    filters = handlers[:next((i for i, line in enumerate(handlers) if not line.startswith(" ")), len(handlers))]
    if ci:
        require(lines.count("    if: github.event.pull_request.draft == false") == 3
                and "    branches: [main]" in filters
                and "    types: [opened, synchronize, reopened, ready_for_review]" in filters,
                "Expected main PR scope and draft guards")
    else:
        require(filters == ["    tags: ['v*.*.*']"] and
                "    if: github.repository == 'mrgreen-hq/bloodcode' && github.ref_type == 'tag' && !github.event.deleted"
                in lines, "Expected release tags only")
    uses = [i for i, line in enumerate(lines) if re.search(r"""\buses['"]?\s*:""", line)]
    require(len(uses) == (6 if ci else 1), "Unexpected number of workflow actions")
    for i in uses:
        action = re.fullmatch(r"      (?:- |  )uses: (actions/[a-z-]+@[0-9a-f]{40})", lines[i])
        require(action and action[1] in ACTIONS, "Expected an approved GitHub Action pinned to a full SHA")
        if "actions/checkout@" in lines[i]:
            options = lines[i + 1:i + 4]
            require("          persist-credentials: false" in options, "Checkout must discard credentials")


def check(root=ROOT):
    try:
        root = root.resolve()
        desktop(root)
        macos(load(root, "scripts/macos.sh"))
        directory = root / ".github/workflows"
        require(directory.resolve() == directory and
                {path.name for path in directory.iterdir() if path.suffix.lower() in {".yml", ".yaml"}} == WORKFLOWS,
                "Unexpected workflow inventory")
        for name in sorted(WORKFLOWS):
            workflow(name, load(root, ".github/workflows/" + name))
    except SupplyError:
        raise
    except (OSError, SyntaxError, ValueError, RuntimeError):
        raise SupplyError("Unreadable or invalid supply-chain input") from None


if __name__ == "__main__":
    try:
        check()
    except SupplyError as error:
        sys.exit(f"BloodCode supply checks failed: {error}")
    print("BloodCode supply checks OK: 4 JARs, Liberica JREs and sources, Blood, PR and release workflows")
