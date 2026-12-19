import sys
from pathlib import Path
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_assets import util  # noqa: E402


class FindObjectAddedInPrTests(unittest.TestCase):
    """Tests for util.find_object_added_in_pr."""

    def setUp(self):
        self.icons = [
            {"name": "cloudflare", "versions": {"svg": ["original"], "font": ["plain"]}},
            {"name": "react", "versions": {"svg": ["original"], "font": []}},
        ]

    def test_new_icon_title_returns_matching_icon(self):
        icon = util.find_object_added_in_pr(self.icons, "new icon: cloudflare (original, plain)")
        self.assertEqual(icon["name"], "cloudflare")

    def test_update_icon_title_case_insensitive(self):
        icon = util.find_object_added_in_pr(self.icons, "Update Icon: React (original)")
        self.assertEqual(icon["name"], "react")

    def test_invalid_pr_title_format_raises_descriptive_error(self):
        with self.assertRaises(Exception) as ctx:
            util.find_object_added_in_pr(self.icons, "Add cloudflare icon")
        self.assertIn("PR title does not match the expected format", str(ctx.exception))
        self.assertIn("Add cloudflare icon", str(ctx.exception))

    def test_unknown_icon_name_raises_descriptive_error(self):
        with self.assertRaises(Exception) as ctx:
            util.find_object_added_in_pr(self.icons, "new icon: unknownicon (original)")
        self.assertIn("Couldn't find an icon named 'unknownicon' in devicon.json", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
