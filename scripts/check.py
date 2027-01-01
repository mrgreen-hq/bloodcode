"""Fast offline consistency checks for the repository and release inputs."""
from pathlib import Path
import plistlib
import re
import sys
import xml.etree.ElementTree as xml

ROOT = Path(__file__).resolve().parents[1]


def check():
    version = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Expected a numeric release version")
    info = plistlib.loads((ROOT / "resources/Info.plist").read_bytes())
    if info["CFBundleShortVersionString"] != version or (
            f"BloodCode  {version}" not in (ROOT / "src/actions.blood").read_text()):
        raise ValueError("Inconsistent macOS version")
    if not (ROOT / "docs/releases" / (version + ".md")).is_file():
        raise ValueError("Missing release notes")
    for svg in (ROOT / "docs/assets").glob("*.svg"):
        xml.parse(svg)
    for file in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]:
        for link in re.findall(r"\]\(([^\s)]+)\)", file.read_text(encoding="utf-8")):
            if link.startswith(("https://", "mailto:", "#")):
                continue
            target = (file.parent / link.split("#")[0]).resolve()
            if not target.is_relative_to(ROOT) or not target.is_file():
                raise ValueError(f"Invalid link in {file.name}: {link}")
    for folder in ["scripts", "desktop"]:
        for path in (ROOT / folder).rglob("*.py"):
            compile(path.read_bytes(), str(path), "exec")
    print(f"BloodCode {version} metadata, links and scripts OK")


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        raise SystemExit("Python 3.9+ required")
    check()
