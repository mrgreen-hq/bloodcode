"""Security harness tests without Java, GUI, packaged binaries or live services."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import security


def transcript():
    hello = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}, "prompts": {}},
             "serverInfo": {"name": "mrgreen-cyber", "version": "1.2.3"}}
    tool = {"name": "bloodcode_alert_summary",
            "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False,
                            "idempotentHint": True},
            "inputSchema": {"additionalProperties": False, "required": ["alerts", "platform"],
                            "properties": {"platform": {"enum": ["wazuh", "elastic", "sentinel"]}}}}
    prompts = [{"name": "bloodcode_" + skill} for skill in ("timeline", "triage", "remediation")]
    answers = {1: -32002, 2: hello, 4: {"tools": [tool]}, 5: {"prompts": prompts}, 6: {"isError": True}, 7: -32601}
    for i, (_, skill, _, summary) in enumerate(security.CASES):
        answers[8 + 2 * i] = {"content": [{"type": "text", "text": summary}], "isError": False}
        draft = "CASE-1 " + skill + " " + summary + " No ejecutes comandos"
        answers[9 + 2 * i] = {"messages": [{"role": "user", "content": {"type": "text", "text": draft}}]}
    lines = []
    for ident, answer in answers.items():
        msg = {"id": ident, "jsonrpc": "2.0"}
        if isinstance(answer, int):
            msg["error"] = {"code": answer}
        else:
            msg["result"] = answer
        lines.append(security.encode(msg))
    return b"".join(lines)


class SecurityTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        for name in (*security.POLICY_FILES, *security.BINARIES.values()):
            path = self.root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b"1.2.3")
        self.mock(security.agent_supply, "check", return_value=None)
        self.mock(security.agent_supply, "JARS", {})
        self.mock(security.shutil, "which", return_value=sys.executable)
        self.exchange = security.exchange
        self.child = self.mock(security, "exchange", return_value=transcript())

    def mock(self, target, name, *args, **kwargs):
        patcher = patch.object(target, name, *args, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def evidence(self, profile):
        run = security.run(profile, self.root)
        directory = self.root / "build/security" / run["id"]
        steps = (directory / "steps.jsonl").read_bytes()
        report = (directory / "run.json").read_bytes()
        self.assertEqual(json.loads(report)["steps_sha256"], hashlib.sha256(steps).hexdigest())
        for forbidden in [b"do-not-log", str(self.root).encode(), security.OMIT.encode(), b"CASE-1"]:
            self.assertNotIn(forbidden, report + steps)
        if os.name == "posix":
            for path in [directory, *directory.iterdir()]:
                self.assertEqual(path.stat().st_mode & 0o077, 0)
        return run, [json.loads(line) for line in steps.splitlines()]

    def test_policy_is_independent_and_runs_are_unique(self):
        one, steps = self.evidence("policy")
        two, _ = self.evidence("policy")
        self.assertNotEqual(one["id"], two["id"])
        self.assertEqual([s["scope"] for s in steps], ["policy"])
        self.assertEqual(one["status"], "PASSED")
        self.child.assert_not_called()

    def test_only_expected_commands_and_environment(self):
        with patch.dict(os.environ, {"JAVA_TOOL_OPTIONS": "do-not-log", "SECRET": "do-not-log"}):
            report, steps = self.evidence("all")
        self.assertEqual(report["status"], "PASSED")
        self.assertEqual([s["scope"] for s in steps], ["policy", "desktop", "macos"])
        desktop, macos = self.child.call_args_list
        self.assertEqual(desktop.args[0], [sys.executable, "-jar", str(self.root / "build/desktop/BloodCode.jar"),
                                          "--cyber-mcp"])
        self.assertEqual(macos.args[0], [str(self.root / "build/BloodCode.app/Contents/MacOS/BloodCode"), "--cyber-mcp"])
        for call in self.child.call_args_list:
            self.assertNotIn("JAVA_TOOL_OPTIONS", call.args[3])
            self.assertNotIn("SECRET", call.args[3])
            frames = [json.loads(line) for line in call.args[1].splitlines()]
            self.assertNotIn("id", frames[2])
            self.assertEqual(frames[2]["method"], "notifications/initialized")
            selected = [frame["params"]["arguments"]["platform"] for frame in frames
                        if frame["method"] == "prompts/get"]
            self.assertEqual(selected, ["wazuh", "elastic", "sentinel"])

    def test_subprocess_over_budget_is_stopped(self):
        with patch("subprocess.Popen") as launch, patch("threading.Timer") as timer:
            child = launch.return_value.__enter__.return_value
            child.stdin = io.BytesIO()
            child.stdout = io.BytesIO(b"x" * 100000)
            child.poll.return_value = 1
            with self.assertRaises(ValueError):
                self.exchange(["fixture"], b"{}", self.root, {})
            child.kill.assert_called_once()
            self.assertEqual(child.stdout.tell(), 65537)
            self.assertEqual(timer.call_args.args[0], 15)
            timer.return_value.cancel.assert_called_once()
            self.assertIs(launch.call_args.kwargs["stderr"], subprocess.DEVNULL)
            self.assertFalse(launch.call_args.kwargs.get("shell"))

    def test_missing_artifact(self):
        (self.root / security.BINARIES["desktop"]).unlink()
        report, steps = self.evidence("desktop")
        self.assertEqual(report["status"], "MISSING")
        self.assertEqual(steps[-1]["status"], "MISSING")
        self.child.assert_not_called()

    def test_policy_failure_blocks_processes(self):
        security.agent_supply.check.side_effect = ValueError("do-not-log")
        report, steps = self.evidence("all")
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual([s["status"] for s in steps], ["FAILED", "MISSING", "MISSING"])
        self.child.assert_not_called()

    def test_invalid_responses_fail_closed(self):
        valid = transcript()
        for response in [b"do-not-log", valid[:-5], valid + valid, valid.replace(b"-32002", b"-32003"),
                         valid.replace(b"1.2.3", b"1.2.4"), valid.replace(b"CASE-1", security.OMIT.encode()),
                         valid.replace(b"timeline", b"other"), valid.replace(b"Total 2", b"Total 3"),
                         valid.replace(b'"readOnlyHint":true', b'"readOnlyHint":false'),
                         valid.replace(b'"id":1,', b'"id":1,"id":1,'), valid.replace(b'"id":1,', b'"id":true,')]:
            self.child.return_value = response
            report, _ = self.evidence("macos")
            self.assertEqual(report["status"], "FAILED")

    def test_timeout_and_changes_to_binary_are_failures(self):
        self.child.side_effect = subprocess.TimeoutExpired("do-not-log", 15)
        report, steps = self.evidence("desktop")
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(steps[-1]["reason"], "timeout")

        def change(*args, **kwargs):
            (self.root / security.BINARIES["desktop"]).write_bytes(b"changed")
            return transcript()

        self.child.side_effect = change
        self.assertEqual(self.evidence("desktop")[0]["status"], "FAILED")

    @unittest.skipUnless(os.name == "posix", "POSIX links")
    def test_reject_symlink_destinations(self):
        destination = self.root / "outside"
        destination.mkdir()
        (self.root / "build/security").symlink_to(destination, target_is_directory=True)
        with self.assertRaises(ValueError):
            security.run("policy", self.root)
        self.assertEqual(list(destination.iterdir()), [])
