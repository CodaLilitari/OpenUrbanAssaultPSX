"""Links in the documents lead somewhere, and nothing of the game is in the repository."""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted([*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")])
GAME_FILES = re.compile(r"\.(bin|cue|iso|img|chd|ecm|7z|zip|exe|dat|bnk|str|psw|ldf|wav|mcd|ppm|gfx|raw|tab|psv|pv2|pw3)$|"
                        r"(^|/)(SCES_\d+|OVER[12]\.)|^build/", re.I)


def anchors(page: Path) -> set[str]:
    """What GitHub calls the headings of a page."""
    found = set()
    for heading in re.findall(r"^#+ +(.+)$", re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S), re.M):
        text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).replace("`", "").strip().lower()
        found.add(re.sub(r"[^\w\- ]", "", text).replace(" ", "-"))
    return found


class Repository(unittest.TestCase):
    def test_links(self):
        for page in PAGES:
            text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
            for link in re.findall(r"\]\(([^()\s]+(?:\([^()\s]*\))?)\)", text) + re.findall(r'src="([^"]+)"', text):
                if re.match(r"https?:", link):
                    continue
                with self.subTest(page.relative_to(ROOT).as_posix(), link=link):
                    path, _, anchor = link.partition("#")
                    target = (page.parent / path).resolve() if path else page
                    self.assertTrue(target.exists())
                    if anchor:
                        self.assertIn(anchor, anchors(target))

    def test_every_page_can_be_found_from_the_front_page(self):
        seen, work = set(), [ROOT / "README.md"]
        while work:
            page = work.pop()
            if page in seen or page.suffix != ".md":
                continue
            seen.add(page)
            work += [(page.parent / link).resolve() for link in re.findall(r"\]\(([^()\s#]+\.md)", page.read_text(encoding="utf-8"))
                     if "://" not in link]
        self.assertEqual({p.relative_to(ROOT).as_posix() for p in PAGES if p not in seen}, {"CLAUDE.md"})

    def test_no_game_files(self):
        done = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
        if done.returncode:
            self.skipTest("not a git checkout")
        files = [name for name in done.stdout.splitlines() if not name.startswith("psyq-recomp")]
        self.assertEqual([name for name in files if GAME_FILES.search(name)], [])
        self.assertEqual([name for name in files if (ROOT / name).stat().st_size > 1_000_000], [])


if __name__ == "__main__":
    unittest.main()
