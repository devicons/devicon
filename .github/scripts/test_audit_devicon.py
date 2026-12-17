"""Tests for audit_devicon.py using miniature fixture repositories."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from audit_devicon import audit  # noqa: E402

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"></svg>'


def make_repo(root: Path, icons, files):
    (root / "devicon.json").write_text(json.dumps(icons), encoding="utf-8")
    for rel in files:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(SVG, encoding="utf-8")


def icon(name, svg=("original",), font=("original",), altnames=(), aliases=()):
    return {
        "name": name,
        "altnames": list(altnames),
        "tags": ["test"],
        "versions": {"svg": list(svg), "font": list(font)},
        "color": "#123abc",
        "aliases": list(aliases),
    }


class TestAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_clean_repo_passes(self):
        make_repo(self.root, [icon("alpha")], ["icons/alpha/alpha-original.svg"])
        errors, _ = audit(self.root)
        self.assertEqual(errors, [])

    def test_unlisted_file_is_error(self):
        make_repo(self.root, [icon("alpha")],
                  ["icons/alpha/alpha-original.svg", "icons/alpha/alpha-plain.svg"])
        errors, _ = audit(self.root)
        self.assertTrue(any("not listed" in e for e in errors))

    def test_missing_file_is_error(self):
        make_repo(self.root, [icon("alpha", svg=("original", "plain"))],
                  ["icons/alpha/alpha-original.svg"])
        errors, _ = audit(self.root)
        self.assertTrue(any("missing" in e for e in errors))

    def test_duplicate_altname_is_error(self):
        make_repo(self.root,
                  [icon("alpha", altnames=["shared"]), icon("beta", altnames=["shared"])],
                  ["icons/alpha/alpha-original.svg", "icons/beta/beta-original.svg"])
        errors, _ = audit(self.root)
        self.assertTrue(any("shared" in e for e in errors))

    def test_unsorted_is_error(self):
        make_repo(self.root, [icon("beta"), icon("alpha")],
                  ["icons/alpha/alpha-original.svg", "icons/beta/beta-original.svg"])
        errors, _ = audit(self.root)
        self.assertTrue(any("not sorted" in e for e in errors))

    def test_orphan_dir_is_error(self):
        make_repo(self.root, [icon("alpha")],
                  ["icons/alpha/alpha-original.svg", "icons/ghost/ghost-original.svg"])
        errors, _ = audit(self.root)
        self.assertTrue(any("orphan" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
