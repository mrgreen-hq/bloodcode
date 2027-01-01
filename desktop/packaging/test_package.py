"""Offline checks for the release contract, using small synthetic runtimes."""

import hashlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import package


class PackageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="BloodCode test ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_corrupt_download_and_cache_are_rejected(self):
        cache = self.root / package.LINUX
        with patch.object(package, "urlopen", return_value=io.BytesIO(b"truncated")):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                package.fetch(self.root, package.LINUX)
        self.assertFalse(cache.exists())
        cache.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            package.fetch(self.root, package.LINUX)

    def test_runtime_paths(self):
        root = "jre-" + package.JAVA.split("+")[0] + "/"
        for invalid in ("other/bin/java", root + "../../escape", root + r"..\escape"):
            with self.assertRaises(ValueError):
                package.runtime_path(invalid)

    def test_portable_packages(self):
        build = self.root / "desktop"
        (build / "lib").mkdir(parents=True)
        (build / "licenses").mkdir()
        (build / "BloodCode.jar").write_bytes(b"application")
        (build / "lib/demo.jar").write_bytes(b"lib")
        (build / "licenses/LICENSE").write_bytes(b"app license")
        (build / ".env").write_bytes(b"private")
        root = "jre-" + package.JAVA.split("+")[0] + "/"
        with zipfile.ZipFile(self.root / package.WINDOWS, "w") as z:
            z.writestr(root + "bin/javaw.exe", b"javaw")
            z.writestr(root + "LICENSE", b"GPL")
        with tarfile.open(self.root / package.LINUX, "w:gz") as t:
            for name in ("bin/java", "lib/jspawnhelper", "LICENSE", "legal/java.base/LICENSE"):
                info = tarfile.TarInfo(root + name)
                info.mode = 0o755 if not name.endswith("LICENSE") else 0o644
                info.size = 3
                t.addfile(info, io.BytesIO(b"GPL"))
            link = tarfile.TarInfo(root + "legal/java.desktop/LICENSE")
            link.type = tarfile.SYMTYPE
            link.linkname = "../java.base/LICENSE"
            t.addfile(link)
        (self.root / package.SOURCE).write_bytes(b"source")
        exe = self.root / "BloodCode.exe"
        exe.write_bytes(b"GUI")
        checksums = {n: hashlib.sha256((self.root / n).read_bytes()).hexdigest()
                     for n in package.SHA256}
        output = self.root / "dist"
        with patch.object(package, "BUILD", self.root), \
                patch.object(package, "build_launcher", return_value=exe), \
                patch.dict(package.SHA256, checksums):
            package.package("1.0.0", output, self.root)

        self.assertEqual((output / package.SOURCE).read_bytes(), b"source")
        with zipfile.ZipFile(output / "BloodCode-1.0.0-windows-x64.zip") as z:
            self.check_contents(z.namelist(), z.read)
            self.assertEqual(z.read("BloodCode/BloodCode.exe"), b"GUI")
            self.assertEqual(z.read("BloodCode/runtime/bin/javaw.exe"), b"javaw")
        with tarfile.open(output / "BloodCode-1.0.0-linux-x64.tar.gz") as t:
            self.check_contents(t.getnames(), lambda name: t.extractfile(name).read())
            for path in ("bloodcode", "runtime/bin/java", "runtime/lib/jspawnhelper"):
                self.assertEqual(t.getmember("BloodCode/" + path).mode, 0o755)
            self.assertEqual(t.extractfile("BloodCode/runtime/legal/java.desktop/LICENSE").read(),
                             b"GPL")

    def check_contents(self, names, read):
        self.assertTrue(all(n == "BloodCode" or n.startswith("BloodCode/") for n in names))
        self.assertNotIn("BloodCode/.env", names)
        self.assertEqual(read("BloodCode/BloodCode.jar"), b"application")
        self.assertEqual(read("BloodCode/lib/demo.jar"), b"lib")
        for skill in ("triage", "timeline", "remediation"):
            guide = read("BloodCode/cyber/skills/mrgreen-cyber-" + skill + "/SKILL.md")
            self.assertIn(("bloodcode_" + skill).encode(), guide)
        self.assertEqual(read("BloodCode/licenses/LICENSE"), b"app license")
        self.assertEqual(read("BloodCode/runtime/LICENSE"), b"GPL")
        notice = read("BloodCode/licenses/Liberica.txt").decode()
        self.assertIn(package.BASE_URL + package.SOURCE, notice)
        self.assertIn(package.SHA256[package.SOURCE], notice)

    @unittest.skipIf(sys.platform == "win32", "POSIX launcher")
    def test_linux_launcher(self):
        java = self.root / "runtime/bin/java"
        java.parent.mkdir(parents=True)
        java.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\nexit 7\n', encoding="utf8")
        java.chmod(0o755)
        launcher = self.root / "bloodcode"
        shutil.copy(package.TOOLS / "bloodcode", launcher)
        link = self.root / "shortcut"
        link.symlink_to(launcher)
        args = ["--smoke-test", "a b", 'quoted "x"', "$HOME", "*.txt"]
        proc = subprocess.run([link, *args], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 7, proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), ["-jar", str(self.root.resolve() / "BloodCode.jar"),
                                                    *args])


if __name__ == "__main__":
    unittest.main()
