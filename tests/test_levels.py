"""The level reader on a level and a PC level file made up here."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import ua_levels  # noqa: E402

WIDTH, HEIGHT = 4, 3
TYPES = bytes(range(12))
OWNERS = bytes([1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 6, 6])
BUILDINGS = bytes([0, 9] + [0] * 10)


def words(*numbers: int) -> bytes:
    return struct.pack(f"<{len(numbers)}i", *numbers)


def made_up_level() -> bytes:
    records = [
        bytes([1, 1, 56]) + words(1800, -300, -600, 400000, 100000, 90) + bytes([0, 0xFF]),
        bytes([1, 6, 57]) + words(3000, -300, -3000, 800000, 100000, 0) + bytes([0, 0]) + words(*range(16)),
        bytes([2, 2, 1, 5, 6, 7, 0xFF, 0, 2, 0, 0, 3, 2]),                  # a beam gate with two key sectors
        bytes([3, 6, 20, 4]) + words(3000, -1800) + bytes([1, 0]),
        bytes([4, 1, 1, 35, 36, 37, 1]) + words(600000) + bytes([0xFF]),     # a bomb without key sectors
        bytes([5, 20, 0, 0, 2, 9]) + bytes([3]) + words(5000) + bytes([0xFF]),
        bytes([6, 12, 1]) + words(-3) + bytes([0xFF]),
        bytes([7, 1, 2, 20, 21, 1, 9]),
        bytes([8, 3, 2, 50, 0, 1, 4, 31, 69, 8, 0, 0, 0, 0]),                # an upgrade for four factions
        bytes([8, 0, 1, 51, 0, 0, 0, 1, 1]) + bytes([20, 1, 0, 3]) + words(700) + bytes([0xFF, 1, 12, 5]) + words(11) + bytes([0xFF]),
        bytes([0xFF]),                                                       # no record: skipped
        bytes([7, 6, 0, 0]),
    ]
    head = bytes([3, 2]) + bytes(8) + bytes([WIDTH, HEIGHT])
    return head + TYPES + OWNERS + bytes(12) + BUILDINGS + b"".join(records)


def rows(numbers: bytes) -> str:
    return "\r\n".join("        " + " ".join(f"{n:02x}" for n in numbers[i:i + WIDTH]) for i in range(0, len(numbers), WIDTH))


def pc_file(owners: bytes) -> str:
    maps = {"typ_map": TYPES, "own_map": owners, "hgt_map": bytes(12), "blg_map": BUILDINGS}
    return ("begin_level\r\n    set = 3\r\n    title_default = MADE UP ; a comment\r\nend\r\n"
            "begin_robo\r\n    owner = 1\r\n    vehicle = 56\r\n    pos_x = 1800.5\r\n    pos_y = -300\r\n    pos_z = -600\r\nend\r\n"
            "begin_robo\r\n    owner = 6\r\n    vehicle = 57\r\n    pos_x = 3000\r\n    pos_z = -3000.0\r\nend\r\n"
            "begin_maps\r\n" + "".join(f"    {name} =\r\n    {WIDTH} {HEIGHT}\r\n{rows(numbers)}\r\n" for name, numbers in maps.items()) + "end\r\n")


class Levels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.level = ua_levels.Level(made_up_level())

    def of(self, kind: str) -> list[dict]:
        return [found for name, found in self.level.records if name == kind]

    def test_maps(self):
        level = self.level
        self.assertEqual((level.set, level.sky, level.width, level.height), (3, 2, WIDTH, HEIGHT))
        self.assertEqual((level.types, level.owners, level.buildings), (TYPES, OWNERS, BUILDINGS))

    def test_every_record_is_read_to_its_end(self):
        self.assertEqual([name for name, _ in self.level.records], [
            "Host Station", "Host Station", "beam gate", "squad", "Stoudson Bomb", "vehicle change", "weapon change",
            "enabled", "tech upgrade", "tech upgrade", "enabled"])

    def test_host_stations(self):
        player, enemy = self.level.hosts()
        self.assertEqual((player["owner"], player["vehicle"], ua_levels.sector(player), player["ai"]), (1, 56, (1, 0), {}))
        self.assertEqual((enemy["owner"], enemy["energy"], ua_levels.sector(enemy)), (6, 800000, (2, 2)))
        self.assertEqual((enemy["ai"]["con"], enemy["ai"]["cpl"]), ((0, 1), (14, 15)))

    def test_other_records(self):
        self.assertEqual(self.of("beam gate")[0]["key sectors"], [(0, 0), (3, 2)])
        self.assertEqual(self.of("beam gate")[0]["levels"], [7])
        self.assertEqual(self.of("Stoudson Bomb")[0]["countdown ms"], 600000)
        self.assertEqual(self.of("Stoudson Bomb")[0]["key sectors"], [])
        self.assertEqual(self.of("vehicle change")[0], {"vehicle": 20, "values": {2: 9, 3: 5000}})
        self.assertEqual(self.of("weapon change")[0], {"weapon": 12, "values": {1: -3}})
        self.assertEqual(self.of("enabled")[0], {"owner": 1, "vehicles": [20, 21], "buildings": [9]})
        self.assertEqual(self.of("tech upgrade")[0]["vehicles"], [4, 31, 69, 8])
        self.assertEqual(self.of("tech upgrade")[1]["vehicle"]["values"], {3: 700})
        self.assertEqual(self.of("tech upgrade")[1]["weapons"], [{"weapon": 12, "values": {5: 11}}])

    def test_comparison_with_a_pc_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "l0101.ldf"
            path.write_bytes(pc_file(OWNERS).encode("latin-1"))
            found = ua_levels.pc_level(path)
            self.assertEqual((found["title"], found["size"]), ("MADE UP", (WIDTH, HEIGHT)))
            self.assertEqual((found["typ_map"], found["own_map"], found["blg_map"]), (TYPES, OWNERS, BUILDINGS))
            self.assertEqual(found["hosts"], [(1, 1, 0), (6, 2, 2)])
            self.assertEqual(sorted((h["owner"], *ua_levels.sector(h)) for h in self.level.hosts()), sorted(found["hosts"]))
        self.assertEqual(ua_levels.same(b"\1\2\3\4", b"\1\2\3\5"), 0.75)

    def test_levels_are_found_wherever_they_start(self):
        files = [{"file": "small.ldf", "size": (2, 2), "typ_map": b"\1\2\3\4"},
                 {"file": "l0101.ldf", "size": (WIDTH, HEIGHT), "typ_map": TYPES, "own_map": OWNERS, "hgt_map": bytes(12), "blg_map": BUILDINGS},
                 {"file": "l0202.ldf", "size": (WIDTH, HEIGHT), "typ_map": TYPES[::-1], "own_map": OWNERS, "hgt_map": bytes(12), "blg_map": BUILDINGS}]
        level = made_up_level()
        changed = bytearray(level)
        changed[12 + WIDTH * HEIGHT] ^= 1                       # another owner for the first sector
        data = level.ljust(0x800, b"\0") + b"\3" * 0x800 + bytes(changed)
        self.assertEqual([(start, f["file"], differs) for start, f, differs in ua_levels.find_levels(data, files)],
                         [(0, "l0101.ldf", []), (2, "l0101.ldf", ["owners"])])


if __name__ == "__main__":
    unittest.main()
