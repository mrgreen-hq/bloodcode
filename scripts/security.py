"""Run offline supply, native launcher, MCP and desktop smoke checks."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import uuid

import agent_supply
import sbom

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {"policy": ("policy",), "desktop": ("policy", "desktop"),
            "macos": ("policy", "macos"), "all": ("policy", "desktop", "macos")}
DESKTOP = "BloodCode.exe" if os.name == "nt" else "bloodcode"
MACOS = "build/BloodCode.app/Contents/MacOS/BloodCode"
POLICY_FILES = ("VERSION", "scripts/security.py", "scripts/agent_supply.py", "desktop/build.py",
                "desktop/package.py", "desktop/toolchain.py", "scripts/macos.sh", "scripts/release.py",
                "scripts/sbom.py", "scripts/components.json", "THIRD_PARTY_NOTICES.md", ".github/dependabot.yml",
                ".github/workflows/ci.yml", ".github/workflows/release.yml", ".github/workflows/scorecard.yml")
PROTOCOL = "2025-11-25"
TOOL = "bloodcode_alert_summary"
OMIT = "synthetic-field-must-not-travel"
CASES = (
    ("wazuh", "triage", {"hits": {"hits": [{"_source": {"rule": {"level": "15"}, "notes": OMIT}}]}},
     "Total 1 · Crítica 1 · Alta 0 · Media 0 · Baja 0"),
    ("elastic", "timeline", [{"kibana.alert.severity": "High", "notes": OMIT}, {"signal": {"rule": {"severity": "low"}}}],
     "Total 2 · Crítica 0 · Alta 1 · Media 0 · Baja 1"),
    ("sentinel", "remediation", {"value": [{"properties": {"severity": "Medium", "notes": OMIT}}]},
     "Total 1 · Crítica 0 · Alta 0 · Media 1 · Baja 0"),
)


def require(condition):
    if not condition:
        raise ValueError("Security check failed")


def encode(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def requests():
    frames = []

    def send(method, **params):
        item = {"jsonrpc": "2.0", "method": method, "params": params}
        if method != "notifications/initialized":
            item["id"] = len(frames) + 1
        frames.append(item)

    send("tools/list")
    send("initialize", protocolVersion=PROTOCOL, capabilities={},
         clientInfo={"name": "bloodcode-check", "version": "1"})
    send("notifications/initialized")
    send("tools/list")
    send("prompts/list")
    send("tools/call", name=TOOL, arguments={"platform": "wazuh", "alerts": "[]"})
    send("unknown")
    for platform, skill, alerts, _ in CASES:
        args = {"platform": platform, "alerts": json.dumps(alerts)}
        send("tools/call", name=TOOL, arguments=args)
        send("prompts/get", name="bloodcode_" + skill, arguments=dict(args, caseId="CASE-1"))
    return frames


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def validate(frames, output, version):
    # Never include parser errors or a response fragment in the evidence.
    lines = output.decode("utf-8").splitlines()
    calls = [frame for frame in frames if "id" in frame]
    require(len(lines) == len(calls))
    answers = []
    for line, call in zip(lines, calls):
        reply = json.loads(line, object_pairs_hook=unique)
        require(OMIT not in json.dumps(reply))
        require(reply["jsonrpc"] == "2.0" and type(reply["id"]) is int and reply["id"] == call["id"])
        require(set(reply) in ({"jsonrpc", "id", "result"}, {"jsonrpc", "id", "error"}))
        answers.append(reply)

    require(answers[0]["error"]["code"] == -32002 and answers[5]["error"]["code"] == -32601)
    hello = answers[1]["result"]
    require(hello["protocolVersion"] == PROTOCOL and set(hello["capabilities"]) == {"tools", "prompts"})
    require(hello["serverInfo"] == {"name": "mrgreen-cyber", "version": version})
    tool, = answers[2]["result"]["tools"]
    require(tool["name"] == TOOL and tool["annotations"]["readOnlyHint"] is True
            and tool["annotations"]["idempotentHint"] is True
            and tool["annotations"]["destructiveHint"] is False and tool["annotations"]["openWorldHint"] is False)
    schema = tool["inputSchema"]
    require(schema["additionalProperties"] is False and set(schema["required"]) == {"platform", "alerts"}
            and set(schema["properties"]["platform"]["enum"]) == {p for p, _, _, _ in CASES})
    names = [item["name"] for item in answers[3]["result"]["prompts"]]
    require(sorted(names) == sorted("bloodcode_" + skill for _, skill, _, _ in CASES))
    require(answers[4]["result"]["isError"] is True)
    for i, (_, skill, _, expected) in enumerate(CASES):
        result = answers[6 + 2 * i]["result"]
        require(result["isError"] is False and result["content"] == [{"type": "text", "text": expected}])
        message, = answers[7 + 2 * i]["result"]["messages"]
        require(message["role"] == "user" and message["content"]["type"] == "text")
        draft = message["content"]["text"]
        require(isinstance(draft, str) and all(marker in draft
                                              for marker in (expected, "CASE-1", skill, "No ejecutes comandos")))


def file_hash(root, name):
    path = root / name
    require(path.resolve() == path)
    size = path.stat().st_size
    require(path.is_file() and 0 < size <= 64 * 1024 * 1024)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(131072), b""):
            digest.update(block)
    return digest.hexdigest()


def package_hash(root, package):
    # The executable, guides and notices must match this build and checkout.
    # Never run an arbitrary executable chosen with --package.
    require(package.name == "BloodCode" and package.resolve() == package)
    sources = {DESKTOP: "build/desktop/" + DESKTOP, "licenses/LICENSE": "LICENSE",
               "licenses/THIRD_PARTY_NOTICES.md": "THIRD_PARTY_NOTICES.md"}
    for _, skill, _, _ in CASES:
        name = "cyber/skills/mrgreen-cyber-" + skill + "/SKILL.md"
        sources[name] = "desktop/" + name
    notices = {"licenses/blood/" + n for n in ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt")}
    inventory = {}
    total = 0
    for i, path in enumerate(package.rglob("*")):
        require(i < 4096)
        if path.is_dir():
            require(path.resolve() == path)
            continue
        total += path.stat().st_size
        require(total <= 128 * 1024 * 1024)
        name = path.relative_to(package).as_posix()
        inventory[name] = file_hash(package, name)
    if not (notices | sources.keys()).issubset(inventory):
        raise FileNotFoundError()
    for name, source in sources.items():
        require(file_hash(root, source) == inventory[name])
    runtime = {k: v for k, v in inventory.items() if k not in sources and k not in notices}
    if DESKTOP == "BloodCode.exe":
        require(hashlib.sha256(encode(runtime)).hexdigest() == agent_supply.TK_FILES)
        # Compare the SBOM's declared DLL hashes with the tested binaries as
        # well as checking the independent digest of the full Tcl/Tk tree.
        items = sbom.inventory(root / "scripts/components.json")
        dlls = {"BloodCode/" + name: digest for name, digest in runtime.items() if name.endswith(".dll")}
        require(dlls == {item["files"]["windows"]: item["sha256"] for item in items.values()
                         if item["files"].get("windows", "").endswith(".dll")})
    else:
        require(not runtime)
    return {"sha256": inventory[DESKTOP], "package_sha256": hashlib.sha256(encode(inventory)).hexdigest()}


def fingerprint(root, scope, package):
    if scope == "desktop":
        return package_hash(root, package)
    if scope == "macos":
        return {"sha256": file_hash(root, MACOS)}
    inventory = {name: file_hash(root, name) for name in POLICY_FILES}
    return {"sha256": hashlib.sha256(encode(inventory)).hexdigest()}


def exchange(command, payload, cwd, env):
    # Fixed synthetic transcript fits in one pipe buffer. Bound the read itself,
    # even when a broken binary produces continuous output or never closes stdout.
    limit = 65536
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, cwd=cwd, env=env) as child:
        expired = threading.Event()

        def stop():
            expired.set()
            child.kill()

        deadline = threading.Timer(15, stop)
        deadline.start()
        try:
            child.stdin.write(payload)
            child.stdin.close()
            output = child.stdout.read(limit + 1)
            if len(output) > limit:
                child.kill()
            code = child.wait()
            if expired.is_set():
                raise subprocess.TimeoutExpired(command[-1], 15)
            require(code == 0 and len(output) <= limit)
            return output
        finally:
            deadline.cancel()
            if child.poll() is None:
                child.kill()


def exercise(binary, scope, version):
    # Do not inherit credentials, loader search paths, Tcl settings or CLI state.
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR") if key in os.environ}
    env["LANG"] = "C.UTF-8" if sys.platform == "linux" else "en_US.UTF-8"
    with tempfile.TemporaryDirectory() as work:
        env.update(dict.fromkeys(("HOME", "USERPROFILE", "TMPDIR", "TMP", "TEMP"), work))
        if scope == "desktop":
            output = exchange([str(binary), "--version"], b"", work, env)
            expected = f"BloodCode {version}".encode("ascii")
            require(output in (expected + b"\n", expected + b"\r\n"))
        frames = requests()
        output = exchange([str(binary), "--cyber-mcp"], b"".join(map(encode, frames)), work, env)
        validate(frames, output, version)
        if scope == "desktop":
            gui = {k: os.environ[k] for k in ("DISPLAY", "XAUTHORITY") if k in os.environ}
            require(exchange([str(binary), "--smoke-test"], b"", work, {**env, **gui}) == b"")


def private_run(root):
    parent = root
    for part in ("build", "security"):
        parent = parent / part
        require(parent.resolve() == parent)
        parent.mkdir(mode=0o700, exist_ok=True)
    directory = parent / uuid.uuid4().hex
    directory.mkdir(mode=0o700)
    return directory


def save(path, content):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
        stream.write(content)


def run(profile, root=ROOT, package=None):
    scopes = PROFILES[profile]
    root = root.resolve()
    package = package.absolute() if package is not None else root / "build/dist/BloodCode"
    directory = private_run(root)
    results = []
    version = None
    for scope in scopes:
        row = {"scope": scope, "status": "FAILED"}
        try:
            if scope != "policy" and results[0]["status"] != "PASSED":
                row.update(status="MISSING", reason="policy-blocked")
                continue
            before = fingerprint(root, scope, package)
            row.update(before)
            if scope == "policy":
                agent_supply.check(root)
                version = (root / "VERSION").read_text(encoding="ascii").strip()
                require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version))
            else:
                binary = package / DESKTOP if scope == "desktop" else root / MACOS
                exercise(binary, scope, version)
            require(before == fingerprint(root, scope, package))
            row["status"] = "PASSED"
        except FileNotFoundError:
            row["status"] = "MISSING"
        except subprocess.TimeoutExpired:
            row["reason"] = "timeout"
        except (OSError, ValueError, LookupError, TypeError, RuntimeError, subprocess.SubprocessError):
            row["reason"] = "failed-check"
        finally:
            results.append(row)
    steps = b"".join(map(encode, results))
    save(directory / "steps.jsonl", steps)
    status = "FAILED" if any(r["status"] == "FAILED" for r in results) else (
        "MISSING" if any(r["status"] == "MISSING" for r in results) else "PASSED")
    report = {"id": directory.name, "utc": datetime.now(timezone.utc).isoformat(), "profile": profile,
              "scopes": scopes, "status": status, "steps_sha256": hashlib.sha256(steps).hexdigest()}
    save(directory / "run.json", encode(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--profile", choices=PROFILES, default="policy")
    parser.add_argument("--package", type=Path, help="Extracted BloodCode folder (default: build/dist/BloodCode)")
    args = parser.parse_args()
    if args.package and "desktop" not in PROFILES[args.profile]:
        parser.error("--package requires --profile desktop or all")
    try:
        report = run(args.profile, package=args.package)
    except (OSError, ValueError, RuntimeError):
        sys.exit("BloodCode security FAILED. Cannot create private evidence.")
    print(f"BloodCode security {report['profile']} {report['status']} · build/security/{report['id']}/run.json")
    return 0 if report["status"] == "PASSED" else 1


if __name__ == "__main__":
    sys.exit(main())
