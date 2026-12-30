"""Keep each copy button and its phone-friendly text file in sync."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "factory"))
from gate import local_links

REPO = "MichaelDePappa/factory-template"
NAMES = ("factory", "factoryaudit", "factoryreview", "factoryrelease", "factoryupdate")


class PublicShortcuts(unittest.TestCase):
    def test_prompt_links_and_copy_text(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        path = ROOT / "docs/shortcuts.md"
        guide = path.read_text(encoding="utf-8")
        local_links(ROOT, path, guide)
        local_links(ROOT, ROOT / "README.md", readme)
        self.assertEqual(guide.count("```text\n"), len(NAMES))
        for name in NAMES:
            with self.subTest(shortcut=name):
                link = re.search(r"\[`;" + name + r"`\]\(docs/shortcuts.md#([a-z-]+)\)", readme)
                self.assertIsNotNone(link)
                anchor = link[1]
                self.assertIn(f"](#{anchor})", guide)
                heading = next(h for h in guide.split("\n## ")[1:]
                               if h.splitlines()[0].lower().replace(" ", "-") == anchor)
                self.assertIn(f"`;{name}`", heading)
                target = f"docs/prompts/{name}.txt"
                self.assertIn(f"(https://raw.githubusercontent.com/{REPO}/main/{target})", heading)
                blocks = re.findall(r"^```text\n(.+?)\n```$", heading, re.M | re.S)
                self.assertEqual(len(blocks), 1)
                self.assertIn(f"https://github.com/{REPO}.git", blocks[0])
                plain = (ROOT / target).read_text(encoding="utf-8")
                self.assertEqual(plain, " ".join(blocks[0].split()) + "\n")
