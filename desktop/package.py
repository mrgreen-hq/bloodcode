#!/usr/bin/env python3
"""Build portable BloodCode archives and a matching source asset with Python 3.9+.

Run after compiling the application. Requires x86_64-w64-mingw32-gcc and
windres, or set ZIG to the Zig executable to use its Windows cross-compiler.
The cache is optional and every input from it is verified on every build.
"""

import argparse
import gzip
import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen
import zipfile

DESKTOP = Path(__file__).resolve().parent
BUILD = DESKTOP.parent / "build"
TOOLS = DESKTOP / "packaging"
ICON = DESKTOP / "resources" / "bloodcode.png"

# Keep all three artifacts on the same Liberica standard (non-JavaFX) release.
# Check new versions against https://api.bell-sw.com/v1/liberica/releases.
JAVA = "21.0.13.1+5"
BASE_URL = f"https://download.bell-sw.com/java/{JAVA}/"
WINDOWS = f"bellsoft-jre{JAVA}-windows-amd64.zip"
LINUX = f"bellsoft-jre{JAVA}-linux-amd64.tar.gz"
SOURCE = f"bellsoft-jdk{JAVA}-src.tar.gz"
SHA256 = {
    WINDOWS: "254c3c25cfa7320011a549ff2cdb5211c6a25b2499f6b9153d34c870a0ee4bd4",
    LINUX: "99d36865ef3d3ba73ce5a95cf59bef3f651e5fe29b5dffb3447a05d8426a13d8",
    SOURCE: "8c4d51dfd9e629330ff009f796f34a7e421d99af6d62e72817e316bc6cc0a687",
}
NOTICE = f"""BellSoft Liberica JRE {JAVA} (OpenJDK)
The runtime is distributed under the GNU General Public License, version 2,
with the Classpath exception where designated. See runtime/LICENSE and
runtime/legal/ for license terms, exceptions and third-party notices.

Matching source code is distributed alongside this release.
File: {SOURCE}
Upstream: {BASE_URL}{SOURCE}
SHA-256: {SHA256[SOURCE]}
"""


def verify(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for {path}")


def fetch(cache, name):
    target = cache / name
    if target.exists():
        verify(target, SHA256[name])
    else:
        print(f"Downloading {name}", flush=True)
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            partial = Path(tmp) / name
            with urlopen(BASE_URL + name, timeout=90) as src, partial.open("wb") as out:
                shutil.copyfileobj(src, out)
            verify(partial, SHA256[name])
            partial.replace(target)
    return target


def icon_resource(png):
    """Windows .res with one 256x256 PNG icon. No host resource compiler needed."""
    if png[:8] != b"\x89PNG\r\n\x1a\n" or png[16:24] != struct.pack(">II", 256, 256):
        raise ValueError("Expected a 256x256 PNG")

    def record(kind, number, body):
        # Win32 RESOURCEHEADER using integer type and resource identifiers.
        header = struct.pack("<IIHHHHIHHII", len(body), 32, 0xffff, kind,
                             0xffff, number, 0, 0x1030 if kind else 0, 0, 0, 0)
        return header + body + bytes(-len(body) % 4)

    # GRPICONDIR followed by one GRPICONDIRENTRY referring to RT_ICON #1.
    group = struct.pack("<HHHBBBBHHIH", 0, 1, 1, 0, 0, 0, 0, 1, 32, len(png), 1)
    return record(0, 0, b"") + record(3, 1, png) + record(14, 1, group)


def build_launcher(directory):
    exe = directory / "BloodCode.exe"
    resource = directory / "icon.res"
    resource.write_bytes(icon_resource(ICON.read_bytes()))
    zig = os.getenv("ZIG")
    if zig:
        compiler = [zig, "cc", "-target", "x86_64-windows-gnu", "-Wl,--subsystem,windows"]
    else:
        prefix = "x86_64-w64-mingw32-"
        obj = directory / "icon.o"
        subprocess.run([prefix + "windres", "-J", "res", "-O", "coff", resource, obj],
                       check=True)
        resource = obj
        compiler = [prefix + "gcc", "-mwindows", "-Wl,--no-insert-timestamp"]
    subprocess.run([*compiler, "-O2", "-Wall", "-Werror", "-s", "-municode",
                    TOOLS / "launcher.c", resource, "-o", exe], check=True)
    return exe


def stage(app, build):
    """Copy only runtime inputs. Never ship local configuration or the build cache."""
    app.mkdir()
    shutil.copyfile(ICON, app / ICON.name)
    shutil.copyfile(build / "BloodCode.jar", app / "BloodCode.jar")
    for skill in ("triage", "timeline", "remediation"):
        entry = Path("cyber/skills") / ("mrgreen-cyber-" + skill) / "SKILL.md"
        (app / entry).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DESKTOP / entry, app / entry)
    libs = sorted((build / "lib").glob("*.jar"))
    licenses = sorted(p for p in (build / "licenses").rglob("*") if p.is_file())
    if not libs or not licenses:
        raise ValueError("Missing desktop libraries or licenses")
    for source in libs + licenses:
        dest = app / source.relative_to(build)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    (app / "licenses" / "Liberica.txt").write_text(NOTICE, encoding="utf-8")


def runtime_path(name):
    root = "jre-" + JAVA.split("+")[0] + "/"
    if not name.startswith(root) or "\\" in name or ".." in name.split("/"):
        raise ValueError(f"Unexpected runtime path {name!r}")
    return "BloodCode/runtime/" + name[len(root):]


def windows_archive(target, app, runtime, exe):
    def add(name, data):
        info = zipfile.ZipInfo(name)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o100644 << 16
        with output.open(info, "w") as dest:
            shutil.copyfileobj(data, dest)

    with zipfile.ZipFile(target, "w") as output, zipfile.ZipFile(runtime) as src:
        for path in [exe, *sorted(app.rglob("*"))]:
            if path.is_file():
                with path.open("rb") as data:
                    add("BloodCode/BloodCode.exe" if path == exe else
                        path.relative_to(app.parent).as_posix(), data)
        for item in src.infolist():
            if not item.is_dir():
                with src.open(item) as data:
                    add(runtime_path(item.filename), data)


def linux_archive(target, app, runtime):
    def normalize(item):
        item.mtime = 0
        item.uid = item.gid = 0
        item.uname = item.gname = ""
        item.mode = 0o755 if item.mode & 0o111 else 0o644
        item.pax_headers = {}
        return item

    with target.open("wb") as raw, gzip.GzipFile("", "wb", 6, raw, mtime=0) as gz, \
            tarfile.open(fileobj=gz, mode="w|") as output, \
            tarfile.open(runtime, "r|gz") as src:
        output.add(app, arcname="BloodCode", filter=normalize)
        output.add(TOOLS / "bloodcode", arcname="BloodCode/bloodcode", filter=normalize)
        for item in src:
            if item.isdir():
                continue
            data = src.extractfile(item) if item.isfile() else None
            if data is None and not (item.issym() and
                                     item.linkname == "../java.base/" + Path(item.name).name):
                raise ValueError(f"Unexpected runtime link or device {item.name!r}")
            item.name = runtime_path(item.name)
            output.addfile(normalize(item), data)


def package(version, output, cache):
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?", version):
        raise ValueError(f"Invalid release version {version!r}")
    output.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp)
        app = work / "BloodCode"
        stage(app, BUILD / "desktop")
        launcher = build_launcher(work)
        windows = work / f"BloodCode-{version}-windows-x64.zip"
        linux = work / f"BloodCode-{version}-linux-x64.tar.gz"
        windows_archive(windows, app, fetch(cache, WINDOWS), launcher)
        linux_archive(linux, app, fetch(cache, LINUX))
        shutil.copyfile(fetch(cache, SOURCE), work / SOURCE)
        for asset in (windows, linux, work / SOURCE):
            print(asset.replace(output / asset.name))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output", type=Path, default=BUILD / "dist")
    args = parser.parse_args()
    package(args.version, args.output, Path(os.getenv("BLOODCODE_CACHE", BUILD / "jre")))
