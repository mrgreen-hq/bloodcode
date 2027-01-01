"""Offline checks against a miniature documentation tree."""
from pathlib import Path
import tempfile
import unittest

if __package__:
    from . import check
else:
    import check


DOWNLOAD = "https://github.com/mrgreen-hq/bloodcode/releases/download/v1.2.3/"
TABLE = f"""[Windows]({DOWNLOAD}BloodCode-1.2.3-windows-x64.zip)
[Linux]({DOWNLOAD}BloodCode-1.2.3-linux-x64.tar.gz)
[macOS]({DOWNLOAD}BloodCode-1.2.3-macos-arm64.zip)
<a href="{DOWNLOAD}SHA256SUMS">Checksums</a>
"""


class DocumentationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "project"
        docs = self.root / "docs"
        docs.mkdir(parents=True)
        (self.root / "README.md").write_text(TABLE, encoding="utf-8")
        (docs / "banner.svg").touch()
        self.guide = docs / "guide.md"

    def test_links_and_examples(self):
        self.guide.write_text("""## Revisión local
[Más](#revisi%C3%B3n-local)
## Revisión local
<a href="guide.md#revisión-local-1"><img src='banner.svg'></a>
<a name="demo"></a>
[Demo](#demo)
[Source](../README.md)
<source srcset="banner.svg 1x, banner.svg 2x">
`[Sample](missing.md)`
````html
<img src="unknown.png">
```
[Nested example](missing.md)
````
~~~markdown
[Example](#bad)
~~~
> ```html
> <a href="bad-link">Example</a>
> ```
""", encoding="utf-8")
        check.check_docs(self.root, "1.2.3")

    def test_missing_targets_and_outside_paths(self):
        (self.root.parent / "outside.md").touch()
        for text in ('<img src="missing.svg">', '<a href="missing.md">Read</a>',
                     "[Go](../README.md#absent)", "[Go](#absent)", "![Banner](missing.svg)",
                     "[Outside](../../outside.md)", "~~~\n## Absent\n~~~\n[Go](#absent)"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "Invalid link"):
                self.guide.write_text(text, encoding="utf-8")
                check.check_docs(self.root, "1.2.3")

    def test_stale_or_unofficial_release_links_in_either_language(self):
        for readme in ("README.md", "docs/README.en.md"):
            for before, after in (("v1.2.3", "v1.2.2"), ("arm64", "x64"),
                                  ("mrgreen-hq", "another-org"), ("SHA256SUMS", "SHA1SUMS")):
                with self.subTest(readme=readme, before=before), self.assertRaisesRegex(ValueError, "release links"):
                    (self.root / readme).write_text(TABLE.replace(before, after, 1), encoding="utf-8")
                    check.check_docs(self.root, "1.2.3")
            (self.root / readme).write_text(TABLE, encoding="utf-8")
        check.check_docs(self.root, "1.2.3")
