"""Regression checks for the service declarations of the common core."""
import ast
from pathlib import Path
import unittest

if __package__:
    from . import agent_supply, layers
else:
    import agent_supply
    import layers


class LayerTest(unittest.TestCase):
    def test_all_shared_sources(self):
        root = Path(__file__).resolve().parents[1]
        build = ast.parse((root / "desktop/build.py").read_text(encoding="utf-8"))
        agent_supply.literal(build, "SHARED", tuple(layers.SERVICES))
        layers.check_layers(root)

    def test_allowed_services_and_fixtures(self):
        layers.check_services("disk", "fn read() needs { std.sys.Fs } {}")
        layers.check_services("cyber_mcp", "fn run() needs {std.sys.Stdio} {}")
        layers.check_services("lex", '''
            // needs { Mac }
            fn token() -> str { "needs { Tk }" }
            test "example" { provide { std.sys.MemFs } {} }
        ''')

    def test_unexpected_ui_process_network_or_file_access(self):
        for name, source in [
            ("lex", "fn paint() needs { Mac } {}"),
            ("disk", "fn show() needs {\n std.sys.Fs, Tk\n} {}"),
            ("transport", "fn send() needs {std.sys.Process} {}"),
            ("mrgreen", "fn send() needs /* extra */ {Network} {}"),
            ("cyber_mcp", "fn run() needs {std.sys.Stdio, std.sys.Fs} {}"),
            ("cyber_tools", "extern service Adapter {}"),
            ("agent_safety", 'test "ok" {} \n fn read() { provide {std.sys.Host} {} }'),
        ]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                layers.check_services(name, source)
