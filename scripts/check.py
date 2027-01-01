"""Fast offline consistency checks for the repository and release inputs."""
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import plistlib
import re
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as xml

if __package__:
    from .release import PACKAGES, REPO
else:
    from release import PACKAGES, REPO

ROOT = Path(__file__).resolve().parents[1]


class Document(HTMLParser):
    """Collect the Markdown and HTML link forms used by the repository."""

    def __init__(self, text):
        super().__init__()
        self.links = []
        self.anchors = set()
        lines = []
        fence = None
        for line in text.splitlines():
            content = line.lstrip(" >\t")
            if fence:
                if fence.fullmatch(content.rstrip()):
                    fence = None
                continue
            opening = re.match(r"(`{3,}|~{3,})", content)
            if opening:
                marker = opening[1]
                fence = re.compile(marker + marker[0] + "*")
                continue
            lines.append(line)
        text = re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.S)
        for heading in re.findall(r"^ {0,3}#{1,6}[ \t]+(.+)$", text, re.M):
            label = re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", heading)
            label = unescape(re.sub(r"<[^>]+>", "", label)).strip().lower()
            base = re.sub(r"[^\w -]", "", label).replace(" ", "-")
            anchor = base
            i = 1
            while anchor in self.anchors:
                anchor = f"{base}-{i}"
                i += 1
            self.anchors.add(anchor)
        text = re.sub(r"(`+).*?\1", "", text)
        for quoted, plain in re.findall(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))", text):
            self.links.append(unescape(quoted or plain))
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id" or (tag == "a" and key == "name"):
                self.anchors.add(value)
            if key == "href" or key == "src":
                self.links.append(value or "")
            if key == "srcset" and value:
                self.links.extend(src.split()[0] for src in value.split(",") if src.strip())


def check_docs(root, version):
    root = root.resolve()
    files = [*root.glob("*.md"), *(root / "docs").rglob("*.md")]
    documents = {}
    for file in files:
        if not file.resolve().is_relative_to(root):
            raise ValueError(f"Outside documentation root: {file.relative_to(root)}")
        documents[file] = Document(file.read_text(encoding="utf-8"))
    if root / "README.md" not in documents:
        raise ValueError("Missing README.md")
    for file, doc in documents.items():
        for link in doc.links:
            if link.startswith(("https://", "mailto:")):
                continue
            url = urlsplit(link)
            path = unquote(url.path)
            target = (file.parent / path).resolve() if path else file
            anchor = unquote(url.fragment)
            missing_anchor = anchor and target in documents and anchor not in documents[target].anchors
            if (not link or url.scheme or url.netloc or not target.is_relative_to(root)
                    or not target.is_file() or missing_anchor):
                raise ValueError(f"Invalid link in {file.relative_to(root)}: {link}")
        if file in (root / "README.md", root / "docs/README.en.md"):
            check_downloads(file.relative_to(root), doc.links, version)


def check_downloads(readme, links, version):
    prefix = f"https://github.com/{REPO}/releases/download/v{version}/"
    expected = {prefix + f"BloodCode-{version}-{suffix}" for suffix in PACKAGES.values()}
    expected.add(prefix + "SHA256SUMS")
    downloads = {link for link in links if "/releases/download/" in link}
    if downloads != expected:
        diff = ", ".join(sorted(expected ^ downloads))
        raise ValueError(f"Check release links in {readme}: {diff}")


def check():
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
    check_docs(ROOT, version)
    for folder in ["scripts", "desktop"]:
        for path in (ROOT / folder).rglob("*.py"):
            compile(path.read_bytes(), str(path), "exec")
    print(f"BloodCode {version} metadata, links and scripts OK")


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        raise SystemExit("Python 3.9+ required")
    check()
