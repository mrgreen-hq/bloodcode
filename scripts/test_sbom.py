"""Offline checks for the notices, archive identities and per-platform SBOMs."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import agent_supply, release, sbom
else:
    import agent_supply
    import release
    import sbom


class SBOMTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.files = [self.root / f"BloodCode-1.2.3-{suffix}" for suffix in release.PACKAGES.values()]
        for path in self.files:
            path.write_bytes(path.name.encode("ascii"))

    def test_committed_notices_and_build_inputs(self):
        items = sbom.inventory()
        sbom.check_notices(items)
        self.assertEqual(agent_supply.BLOOD_RELEASE,
                         f'https://github.com/anomalyco/blood/releases/download/v{items["Blood"]["version"]}/')
        self.assertEqual({k: v["version"] for k, v in items.items() if "notice" in v},
                         {"Tcl": "8.6.15", "Tk": "8.6.15", "zlib": "1.3.1"})
        for name in ("Tcl", "Tk", "zlib"):
            self.assertIn("\n".join(items[name]["notice"]), sbom.NOTICES.read_text(encoding="utf-8"))

    def test_inventory_drift_blocks_generation(self):
        data = json.loads(sbom.INVENTORY.read_text(encoding="utf-8"))
        data["Tk"]["version"] = "0.1.0"
        fixture = self.root / "components.json"
        fixture.write_text(json.dumps(data), encoding="utf-8")
        with patch.object(sbom, "INVENTORY", fixture), self.assertRaisesRegex(ValueError, "Outdated"):
            sbom.generate(self.files, "1.2.3")
        self.assertCountEqual(self.root.iterdir(), [*self.files, fixture])

    def test_cyclonedx_by_package(self):
        files = list(reversed(self.files))
        outputs = sbom.generate(files, "1.2.3")
        self.assertEqual([p.name for p in outputs], [p.name + ".cdx.json" for p in files])
        serials = set()
        for package, output in zip(files, outputs):
            with self.subTest(package=package.name):
                data = json.loads(output.read_bytes())
                self.assertEqual((data["bomFormat"], data["specVersion"]), ("CycloneDX", "1.6"))
                serials.add(data["serialNumber"])
                metadata = data["metadata"]
                self.assertEqual(datetime.fromisoformat(metadata["timestamp"]).tzinfo, timezone.utc)
                self.assertTrue(metadata["authors"][0]["name"])
                app = metadata["component"]
                self.assertEqual(app["version"], "1.2.3")
                self.assertEqual(app["evidence"]["occurrences"], [{"location": package.name}])
                self.assertEqual(app["hashes"], [{"alg": "SHA-256",
                                                  "content": hashlib.sha256(package.read_bytes()).hexdigest()}])
                self.assertEqual(app["licenses"][0]["license"]["name"],
                                 (sbom.ROOT / "LICENSE").read_text(encoding="utf-8").splitlines()[0])
                graph = {"BloodCode": ["Blood"], "Blood": []}
                if package.name.endswith("-windows-x64.zip"):
                    graph["BloodCode"].extend(["Tcl", "Tk"])
                    graph.update({"Tcl": ["zlib"], "Tk": ["Tcl"], "zlib": []})
                self.assertEqual({d["ref"]: d["dependsOn"] for d in data["dependencies"]}, graph)
                self.assertCountEqual([c["bom-ref"] for c in [app, *data["components"]]], graph)
                for component in data["components"]:
                    self.assertTrue(component["supplier"]["name"])
                    self.assertTrue(component["purl"].startswith("pkg:github/"))
                    self.assertIn(component["licenses"][0]["license"]["id"], {"MIT", "TCL", "Zlib"})
                    location = component["evidence"]["occurrences"][0]["location"]
                    self.assertTrue(location.startswith(("BloodCode/", "BloodCode.app/")))
                    if component["name"] != "Blood":
                        self.assertTrue(location.endswith(".dll"))
                        self.assertRegex(component["hashes"][0]["content"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(serials), 3)

    def test_missing_extra_duplicate_or_wrong_version(self):
        self.assertRaises(ValueError, sbom.generate, self.files, "1.2.4")
        self.assertRaises(ValueError, sbom.generate, self.files[1:], "1.2.3")
        self.assertRaises(ValueError, sbom.generate, [*self.files, self.files[0]], "1.2.3")
        self.assertRaises(ValueError, sbom.generate, [self.files[0], *self.files[:2]], "1.2.3")
        self.files[-1].write_bytes(b"")
        self.assertRaises(ValueError, sbom.generate, self.files, "1.2.3")
        self.assertCountEqual(self.root.iterdir(), self.files)

    def test_refuses_overwrite(self):
        output = self.root / (self.files[0].name + ".cdx.json")
        output.write_bytes(b"fixture")
        self.assertRaises(FileExistsError, sbom.generate, self.files, "1.2.3")
        self.assertEqual(output.read_bytes(), b"fixture")
