#!/usr/bin/env python3
"""Read the levels of a prototype disc, and compare them with the PC game's.

    python -B tools/ua_levels.py arenas disc.cue
    python -B tools/ua_levels.py records disc.cue 4
    python -B tools/ua_levels.py compare disc.cue "C:/Games/Urban Assault/LEVELS"

`arenas` lists the sixteen arenas with their size and Host Stations, and `records` everything that stands
in one of them. Both need a build whose arena table is known (data/symbols.tsv): 14 May or 15 June 1999.
`compare` works with every build. It looks for each level of the PC game on the disc and says whether its
terrain, owners, heights and buildings are the same. The format is described in docs/formats.md.
"""
from __future__ import annotations

import argparse
import csv
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ua_disc  # noqa: E402

OWNERS = {0: "nobody", 1: "Resistance", 2: "Sulgogar", 3: "Mykonian", 4: "Taerkasten", 5: "Black Sect", 6: "Ghorkov", 7: "training"}
UNIT = 1200             # a sector's side in the file's coordinates; z counts downwards from 0
AI = ("con", "def", "rec", "rob", "pow", "rad", "saf", "cpl")     # the PC file's names: a budget and a delay each


class Reader:
    def __init__(self, data: bytes, at: int = 0):
        self.data, self.at = data, at

    def byte(self) -> int:
        self.at += 1
        return self.data[self.at - 1]

    def word(self) -> int:
        self.at += 4
        return struct.unpack_from("<i", self.data, self.at - 4)[0]

    def bytes(self, count: int) -> list[int]:
        return [self.byte() for _ in range(count)]

    def list(self, width: int) -> list[tuple[int, ...]]:
        """A count and that many entries; ff for none."""
        count = self.byte()
        return [] if count == 0xFF else [tuple(self.bytes(width)) for _ in range(count)]

    def until_ff(self, words: set[int]) -> dict[int, int]:
        """Pairs of a tag and its value, up to ff. The tags in `words` have four bytes, the others one."""
        found = {}
        while self.at < len(self.data) and self.data[self.at] != 0xFF:
            tag = self.byte()
            found[tag] = self.word() if tag in words else self.byte()
        self.at += 1
        return found


def host_station(r: Reader) -> dict:
    owner, vehicle = r.bytes(2)
    x, y, z, energy, reload_, angle = (r.word() for _ in range(6))
    r.byte()
    ai = r.byte()
    settings = [r.word() for _ in range(16)] if ai != 0xFF else []
    return {"owner": owner, "vehicle": vehicle, "x": x, "y": y, "z": z, "energy": energy, "reload": reload_, "angle": angle,
            "ai": dict(zip(AI, zip(settings[::2], settings[1::2])))}


def beam_gate(r: Reader) -> dict:
    x, y, closed, opened, first, second, _ = r.bytes(7)
    return {"sector": (x, y), "closed": closed, "open": opened, "levels": [n for n in (first, second) if n not in (0, 0xFF)],
            "key sectors": r.list(2)}


def squad(r: Reader) -> dict:
    owner, vehicle, number = r.bytes(3)
    found = {"owner": owner, "vehicle": vehicle, "number": number, "x": r.word(), "z": r.word()}
    r.bytes(2)
    return found


def stoudson_bomb(r: Reader) -> dict:
    x, y, idle, active, trigger, kind = r.bytes(6)
    return {"sector": (x, y), "idle": idle, "active": active, "trigger": trigger, "type": kind, "countdown ms": r.word(),
            "key sectors": r.list(2)}


def vehicle_change(r: Reader) -> dict:
    vehicle, _, _ = r.bytes(3)
    return {"vehicle": vehicle, "values": r.until_ff({3, 14})}


def weapon_change(r: Reader) -> dict:
    return {"weapon": r.byte(), "values": r.until_ff({1, 2, 3, 4, 5})}


def enabled(r: Reader) -> dict:
    return {"owner": r.byte(), "vehicles": [n for n, in r.list(1)], "buildings": [n for n, in r.list(1)]}


def tech_upgrade(r: Reader) -> dict:
    x, y, building, _, network = r.bytes(5)
    found = {"sector": (x, y), "building": building}
    if network:
        return found | {"vehicles": r.bytes(4), "buildings": r.bytes(4)}
    _, found["type"], change = r.bytes(3)
    if change:
        found["vehicle"] = vehicle_change(r)
    found["weapons"] = [weapon_change(r) for _ in range(r.byte())]
    return found


RECORDS = {1: ("Host Station", host_station), 2: ("beam gate", beam_gate), 3: ("squad", squad),
           4: ("Stoudson Bomb", stoudson_bomb), 5: ("vehicle change", vehicle_change), 6: ("weapon change", weapon_change),
           7: ("enabled", enabled), 8: ("tech upgrade", tech_upgrade)}


class Level:
    """One level of LDF.BIN: four maps with a byte for each sector, then the records."""

    def __init__(self, data: bytes):
        self.set, self.sky, self.width, self.height = data[0], data[1], data[10], data[11]
        sectors = self.width * self.height
        self.types, self.owners, self.heights, self.buildings = (data[12 + i * sectors:12 + (i + 1) * sectors] for i in range(4))
        self.records = []
        r = Reader(data, 12 + 4 * sectors)
        while r.at < len(data):
            tag = r.byte()
            if tag in RECORDS:                                  # the game skips every other byte, and so does this
                name, read = RECORDS[tag]
                self.records.append((name, read(r)))

    def hosts(self) -> list[dict]:
        return [found for name, found in self.records if name == "Host Station"]


def sector(record: dict) -> tuple[int, int]:
    return record["x"] // UNIT, -record["z"] // UNIT


def arena_names() -> list[str]:
    with open(ua_disc.ROOT / "data" / "arenas.tsv", encoding="utf-8", newline="") as handle:
        return [row["name"] for row in csv.DictReader(handle, delimiter="\t")]


def arena_table(build: dict | None) -> str:
    """Where a build keeps the places of its arenas; empty if that is not known."""
    with open(ua_disc.ROOT / "data" / "symbols.tsv", encoding="utf-8", newline="") as handle:
        row = next(row for row in csv.DictReader(handle, delimiter="\t") if row["name"] == "arena_table")
    return row.get(build["id"]) or "" if build else ""


def known(path: str) -> bool:
    with ua_disc.open_disc(path) as disc:
        return bool(arena_table(ua_disc.identify(disc)[0]))


def arenas(path: str) -> list[Level]:
    with ua_disc.open_disc(path) as disc:
        build, name, _ = ua_disc.identify(disc)
        table = arena_table(build)
        if not table:
            raise SystemExit(f"{path}: {name} is not a build whose arena table is known")
        overlay = ua_disc.read(disc, build["overlays"]["over1"]["data"]["name"])
        levels = ua_disc.read(disc, "/LDF/LDF.BIN")
    start = int(table, 16) - int(build["overlay_data"], 16)
    places = [struct.unpack_from("<2I", overlay, start + 8 * n) for n in range(16)]
    return [Level(levels[at * 0x800:at * 0x800 + size]) for at, size in places]


def pc_level(path: Path) -> dict:
    """What the comparison needs of a PC level file, which is text."""
    text = path.read_text(encoding="latin-1")
    found = {"file": path.name, "title": "", "hosts": []}
    title = re.search(r"title_default\s*=\s*([^;\r\n]+)", text)
    if title:
        found["title"] = title[1].replace("_", " ").strip()
    for name in ("typ_map", "own_map", "hgt_map", "blg_map"):
        numbers = re.search(name + r"\s*=\s*(\d+)\s+(\d+)\s+((?:[0-9a-fA-F]{1,2}\s+)+)", text)
        if numbers:
            found["size"] = int(numbers[1]), int(numbers[2])
            found[name] = bytes(int(n, 16) for n in numbers[3].split())[:int(numbers[1]) * int(numbers[2])]
    for block in re.findall(r"begin_robo(.*?)^\s*end\b", text, re.S | re.M):
        value = {key: float(number) for key, number in re.findall(r"(owner|vehicle|pos_x|pos_z)\s*=\s*(-?[\d.]+)", block)}
        if "owner" in value:
            found["hosts"].append((int(value["owner"]), int(value.get("pos_x", 0) // UNIT), int(-value.get("pos_z", 0) // UNIT)))
    return found


def same(one: bytes, other: bytes) -> float:
    return sum(a == b for a, b in zip(one, other)) / max(len(one), len(other), 1)


MAPS = {"typ_map": "terrain", "own_map": "owners", "hgt_map": "heights", "blg_map": "buildings"}


def find_levels(data: bytes, files: list[dict]) -> list[tuple[int, dict, list[str]]]:
    """Where in LDF.BIN levels of the PC game are: the CD sector, the PC file, and which maps are not the same
    everywhere. A level can start at any sector, and what starts there says how large its maps are."""
    found = []
    for start in range(0, len(data), 0x800):
        head = data[start:start + 12]
        if len(head) < 12 or not 1 <= head[0] <= 6 or not head[10] or not head[11]:
            continue
        size, sectors = (head[10], head[11]), head[10] * head[11]
        maps = dict(zip(MAPS, (data[start + 12 + i * sectors:start + 12 + (i + 1) * sectors] for i in range(4))))
        rows = [(same(f["typ_map"], maps["typ_map"]), n) for n, f in enumerate(files) if f.get("size") == size and "typ_map" in f]
        best, n = max(rows, default=(0, 0))
        if best > 0.9:
            found.append((start // 0x800, files[n], [name for key, name in MAPS.items() if files[n].get(key) != maps[key]]))
    return found


def compare(path: str, folder: str) -> int:
    files = [pc_level(file) for file in sorted(Path(folder).rglob("*")) if file.suffix.lower() == ".ldf"]
    if not files:
        raise SystemExit(f"{folder}: no .ldf files")
    with open(ua_disc.ROOT / "data" / "arenas.tsv", encoding="utf-8", newline="") as handle:
        names = {f"l{row['pc_map']}{row['pc_map']}.ldf": row["name"] for row in csv.DictReader(handle, delimiter="\t")}
    with ua_disc.open_disc(path) as disc:
        found = find_levels(ua_disc.read(disc, "/LDF/LDF.BIN"), files)
    for start, f, differs in found:
        print(f"{start:4}  {f['file']:14} {f['title']:24} {'the same' if not differs else 'differs: ' + ', '.join(differs):24} "
              f"{names.get(f['file'].lower(), '')}".rstrip())
    missing = [f["file"] for f in files if not any(f is other for _, other, _ in found)]
    print(f"{len(found)} of the {len(files)} levels are on this disc, {sum(not differs for _, _, differs in found)} of them the same "
          "in every sector" + (f"; not on it: {', '.join(missing)}" if 0 < len(missing) < 10 else ""))
    if known(path):
        by_name = {f["file"].lower(): f for f in files}
        moved = [name for (file, name), level in zip(names.items(), arenas(path)) if file in by_name and
                 sorted((h["owner"], *sector(h)) for h in level.hosts()) != sorted(by_name[file]["hosts"])]
        print("Host Stations of the arenas: " + ("all where the PC game has them" if not moved else f"moved in {', '.join(moved)}"))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("arenas", "list them"), ("records", "list what one of them holds"), ("compare", "find the PC game's levels on it")):
        command = commands.add_parser(name, help=text)
        command.add_argument("disc", help="a .cue sheet or a raw .bin")
        if name == "records":
            command.add_argument("number", type=int, help="0 to 15")
        if name == "compare":
            command.add_argument("folder", help="the PC game's LEVELS folder")
    args = parser.parse_args(argv)
    if args.command == "compare":
        return compare(args.disc, args.folder)
    levels = arenas(args.disc)
    if args.command == "records":
        for name, found in levels[args.number].records:
            print(f"{name}: " + ", ".join(f"{key} {value}" for key, value in found.items() if value not in ([], {})))
        return 0
    for number, (name, level) in enumerate(zip(arena_names(), levels)):
        hosts = ", ".join(f"{OWNERS.get(h['owner'], h['owner'])} at {sector(h)}" for h in level.hosts())
        print(f"{number:2}  {name:16} {level.width:2} by {level.height:2}  set {level.set}  {hosts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
