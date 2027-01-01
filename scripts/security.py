"""Run BloodCode's fixed, offline supply policy and packaged MCP checks."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import uuid

import agent_supply

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {"policy": ("policy",), "desktop": ("policy", "desktop"),
            "macos": ("policy", "macos"), "all": ("policy", "desktop", "macos")}
BINARIES = {"desktop": "build/desktop/BloodCode.jar", "macos": "build/BloodCode.app/Contents/MacOS/BloodCode"}
POLICY_FILES = ("VERSION", "scripts/security.py", "scripts/agent_supply.py", "desktop/build.py",
                "desktop/package.py", "scripts/macos.sh", "scripts/release.py",
                ".github/workflows/ci.yml", ".github/workflows/release.yml")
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


def fingerprint(root, scope):
    if scope != "policy":
        return file_hash(root, BINARIES[scope])
    inventory = {name: file_hash(root, name) for name in POLICY_FILES}
    return hashlib.sha256(encode(inventory)).hexdigest()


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
                raise subprocess.TimeoutExpired("MCP", 15)
            require(code == 0 and len(output) <= limit)
            return output
        finally:
            deadline.cancel()
            if child.poll() is None:
                child.kill()


def exercise(root, scope, version):
    binary = root / BINARIES[scope]
    if scope == "desktop":
        for source, expected in agent_supply.JARS.items():
            require(file_hash(root, "build/desktop/lib/" + Path(source).name) == expected)
        java = shutil.which("java")
        if not java:
            raise FileNotFoundError()
        require(Path(java).is_absolute() and not Path(java).resolve().is_relative_to(root))
        command = [java, "-jar", str(binary), "--cyber-mcp"]
    else:
        command = [str(binary), "--cyber-mcp"]
    # No inherited Java flags, API credentials or CLI configuration.
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "TMPDIR", "TMP", "TEMP") if key in os.environ}
    env["LANG"] = "en_US.UTF-8"
    frames = requests()
    output = exchange(command, b"".join(map(encode, frames)), root, env)
    validate(frames, output, version)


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


def run(profile, root=ROOT):
    scopes = PROFILES[profile]
    root = root.resolve()
    directory = private_run(root)
    results = []
    version = None
    for scope in scopes:
        row = {"scope": scope, "status": "FAILED"}
        try:
            if scope != "policy" and results[0]["status"] != "PASSED":
                row.update(status="MISSING", reason="policy-blocked")
                continue
            row["sha256"] = fingerprint(root, scope)
            if scope == "policy":
                agent_supply.check(root)
                version = (root / "VERSION").read_text(encoding="ascii").strip()
                require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version))
            else:
                exercise(root, scope, version)
            require(row["sha256"] == fingerprint(root, scope))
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
    try:
        report = run(parser.parse_args().profile)
    except (OSError, ValueError, RuntimeError):
        sys.exit("BloodCode security FAILED. Cannot create private evidence.")
    print(f"BloodCode security {report['profile']} {report['status']} · build/security/{report['id']}/run.json")
    return 0 if report["status"] == "PASSED" else 1


if __name__ == "__main__":
    sys.exit(main())
