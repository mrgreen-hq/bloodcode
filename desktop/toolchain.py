"""Fetch the pinned toolchain outside the source tree, before compiling offline."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys

BASE = "https://github.com/anomalyco/blood/releases/download/v0.0.28/blood-0.0.28-"
LINUX = (BASE + "linux-x86_64.tar.gz", "6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b")
WINDOWS = (BASE + "windows-x86_64.zip", "096ab95093b94792736121437f43f5eed7a240d14030196c126db79dd1f6aa0b")
TK = ("https://www.python.org/ftp/python/3.13.7/amd64/tcltk.msi",
      "86f7c339a885a19306877281c058c8d49df713624b7ed686f66993e0d16ce5b1")


def verify(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as data:
        for block in iter(lambda: data.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError("Unexpected SHA-256 for " + path.name)


def fetch(folder, pin):
    url, digest = pin
    dest = folder / url.rsplit("/", 1)[1]
    subprocess.run(["curl", "--disable", "--proto", "=https", "--proto-redir", "=https",
                    "-fsSL", "--retry", "3", "-o", dest, url], check=True)
    verify(dest, digest)
    return dest


def prepare(output):
    if sys.platform not in ("linux", "win32"):
        raise ValueError("Use scripts/macos.sh on macOS")
    output = output.resolve()
    output.mkdir(parents=True)
    compiler = output / "compiler"
    compiler.mkdir()
    package = fetch(output, WINDOWS if os.name == "nt" else LINUX)
    subprocess.run(["tar", "-xf", package, "-C", compiler], check=True)
    if os.name == "nt":
        archive = fetch(output, TK)
        # Administrative extraction. Do not install Python or change the registry.
        subprocess.run(["msiexec.exe", "/a", archive, "/qn", "/norestart",
                        "TARGETDIR=" + str(output / "tk")], check=True)
        for dll in ("tcl86t.dll", "tk86t.dll", "zlib1.dll"):
            if not any(f.is_file() for f in (output / "tk").rglob(dll)):
                raise ValueError("Missing Tk runtime " + dll)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    prepare(parser.parse_args().output)
