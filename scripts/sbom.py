"""Derive the bundled notices and CycloneDX 1.6 release assets from one inventory."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import uuid

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "scripts/components.json"
NOTICES = ROOT / "THIRD_PARTY_NOTICES.md"
PLATFORMS = {"linux": "Linux", "macos": "macOS", "windows": "Windows"}


def inventory(source=None):
    source = source or INVENTORY
    if source.is_symlink():
        raise ValueError("Expected a regular component inventory")
    items = json.loads(source.read_text(encoding="utf-8"))
    for item in items.values():
        version = item["version"]
        tag = "core-" + version.replace(".", "-") if item["repo"].startswith("tcltk/") else "v" + version
        item["purl"] = f'pkg:github/{item["repo"]}@{tag}'
        item["url"] = f'https://github.com/{item["repo"]}/blob/{tag}/{item["licenseFile"]}'
    return items


def notices(items):
    lines = [
        "# Componentes de terceros",
        "",
        "<!-- Generado desde scripts/components.json con python3 -B scripts/sbom.py --write-notices -->",
        "",
        "La [licencia de BloodCode](LICENSE) se aplica al trabajo propio. Cada dependencia conserva sus términos originales.",
        "",
        "| Componente | Versión | Licencia | Archivo por plataforma |",
        "| --- | --- | --- | --- |",
    ]
    for name, item in items.items():
        targets = ", ".join(f"{PLATFORMS[key]} (`{path}`)" for key, path in item["files"].items())
        lines.append(f'| [{name}]({item["url"]}) | {item["version"]} | {item["license"]} | {targets} |')
    lines.extend([
        "",
        "Cada paquete incluye los avisos de Blood (copyright 2026 Anomaly) en `licenses/blood/` "
        "con los archivos `LICENSE`, `THIRD-PARTY-NOTICES.md` y `UNICODE-LICENSE.txt`.",
        "",
        "Windows incluye las bibliotecas de scripts, los recursos de idioma y las DLL de `tcltk.msi` "
        "de la distribución oficial de Python para Windows. Linux usa Tcl/Tk 8.6 del sistema. "
        "Las herramientas opcionales y los servicios externos tienen sus propios términos.",
        "",
    ])
    for name, item in items.items():
        if "notice" in item:
            lines.extend([f'## {name} {item["version"]}', "", "```text", *item["notice"], "```", ""])
    return "\n".join(lines).encode("utf-8")


def check_notices(items):
    if NOTICES.is_symlink() or NOTICES.read_bytes() != notices(items):
        raise ValueError("Outdated THIRD_PARTY_NOTICES.md. Run python3 -B scripts/sbom.py --write-notices")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def document(path, version, platform, items):
    # Only read the archive as opaque bytes in the privileged promotion job.
    # DLL hashes come from the pinned MSI. Blood is part of the executable.
    root = {
        "type": "application", "name": "BloodCode", "version": version, "bom-ref": "BloodCode",
        "purl": f"pkg:github/mrgreen-hq/bloodcode@v{version}",
        "supplier": {"name": "MrGreen"},
        "licenses": [{"license": {"name": "BloodCode — Licencia de uso personal 1.0",
                                  "url": f"https://github.com/mrgreen-hq/bloodcode/blob/v{version}/LICENSE"}}],
        "hashes": [{"alg": "SHA-256", "content": sha256(path)}],
        "evidence": {"occurrences": [{"location": path.name}]},
    }
    selected = {name: item for name, item in items.items() if platform in item["files"]}
    dependencies = {name: [] for name in ["BloodCode", *selected]}
    components = []
    for name, item in selected.items():
        component = {
            "type": "library", "name": name, "version": item["version"], "bom-ref": name,
            "purl": item["purl"], "supplier": {"name": item["supplier"]},
            "licenses": [{"license": {"id": item["license"], "url": item["url"]}}],
            "evidence": {"occurrences": [{"location": item["files"][platform]}]},
        }
        if "sha256" in item:
            component["hashes"] = [{"alg": "SHA-256", "content": item["sha256"]}]
        components.append(component)
        for parent in item["requiredBy"]:
            dependencies[parent].append(name)
    return {
        "$schema": "https://cyclonedx.org/schema/bom-1.6.schema.json",
        "bomFormat": "CycloneDX", "specVersion": "1.6", "serialNumber": uuid.uuid4().urn, "version": 1,
        "metadata": {"timestamp": datetime.now(timezone.utc).isoformat(),
                     "authors": [{"name": "MrGreen"}], "component": root},
        "components": components,
        "dependencies": [{"ref": ref, "dependsOn": targets} for ref, targets in dependencies.items()],
    }


def generate(files, version):
    """Create one sibling SBOM per verified CI package in the same order."""
    items = inventory()
    check_notices(items)
    expected = {f"BloodCode-{version}-{suffix}": platform for platform, suffix in (
        ("linux", "linux-x64.tar.gz"), ("macos", "macos-arm64.zip"), ("windows", "windows-x64.zip"))}
    if (not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) or len(files) != len(expected)
            or {path.name for path in files} != expected.keys()
            or any(path.is_symlink() or not path.is_file() or not path.stat().st_size for path in files)):
        raise ValueError("Expected one tested package per platform")
    outputs = []
    for path in files:
        bom = document(path, version, expected[path.name], items)
        output = path.with_name(path.name + ".cdx.json")
        with output.open("xb") as stream:
            stream.write((json.dumps(bom, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        outputs.append(output)
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--write-notices", action="store_true", help="Regenerate THIRD_PARTY_NOTICES.md")
    if parser.parse_args().write_notices:
        if NOTICES.is_symlink():
            parser.error("Refusing to replace a link")
        NOTICES.write_bytes(notices(inventory()))
    else:
        check_notices(inventory())
