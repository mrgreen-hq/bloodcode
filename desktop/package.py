"""Package the native editor for the build host, using only verified local inputs."""
import argparse
import gzip
from pathlib import Path
import re
import shutil
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BLOOD_NOTICES = ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt")
SKILLS = ("triage", "timeline", "remediation")
DLLS = ("tcl86t.dll", "tk86t.dll", "zlib1.dll")
TK_REQUIRED = ("tcl8.6/init.tcl", "tk8.6/tk.tcl", "tk8.6/ttk/ttk.tcl", "tk8.6/license.terms")
MSGCAT = "tcl8/8.5/msgcat-1.6.1.tm"


def checked(root, relative):
    path = root / relative
    if path.resolve() != path or not path.is_file() or not path.stat().st_size:
        raise ValueError(f"Missing, linked or empty package input: {relative}")
    return path


def runtime_file(relative):
    # Restrict resources in each 8.6 library in the verified Python MSI.
    # Exclude demos, development tools, Python, extra native code and local state.
    parts = relative.parts
    if any(p.startswith(".") or p.lower() == "demos" for p in parts):
        return False
    if len(parts) == 2:
        return relative.suffix == ".tcl" or relative.name in ("tclIndex", "license.terms")
    section = parts[1]
    if section == "tzdata":
        return all(re.fullmatch(r"[A-Za-z0-9_+-]+", item) for item in parts[2:])
    if len(parts) != 3:
        return False
    if section == "images":
        return relative.suffix in (".gif", ".eps") or relative.name == "README"
    extensions = {"encoding": ".enc", "msgs": ".msg", "http1.0": ".tcl", "opt0.4": ".tcl", "ttk": ".tcl"}
    return relative.suffix == extensions.get(section)


def windows_runtime(extracted):
    if extracted is None:
        raise ValueError("--tk-dir is required on Windows")
    base = extracted.resolve()
    # msiexec /a may insert a product directory under TARGETDIR.
    candidates = [p for p in base.rglob("tcl86t.dll") if p.parent.name.lower() == "dlls"]
    if len(candidates) != 1:
        raise ValueError("Expected one Tcl/Tk installation under --tk-dir")
    dll_dir = candidates[0].parent
    paths = {name: checked(base, (dll_dir / name).relative_to(base)) for name in DLLS}
    tcl = dll_dir.parent / "tcl"
    # Tcl stores the message catalog module for localized Tk dialogs outside tcl8.6.
    paths["lib/" + MSGCAT] = checked(base, (tcl / MSGCAT).relative_to(base))
    for library in ("tcl8.6", "tk8.6"):
        for file in (tcl / library).rglob("*"):
            relative = file.relative_to(tcl)
            if not file.is_dir() and runtime_file(relative):
                paths["lib/" + relative.as_posix()] = checked(base, file.relative_to(base))
    for item in TK_REQUIRED:
        if "lib/" + item not in paths:
            raise ValueError(f"Incomplete Tcl/Tk library: {item}")
    return paths


def package_files(platform, compiler, tk_dir):
    files = {}
    if platform == "win32":
        exe = "BloodCode.exe"
        files.update(windows_runtime(tk_dir))
    elif platform == "linux":
        exe = "bloodcode"
    else:
        raise ValueError("Run the desktop packager on Linux or Windows")
    files[exe] = checked(ROOT, "build/desktop/" + exe)
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        files["licenses/" + name] = checked(ROOT, name)
    for name in BLOOD_NOTICES:
        files["licenses/blood/" + name] = checked(compiler.resolve(), name)
    for skill in SKILLS:
        entry = "cyber/skills/mrgreen-cyber-" + skill + "/SKILL.md"
        files[entry] = checked(ROOT, "desktop/" + entry)
    return files


def linux_archive(destination, files):
    # Avoid recording local ownership, absolute paths or build times.
    with destination.open("wb") as raw, gzip.GzipFile("", "wb", 6, raw, mtime=0) as compressed, \
            tarfile.open(fileobj=compressed, mode="w|") as archive:
        for name, path in sorted(files.items()):
            info = tarfile.TarInfo("BloodCode/" + name)
            info.size = path.stat().st_size
            info.mode = 0o755 if name == "bloodcode" else 0o644
            with path.open("rb") as source:
                archive.addfile(info, source)


def windows_archive(destination, files):
    with zipfile.ZipFile(destination, mode="w") as archive:
        for name, path in sorted(files.items()):
            info = zipfile.ZipInfo("BloodCode/" + name)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            with path.open("rb") as source, archive.open(info, "w") as target:
                shutil.copyfileobj(source, target)


def package(version, output, compiler_dir, tk_dir=None):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Expected a numeric release version")
    files = package_files(sys.platform, compiler_dir, tk_dir)
    suffix = "windows-x64.zip" if sys.platform == "win32" else "linux-x64.tar.gz"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        archive = Path(tmp) / f"BloodCode-{version}-{suffix}"
        if sys.platform == "win32":
            windows_archive(archive, files)
        else:
            linux_archive(archive, files)
        return archive.replace(output / archive.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "build/dist")
    parser.add_argument("--compiler-dir", type=Path, required=True, help="Root of the verified Blood distribution")
    parser.add_argument("--tk-dir", type=Path, help="Windows only. Fresh extraction of the verified tcltk.msi")
    args = parser.parse_args()
    print(package(args.version, args.output, args.compiler_dir, args.tk_dir))
