#!/usr/bin/env python3
"""Turn the pictures, sounds and models of a prototype disc into files other programs can open.

    python -B tools/ua_assets.py pictures disc.cue ../ua-work/may14
    python -B tools/ua_assets.py sounds disc.cue ../ua-work/may14
    python -B tools/ua_assets.py models disc.cue ../ua-work/may14
    python -B tools/ua_assets.py menus "C:/Games/OpenNeoUA" dec18.cue may14.cue

Pictures become PNG, sounds WAV, models OBJ (their shape, without textures). `menus` puts the PlayStation
version's menu pictures where OpenNeoUA-CTF looks for them. There are two sets of four: one on the discs up
to March 1999, the other on those from May on. With one disc of each, every page has a picture of its own.
The formats are described in docs/formats.md. What comes out belongs to the game like the disc itself, so
nothing is written into this repository.
"""
from __future__ import annotations

import argparse
import hashlib
import struct
import sys
import wave
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ua_disc  # noqa: E402

SECTOR = 2048
RATE = 8000             # every sound, found by comparing them with the PC game's recordings
FILTERS = ((0, 0), (60, 0), (115, -52), (98, -55), (122, -60))

# The menu pictures by the hash of their pixels: which set and which of its four. And the game's
# name in two versions, which stands over them. The last builds have all this inside JOIN/FE.DAT.
MENU_PICTURES = {
    "dd870c641c": "a1", "515ecbe262": "a1", "0f30afa436": "a2", "57e02ce8d3": "a3", "c0271db11b": "a4",
    "07d2403ede": "b1", "a4b16c1496": "b2", "93cd2da7f1": "b3", "2c47f017df": "b4",
    "2974c6cd3e": "name1", "f8734688cf": "name2",
}
# A page of OpenNeoUA, the picture it gets, and the one it gets when only discs of the other set are there.
MENU_PAGES = {
    "title": ("a2", "b4"), "multiplayer": ("b3", "a4"), "arena": ("b4", "a2"), "database": ("a1", "b1"),
    "input": ("a4", "b3"), "options": ("a3", "b2"), "save": ("b1", "a1"), "about": ("b2", "a3"),
}


class Picture:
    def __init__(self, width: int, height: int, rgb: bytes):
        self.width, self.height, self.rgb = width, height, rgb

    def png(self) -> bytes:
        def chunk(kind: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        row = self.width * 3
        lines = b"".join(b"\0" + self.rgb[at:at + row] for at in range(0, row * self.height, row))
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(lines, 9)) + chunk(b"IEND", b""))

    def darker(self, factor: float) -> Picture:
        table = bytes(int(value * factor) for value in range(256))
        return Picture(self.width, self.height, self.rgb.translate(table))


def raw_picture(data: bytes, at: int = 0) -> Picture | None:
    """256 colors behind a header that begins with "mhwanh"."""
    if data[at:at + 6] != b"mhwanh":
        return None
    width, height, colors = struct.unpack_from(">3H", data, at + 8)
    pixels = data[at + 800:at + 800 + width * height]
    if colors != 256 or len(pixels) != width * height:
        return None
    red, green, blue = (bytes(data[at + 32 + part:at + 800:3]) for part in range(3))
    rgb = bytearray(3 * len(pixels))
    rgb[0::3], rgb[1::3], rgb[2::3] = pixels.translate(red), pixels.translate(green), pixels.translate(blue)
    return Picture(width, height, bytes(rgb))


def gfx_picture(data: bytes) -> Picture | None:
    """16 colors. The file does not say how wide it is: 128 for the small square ones, else 256."""
    count = (len(data) - 40) * 2
    width = 128 if count == 128 * 128 else 256
    if data[:8] != bytes(8) or count <= 0 or count % width:
        return None
    colors = struct.unpack_from("<16H", data, 8)
    parts = [bytes((c >> shift & 31) * 255 // 31 for c in colors) + bytes(240) for shift in (0, 5, 10)]
    pixels = bytearray(count)
    pixels[0::2] = data[40:].translate(bytes(value & 15 for value in range(256)))
    pixels[1::2] = data[40:].translate(bytes(value >> 4 for value in range(256)))
    rgb = bytearray(3 * count)
    for part in range(3):
        rgb[part::3] = pixels.translate(parts[part])
    return Picture(width, count // width, bytes(rgb))


def bank_sounds(data: bytes) -> dict[str, bytes]:
    """The sounds of a bank by name, still packed."""
    if data[:4] != b"BANK":
        return {}
    count = struct.unpack_from("<I", data, 4)[0]
    found, start = {}, 8 + 16 * count
    for n in range(count):
        name, at, size = struct.unpack_from("<8sII", data, 8 + 16 * n)
        found[name.split(b"\0")[0].decode("ascii")] = data[start + at:start + at + size]
    return found


def unpack_sound(data: bytes) -> bytes:
    """The console's ADPCM: 16 bytes for 28 samples of 16 bits."""
    out, before, last = [], 0, 0
    for at in range(0, len(data) - 15, 16):
        shift = data[at] & 15
        first, second = FILTERS[min(data[at] >> 4, 4)]
        for value in data[at + 2:at + 16]:
            for nibble in (value & 15, value >> 4):
                sample = ((nibble << 12 ^ 0x8000) - 0x8000 >> shift) + (last * first + before * second + 32 >> 6)
                before, last = last, max(-32768, min(32767, sample))
                out.append(last)
    return struct.pack(f"<{len(out)}h", *out)


def model_faces(data: bytes, at: int = 0) -> tuple[list[tuple[float, ...]], list[tuple[int, ...]]] | None:
    """Points and faces of a PW3 model."""
    if data[at:at + 4] != b"\3\0\0\0" or len(data) < at + 80:
        return None
    points, faces, first_point, first_face = struct.unpack_from("<4I", data, at + 56)
    if first_point != 80 or not points or first_face < 80 + 12 * points or at + first_face + 26 * faces > len(data):
        return None
    where = [tuple(v / 65536 for v in struct.unpack_from("<3i", data, at + 80 + 12 * n)) for n in range(points)]
    corners = [struct.unpack_from("<4H", data, at + first_face + 26 * n + 4) for n in range(faces)]
    return where, [c[:3] if c[3] >= points or c[3] == c[2] else c for c in corners]


def obj(where: list[tuple[float, ...]], faces: list[tuple[int, ...]]) -> str:
    # Z is up in the files. OBJ has y up.
    return "".join([f"v {x:.3f} {z:.3f} {-y:.3f}\n" for x, y, z in where]
                   + ["f " + " ".join(str(n + 1) for n in face) + "\n" for face in faces])


def files(disc):
    """Every file but the films, by its name without the version."""
    for entry in disc.entries():
        name = entry.path.strip("/").split(";")[0]
        if not entry.is_dir and not name.upper().endswith(".STR"):
            yield name, disc.read_file(entry)


def pictures(disc):
    for name, data in files(disc):
        at = data.find(b"mhwanh")
        if at == 0 and data.count(b"mhwanh") == 1:
            picture = raw_picture(data)
            if picture:
                yield name, picture
            continue
        while at >= 0:
            picture = raw_picture(data, at)
            if picture:
                yield f"{name}-{at:06x}", picture
            at = data.find(b"mhwanh", at + 1)
        if name.upper().endswith(".GFX"):
            picture = gfx_picture(data)
            if picture:
                yield name, picture


def sounds(disc):
    for name, data in files(disc):
        for sound, packed in bank_sounds(data).items():
            yield f"{name}/{sound}", unpack_sound(packed)


def models(disc):
    for name, data in files(disc):
        single = name.upper().endswith(".PW3")
        if not single and not name.upper().endswith("UNIT.BIN"):
            continue
        for at in (0,) if single else range(0, len(data), SECTOR):
            model = model_faces(data, at)
            if model:
                yield name if single else f"{name}-{at // SECTOR:03d}", obj(*model)


def with_banner(picture: Picture, banner: Picture) -> Picture:
    """The title of the game over a picture. The banner is in two pieces, first as a glow, then as letters."""
    rgb, wide = bytearray(picture.rgb), 462
    for y in range(42):
        for x in range(wide):
            column, row = (x, y) if x < 256 else (x - 256, y + 42)
            to = 3 * ((y + 4) * picture.width + x + 16)
            glow = 3 * (row * banner.width + column)
            letter = 3 * ((row + 84) * banner.width + column)
            for part in range(3):
                value = banner.rgb[letter + part]
                if banner.rgb[letter:letter + 3] == b"\xff\0\xff":
                    value = min(255, rgb[to + part] + banner.rgb[glow + part])
                rgb[to + part] = value
    return Picture(picture.width, picture.height, bytes(rgb))


def menu_pages(discs) -> dict[str, Picture]:
    found = {}
    for disc in discs:
        for name, picture in pictures(disc):
            if (picture.width, picture.height) in ((512, 240), (256, 256)):
                digest = pixel_hash(disc, name, picture.width * picture.height)
                if digest in MENU_PICTURES:
                    found.setdefault(MENU_PICTURES[digest], picture)
    pages, banner = {}, found.get("name2", found.get("name1"))
    for page, choice in MENU_PAGES.items():
        picture = next((found[key] for key in choice if key in found), None)
        if picture and page == "title":
            pages[page] = with_banner(picture, banner) if banner else picture
        elif picture:
            # Text stands right on these pages.
            pages[page] = picture.darker(0.6)
    return pages


def pixel_hash(disc, name: str, size: int) -> str:
    """The first digits of the hash of a picture's pixels, before their colors."""
    path, _, at = name.partition("-")
    data, start = ua_disc.read(disc, path), int(at, 16) if at else 0
    return hashlib.sha256(data[start + 800:start + 800 + size]).hexdigest()[:10]


def target(folder: str) -> Path:
    path = Path(folder).resolve()
    if path == ua_disc.ROOT or ua_disc.ROOT in path.parents:
        raise SystemExit("game files do not belong in this repository: choose a folder outside of it")
    return path


def write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("pictures", "PNG files"), ("sounds", "WAV files"), ("models", "OBJ files")):
        command = commands.add_parser(name, help=text)
        command.add_argument("disc", help="a .cue sheet or a raw .bin")
        command.add_argument("folder", help="where to write them, outside of this repository")
    command = commands.add_parser("menus", help="the menu pictures, for OpenNeoUA-CTF")
    command.add_argument("folder", help="the folder of the game, with Data in it")
    command.add_argument("discs", nargs="+", metavar="disc", help="one or two .cue sheets or raw .bin files")
    args = parser.parse_args(argv)
    folder = target(args.folder)

    if args.command == "menus":
        if not (folder / "Data").is_dir():
            raise SystemExit(f"{folder} has no folder Data: this is not the folder of the game")
        discs = [ua_disc.open_disc(path) for path in args.discs]
        try:
            pages = menu_pages(discs)
        finally:
            for disc in discs:
                disc.close()
        if not pages:
            raise SystemExit("no menu pictures on these discs")
        place = folder / "Data" / "Levels" / "Bg" / "PlayStation"
        for page, picture in pages.items():
            write(place / f"{page}.png", picture.png())
        print(f"{len(pages)} pictures in {place}")
        return 0

    count = 0
    with ua_disc.open_disc(args.disc) as disc:
        if args.command == "pictures":
            for name, picture in pictures(disc):
                write(folder / f"{name}.png", picture.png())
                count += 1
        elif args.command == "sounds":
            for name, samples in sounds(disc):
                path = folder / f"{name}.wav"
                path.parent.mkdir(parents=True, exist_ok=True)
                with wave.open(str(path), "wb") as out:
                    out.setnchannels(1)
                    out.setsampwidth(2)
                    out.setframerate(RATE)
                    out.writeframes(samples)
                count += 1
        else:
            for name, text in models(disc):
                write(folder / f"{name}.obj", text.encode("ascii"))
                count += 1
    print(f"{count} {args.command} in {folder}")
    return 0 if count else 1


if __name__ == "__main__":
    sys.exit(main())
