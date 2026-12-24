"""The tables in data/, the code in src/ and the files they name must agree."""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import ua_disc  # noqa: E402


def table(name: str) -> list[dict]:
    with open(ROOT / "data" / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builds = {b["id"]: b for b in ua_disc.builds()}
        cls.symbols = {row["name"]: row for row in table("symbols.tsv")}
        cls.known = [column for column in next(iter(cls.symbols.values())) if column in cls.builds]

    def test_builds(self):
        self.assertEqual(len(self.builds), 13)
        self.assertEqual(len({b["boot"]["sha256"] for b in self.builds.values()}), 13)
        for name, build in self.builds.items():
            with self.subTest(name):
                self.assertRegex(name, r"^[a-z]{3}\d{2}a?$")
                self.assertRegex(build["date"], r"^199[89]-\d{2}-\d{2}$")
                text, data = int(build["overlay_text"], 16), int(build["overlay_data"], 16)
                end = int(build["boot"]["text"], 16) + build["boot"]["text_bytes"]
                self.assertGreaterEqual(text, end)                      # the overlays lie behind the boot program,
                self.assertGreaterEqual(data - text, build["overlays"]["over1"]["text"]["bytes"])    # code before data
                for overlay in build["overlays"].values():
                    for part in overlay.values():
                        self.assertRegex(part["sha256"], r"^[0-9a-f]{64}$")

    def test_discs(self):
        discs = table("discs.tsv")
        self.assertEqual(len(discs), 44)
        self.assertEqual({d["build"] for d in discs}, set(self.builds))
        first = {}
        for disc in discs:
            first.setdefault(disc["build"], disc["date"])
        self.assertEqual(first, {name: build["date"] for name, build in self.builds.items()})

    def test_symbols_are_addresses_of_their_builds(self):
        self.assertEqual(self.known, ["may07", "may14", "jun15"])
        for row in self.symbols.values():
            for name in self.known:
                if row[name]:
                    with self.subTest(row["name"], build=name):
                        self.assertRegex(row[name], r"^80[01][0-9a-f]{5}$")
                        build, address = self.builds[name], int(row[name], 16)
                        if row["size"] == "function":
                            over1 = build["overlays"]["over1"]["text"]["bytes"]
                            start = int(build["overlay_text"], 16)
                            boot = int(build["boot"]["text"], 16)
                            self.assertTrue(start <= address < start + over1 or boot <= address < boot + build["boot"]["text_bytes"])
                            self.assertEqual(address % 4, 0)

    def test_the_native_code_uses_the_same_addresses(self):
        source = (ROOT / "src" / "ua_game.c").read_text(encoding="utf-8")
        found = re.findall(r"defined\(UA_(\w+)\)\nstatic const layout L = \{([^}]*)\};", source)
        self.assertEqual([name.lower() for name, _ in found], self.known)
        for name, numbers in found:
            mode, flags, units, size, scores, end = (int(n.strip().rstrip("u"), 16) for n in numbers.split(","))
            wanted = {key: int(self.symbols[key][name.lower()], 16) for key in ("mode", "flags", "units", "scores", "match_end")}
            self.assertEqual({"mode": mode, "flags": flags, "units": units, "scores": scores, "match_end": end}, wanted, name)
            self.assertEqual(size, 0x280 if name == "JUN15" else 0x27C)

    def test_configs(self):
        source = (ROOT / "src" / "ua_game.c").read_text(encoding="utf-8")
        for path in (ROOT / "config").glob("*.json"):
            self.assertIn(path.stem, self.builds)
            config = json.loads(path.read_text(encoding="utf-8"))
            for hooks in config["overlay_hooks"].values():
                for address, native in hooks.items():
                    self.assertIn(f"void {native}(psx_cpu *c)", source)
                    self.assertEqual(int(address, 16), int(self.symbols["read_records"][path.stem], 16))

    def test_arenas(self):
        arenas = table("arenas.tsv")
        self.assertEqual([a["number"] for a in arenas], [str(n) for n in range(16)])
        self.assertEqual(len({a["name"] for a in arenas}), 16)
        self.assertEqual(len({a["pc_map"] for a in arenas}), 16)
        for arena in arenas:
            self.assertLessEqual(set(arena["opponents"].split(", ")), {"Mykonian", "Taerkasten", "Ghorkov"})
            self.assertIn(arena["area"], ("SMALL", "MEDIUM", "LARGE"))
            self.assertIn(arena["level"], ("EASY", "MEDIUM", "HARD"))

    def test_runs(self):
        runs = json.loads((ROOT / "data" / "runs.json").read_text(encoding="utf-8"))["runs"]
        self.assertEqual(len({run["name"] for run in runs}), len(runs))
        for run in runs:
            with self.subTest(run["name"]):
                self.assertIn(run["build"], self.builds)
                steps = [line.split() for line in (ROOT / run["input"]).read_text(encoding="utf-8").splitlines()
                         if line.strip() and not line.startswith("#")]
                # The frame, the buttons and, if it is not the usual time, for how many frames they are held.
                frames = [int(frame) for frame, _, *held in steps if all(int(n) > 0 for n in held)]
                self.assertEqual(len(frames), len(steps))
                self.assertEqual(frames, sorted(set(frames)))
                log = [line for line in (ROOT / run["log"]).read_text(encoding="utf-8").splitlines() if line[0].isdigit()]
                self.assertGreater(len(log), 10)
                self.assertLessEqual(int(log[-1].split()[0]), run["frames"])


if __name__ == "__main__":
    unittest.main()
