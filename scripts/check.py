"""Fast offline consistency checks for the repository and release inputs."""
from pathlib import Path
import plistlib
import re
import sys
import xml.etree.ElementTree as xml

ROOT = Path(__file__).resolve().parents[1]


def check():
    if __package__:
        from .layers import check_layers
    else:
        from layers import check_layers

    check_layers(ROOT)
    version = (ROOT / "VERSION").read_text(encoding="ascii").strip()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Expected a numeric release version")
    info = plistlib.loads((ROOT / "resources/Info.plist").read_bytes())
    if info["CFBundleShortVersionString"] != version or (
            f"BloodCode  {version}" not in (ROOT / "src/actions.blood").read_text(encoding="utf-8")):
        raise ValueError("Inconsistent macOS version")
    native = ROOT / "desktop/native"
    main = (native / "main.blood").read_text(encoding="utf-8")
    package = (native / "package.blood").read_text(encoding="utf-8")
    if (re.findall(r'^\s*const\s+APP_VERSION\s*:\s*str\s*=\s*"([^"]+)"', main, re.M) != [version]
            or re.findall(r'^\s*version\s*:\s*"([^"]+)"', package, re.M) != [version]):
        raise ValueError("Inconsistent desktop version")
    if not (ROOT / "docs/releases" / (version + ".md")).is_file():
        raise ValueError("Missing release notes")
    if f'\\"version\\":\\"{version}\\"' not in (ROOT / "src/cyber_mcp.blood").read_text(encoding="utf-8"):
        raise ValueError("Inconsistent MCP version")
    for skill in ("triage", "timeline", "remediation"):
        name = "mrgreen-cyber-" + skill
        entry = ROOT / "desktop/cyber/skills" / name / "SKILL.md"
        guide = entry.read_text(encoding="utf-8")
        if (entry.resolve() != entry or not guide.startswith(f"---\nname: {name}\ndescription: ")
                or "bloodcode_alert_summary" not in guide or "bloodcode_" + skill not in guide):
            raise ValueError("Invalid Cyber skill " + name)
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
