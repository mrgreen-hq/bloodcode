"""Exercise both archive formats offline, including on non-target hosts."""
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

if __package__:
    from . import package
else:
    import package


class PackageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="BloodCode packages ")
        self.addCleanup(temp.cleanup)
        root = self.root = Path(temp.name).resolve()
        self.out = root / "dist"
        self.compiler = root / "tools"
        self.msi = root / "extracted"
        self.install = self.msi / "Product Folder"
        project = patch.object(package, "ROOT", root)
        project.start()
        self.addCleanup(project.stop)
        self.shared = {}
        for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
            self.shared["licenses/" + name] = self.put(root / name)
        for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"):
            self.shared["licenses/blood/" + name] = self.put(self.compiler / name)
        for skill in ("triage", "timeline", "remediation"):
            path = f"cyber/skills/mrgreen-cyber-{skill}/SKILL.md"
            self.shared[path] = self.put(root / "desktop" / path)
        for path in ("desktop/cyber/skills/mrgreen-cyber-triage/private.txt", "tools/cache.bin",
                     "build/desktop/.env", "build/desktop/BloodCode.jar", "build/desktop/other.dll"):
            self.put(root / path)
        self.linux = self.put(root / "build/desktop/bloodcode")
        self.windows = {"BloodCode.exe": self.put(root / "build/desktop/BloodCode.exe")}
        for name in ("tk86t.dll", "tcl86t.dll", "zlib1.dll"):
            self.windows[name] = self.put(self.install / "DLLs" / name)
        for path in ("tcl8.6/init.tcl", "tk8.6/tk.tcl", "tk8.6/ttk/ttk.tcl", "tk8.6/license.terms",
                     "tcl8.6/encoding/cp1252.enc", "tcl8.6/tzdata/Etc/GMT+2", "tk8.6/msgs/es.msg",
                     "tcl8/8.5/msgcat-1.6.1.tm"):
            self.windows["lib/" + path] = self.put(self.install / "tcl" / path)
        for path in ("DLLs/_tkinter.pyd", "tcl/tk8.6/demos/button.tcl", "tcl/tcl8.6/.env",
                     "tcl/tcl8.6/injected.dll", "tcl/reg1.3/pkgIndex.tcl", "tcl/tk8.6/private/key.tcl",
                     "tcl/tcl8/8.5/tcltest-2.5.8.tm"):
            self.put(self.install / path)

    def put(self, file):
        file.parent.mkdir(parents=True, exist_ok=True)
        body = file.relative_to(self.root).as_posix().encode()
        file.write_bytes(body)
        return body

    def build(self, platform, version="0.7.0"):
        with patch.object(sys, "platform", platform):
            return package.package(version, self.out, self.compiler, self.msi if platform == "win32" else None)

    def test_linux_native_package(self):
        path = self.build("linux")
        self.assertEqual(path.name, "BloodCode-0.7.0-linux-x64.tar.gz")
        self.assertEqual(path.read_bytes(), self.build("linux").read_bytes())
        expected = {"BloodCode/" + key: body for key, body in self.shared.items()}
        expected["BloodCode/bloodcode"] = self.linux
        with tarfile.open(path, "r:gz") as archive:
            self.assertCountEqual(archive.getnames(), expected)
            for item in archive:
                self.assertTrue(item.isfile())
                self.assertEqual(item.mode, 0o755 if item.name == "BloodCode/bloodcode" else 0o644)
                self.assertEqual(item.mtime, 0)
                self.assertEqual(archive.extractfile(item).read(), expected[item.name])

    def test_windows_runtime_only(self):
        path = self.build("win32")
        self.assertEqual(path.name, "BloodCode-0.7.0-windows-x64.zip")
        self.assertEqual(path.read_bytes(), self.build("win32").read_bytes())
        expected = {"BloodCode/" + key: body for key, body in {**self.shared, **self.windows}.items()}
        with zipfile.ZipFile(path) as archive:
            self.assertCountEqual(archive.namelist(), expected)
            for name, body in expected.items():
                self.assertEqual(archive.read(name), body)

    def test_missing_or_ambiguous_runtime(self):
        with self.assertRaisesRegex(ValueError, "--tk-dir"):
            package.windows_runtime(None)
        for name in ("DLLs/zlib1.dll", "tcl/tcl8.6/init.tcl", "tcl/tk8.6/license.terms",
                     "tcl/tk8.6/ttk/ttk.tcl", "tcl/tcl8/8.5/msgcat-1.6.1.tm"):
            path = self.install / name
            path.unlink()
            with self.assertRaises(ValueError):
                self.build("win32")
            self.put(path)
        self.put(self.msi / "other/DLLs/tcl86t.dll")
        with self.assertRaises(ValueError):
            self.build("win32")
        self.assertFalse(self.out.exists())

    def test_reject_incomplete_distribution(self):
        with self.assertRaises(ValueError):
            self.build("linux", "../other")
        with self.assertRaises(ValueError):
            self.build("darwin")
        (self.compiler / "UNICODE-LICENSE.txt").write_bytes(b"")
        with self.assertRaises(ValueError):
            self.build("linux")
        self.assertFalse(self.out.exists())

    @unittest.skipIf(sys.platform == "win32", "Creating links may require elevation")
    def test_reject_linked_input_without_replacing_archive(self):
        path = self.build("linux")
        saved = path.read_bytes()
        exe = self.root / "build/desktop/bloodcode"
        exe.unlink()
        exe.symlink_to(self.compiler / "LICENSE")
        with self.assertRaises(ValueError):
            self.build("linux")
        self.assertEqual(path.read_bytes(), saved)


if __name__ == "__main__":
    unittest.main()
