"""Build the native application for the current host. No dependency resolver or JVM."""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

DESKTOP = Path(__file__).resolve().parent
ROOT = DESKTOP.parent
APP = ROOT / "build/desktop"
SHARED = ("agent_safety", "cyber_tools", "cyber_mcp", "disk", "lex", "mrgreen", "transport")
VIEWS = ("explorer", "editor", "agents", "cyber", "shell")


def stage(folder):
    src = DESKTOP / "native"
    for item in [*sorted(src.glob("*.blood")), src / "bridge.c"]:
        shutil.copyfile(item, folder / item.name)
    for name in SHARED:
        shutil.copyfile(ROOT / "src" / (name + ".blood"), folder / (name + ".blood"))
    fixture = Path("desktop/tests/agent-safety.tsv")
    (folder / fixture.parent).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / fixture, folder / fixture)
    icon = (DESKTOP / "resources/bloodcode.png").read_bytes()
    # Windows group icons accept PNG-compressed entries up to 256x256.
    width, height = struct.unpack_from(">II", icon, 16)
    if not 0 < width <= 256 or not 0 < height <= 256:
        raise ValueError("Invalid desktop icon dimensions")
    header = struct.pack("<HHHBBBBHHII", 0, 1, 1, width % 256, height % 256, 0, 0, 1, 32, len(icon), 22)
    (folder / "bloodcode.ico").write_bytes(header + icon)
    ui = b"\n".join((src / (name + ".tcl")).read_bytes() for name in VIEWS)
    lines = [",".join(map(str, ui[i:i+32])) for i in range(0, len(ui), 32)]
    (folder / "view.h").write_text("static const unsigned char bc_view[] = {\n" +
                                    ",\n".join(lines) + "\n};\n", encoding="ascii")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    blood = os.environ.get("BLOOD", "blood")
    os.environ.update(BLOOD_OFFLINE="1", BLOOD_CPU="generic")
    if not subprocess.check_output([blood, "version"], text=True).startswith("blood 0.0.28 "):
        sys.exit("Blood 0.0.28 required")
    with tempfile.TemporaryDirectory(prefix="bloodcode-") as temp:
        folder = Path(temp)
        stage(folder)

        def run(*params):
            subprocess.run(params, check=True, cwd=folder)

        run(blood, "check", "--all-errors")
        if args.check:
            return
        if args.test:
            run(blood, "lint")
            run(blood, "test", "--release", "--engine", "native", "--guard")
        APP.mkdir(parents=True, exist_ok=True)
        name = "BloodCode.exe" if os.name == "nt" else "bloodcode"
        run(blood, "build", "--release", "bloodcode.main", "-o", str(folder / name))
        shutil.copy2(folder / name, APP / name)



if __name__ == "__main__":
    main()
