"""Security harness tests without a GUI, packaged binaries or live services."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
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
        self.package = self.root / "Test extraction" / "BloodCode"
        self.launcher = self.package / security.DESKTOP
        self.build = self.root / "build/desktop" / security.DESKTOP
        for name in (*security.POLICY_FILES, security.MACOS):
            self.write(self.root / name)
        for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
            self.write(self.root / name)
            self.write(self.package / "licenses" / name)
        for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"):
            self.write(self.package / "licenses/blood" / name)
        for skill in ("triage", "timeline", "remediation"):
            name = f"cyber/skills/mrgreen-cyber-{skill}/SKILL.md"
            self.write(self.root / "desktop" / name)
            self.write(self.package / name)
        self.write(self.launcher)
        self.write(self.build)
        if os.name == "nt":
            self.windows_runtime()
        self.mock(security.agent_supply, "check", return_value=None)
        self.exchange = security.exchange
        self.child = self.mock(security, "exchange", side_effect=self.response)

    def windows_runtime(self):
        runtime = {}
        for name in ("tk86t.dll", "tcl86t.dll", "zlib1.dll", "lib/tcl8.6/init.tcl"):
            self.write(self.package / name)
            runtime[name] = hashlib.sha256(b"1.2.3").hexdigest()
        self.mock(security.agent_supply, "TK_FILES", hashlib.sha256(security.encode(runtime)).hexdigest())
        inventory = json.loads(security.sbom.INVENTORY.read_bytes())
        for item in inventory.values():
            if "sha256" in item:
                item["sha256"] = runtime[Path(item["files"]["windows"]).name]
        (self.root / "scripts/components.json").write_bytes(security.encode(inventory))

    @staticmethod
    def write(path):
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(b"1.2.3")

    @staticmethod
    def response(command, payload, cwd, env):
        return {"--version": b"BloodCode 1.2.3\r\n", "--cyber-mcp": transcript(), "--smoke-test": b""}[command[1]]

    def mock(self, target, name, *args, **kwargs):
        patcher = patch.object(target, name, *args, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def evidence(self, profile):
        run = security.run(profile, self.root, self.package)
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

    def test_promotion_inputs_affect_policy_fingerprint(self):
        before = security.fingerprint(self.root, "policy", self.package)
        for name in ("scripts/sbom.py", "scripts/components.json", "THIRD_PARTY_NOTICES.md",
                     ".github/dependabot.yml", ".github/workflows/scorecard.yml"):
            path = self.root / name
            original = path.read_bytes()
            path.write_bytes(b"changed")
            self.assertNotEqual(before, security.fingerprint(self.root, "policy", self.package))
            path.write_bytes(original)

    def test_only_expected_commands_and_environment(self):
        private = dict.fromkeys(("TCL_LIBRARY", "TK_LIBRARY", "TCLLIBPATH", "LD_PRELOAD", "MRGREEN_API_KEY",
                                 "HOME", "USERPROFILE", "SECRET", "PATH"), "do-not-log")
        with patch.dict(os.environ, {**private, "DISPLAY": ":99", "XAUTHORITY": "gui-only"}):
            report, steps = self.evidence("all")
        self.assertEqual(report["status"], "PASSED")
        self.assertEqual([s["scope"] for s in steps], ["policy", "desktop", "macos"])
        self.assertEqual(steps[1]["sha256"], hashlib.sha256(b"1.2.3").hexdigest())
        self.assertEqual(len(steps[1]["package_sha256"]), 64)
        version, desktop, smoke, macos = self.child.call_args_list
        self.assertEqual(version.args[:2], ([str(self.launcher), "--version"], b""))
        self.assertEqual(desktop.args[0], [str(self.launcher), "--cyber-mcp"])
        self.assertEqual(smoke.args[:2], ([str(self.launcher), "--smoke-test"], b""))
        self.assertEqual(smoke.args[3]["DISPLAY"], ":99")
        self.assertEqual(smoke.args[3]["XAUTHORITY"], "gui-only")
        self.assertEqual(macos.args[0], [str(self.root / "build/BloodCode.app/Contents/MacOS/BloodCode"), "--cyber-mcp"])
        for call in self.child.call_args_list:
            self.assertNotIn("do-not-log", call.args[3].values())
            self.assertEqual(call.args[2], call.args[3]["HOME"])
            self.assertFalse(Path(call.args[2]).exists())
            if call != smoke:
                self.assertNotIn("DISPLAY", call.args[3])
                self.assertNotIn("XAUTHORITY", call.args[3])
        for call in (desktop, macos):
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
        self.launcher.unlink()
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
        self.child.side_effect = None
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

        def change(command, *args):
            if command[1] == "--smoke-test":
                self.launcher.write_bytes(b"changed")
            return self.response(command, *args)

        self.child.side_effect = change
        self.assertEqual(self.evidence("desktop")[0]["status"], "FAILED")
        self.assertEqual(self.child.call_count, 4)

    def test_launcher_and_smoke_must_succeed(self):
        for bad in ([b"BloodCode 9.9.9\n"], [b"BloodCode 1.2.3\n", transcript(), b"do-not-log"],
                    [b"BloodCode 1.2.3\n", transcript(), ValueError("do-not-log")]):
            self.child.side_effect = bad
            self.assertEqual(self.evidence("desktop")[0]["status"], "FAILED")

    def test_reject_extra_files_and_wrong_build_before_launch(self):
        for item in (self.launcher, self.build, self.package / "cyber/skills/mrgreen-cyber-triage/SKILL.md",
                     self.package / "licenses/LICENSE", self.package / "other.dll"):
            present = item.exists()
            item.write_bytes(b"do-not-log")
            self.assertEqual(self.evidence("desktop")[0]["status"], "FAILED")
            self.child.assert_not_called()
            if present:
                self.write(item)
            else:
                item.unlink()

    def test_windows_runtime_tree_must_match(self):
        if os.name != "nt":
            self.mock(security, "DESKTOP", "BloodCode.exe")
            self.launcher.rename(self.package / security.DESKTOP)
            self.build.rename(self.build.with_name(security.DESKTOP))
            self.windows_runtime()
        self.assertEqual(self.evidence("desktop")[0]["status"], "PASSED")
        self.child.reset_mock()
        path = self.root / "scripts/components.json"
        inventory = json.loads(path.read_bytes())
        for name in ("Tcl", "Tk", "zlib"):
            changed = {**inventory, name: {**inventory[name], "sha256": "0" * 64}}
            path.write_bytes(security.encode(changed))
            self.assertEqual(self.evidence("desktop")[0]["status"], "FAILED")
            self.child.assert_not_called()
        path.write_bytes(security.encode(inventory))
        (self.package / "lib/tcl8.6/init.tcl").write_bytes(b"do-not-log")
        self.assertEqual(self.evidence("desktop")[0]["status"], "FAILED")
        self.child.assert_not_called()

    @unittest.skipUnless(os.name == "posix", "POSIX links")
    def test_reject_launcher_link_even_with_matching_bytes(self):
        self.launcher.unlink()
        self.launcher.symlink_to(self.build)
        self.assertEqual(self.evidence("desktop")[0]["status"], "FAILED")
        self.child.assert_not_called()

    @unittest.skipUnless(os.name == "posix", "POSIX links")
    def test_reject_symlink_destinations(self):
        destination = self.root / "outside"
        destination.mkdir()
        (self.root / "build/security").symlink_to(destination, target_is_directory=True)
        with self.assertRaises(ValueError):
            security.run("policy", self.root)
        self.assertEqual(list(destination.iterdir()), [])
