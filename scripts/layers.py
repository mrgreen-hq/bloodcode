"""Check the explicit service boundaries in the shared Blood sources."""
import re

# Both builds use namespace bloodcode. There are no per-file imports to walk.
# Keep this in sync with SHARED in desktop/build.py (see test_layers.py).
SERVICES = {
    "agent_safety": set(),
    "cyber_tools": set(),
    "cyber_mcp": {"std.sys.Stdio"},
    "disk": {"std.sys.Fs"},
    "lex": set(),
    "mrgreen": set(),
    "transport": set(),
}

# Cover the literal and comment forms in these files. The compiler still
# checks calls and types. This check only inspects declarations.
NON_CODE = re.compile(r"""//[^\n]*|/\*.*?\*/|r#".*?"#|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""", re.S)


def check_services(name, text):
    code = NON_CODE.sub(" ", text)
    # Fixtures can supply a host or memory filesystem directly inside a test.
    code = re.sub(r"\btest\s*\{\s*provide\s*\{\s*std\.sys\.(?:Host|MemFs)\s*\}", " ", code)
    if re.search(r"\bextern\s+service\b|\bprovide\s*\{", code):
        raise ValueError(f"Unexpected service provider in src/{name}.blood")
    for clause in re.findall(r"\bneeds\s*\{([^}]*)\}", code):
        required = {item.strip() for item in clause.split(",") if item.strip()}
        if not required <= SERVICES[name]:
            raise ValueError(f"Unexpected service dependency in src/{name}.blood")


def check_layers(root):
    for name in SERVICES:
        check_services(name, (root / "src" / f"{name}.blood").read_text(encoding="utf-8"))
