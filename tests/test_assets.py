"""ua_assets.py on pictures, a sound and a model made up here. Needs psyq-recomp, whose disc reader it uses."""
import contextlib
import hashlib
import io
import struct
import sys
import tempfile
import unittest
import wave
import zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(Path(__file__).resolve().parent)]
import ua_assets  # noqa: E402
from made_up_disc import write_disc  # noqa: E402

# Color n is (n, 255 - n, n / 2), but the last one is the one that the game's name leaves out.
COLORS = [(n, 255 - n, n // 2) for n in range(255)] + [(255, 0, 255)]


def raw(width: int, height: int, pixels: bytes) -> bytes:
    head = b"mhwanh\0\4" + struct.pack(">3H", width, height, 256)
    return head.ljust(32, b"\0") + b"".join(bytes(c) for c in COLORS) + pixels


def read_png(path: Path) -> tuple[int, int, list[tuple[int, ...]]]:
    data, at, packed, size = path.read_bytes(), 8, b"", (0, 0)
    while at < len(data):
        length, kind = struct.unpack_from(">I4s", data, at)
        body = data[at + 8:at + 8 + length]
        if zlib.crc32(kind + body) != struct.unpack_from(">I", data, at + 8 + length)[0]:
            raise ValueError("wrong checksum")
        size = struct.unpack_from(">II", body) if kind == b"IHDR" else size
        packed += body if kind == b"IDAT" else b""
        at += 12 + length
    lines, row = zlib.decompress(packed), 3 * size[0] + 1
    rgb = b"".join(lines[y * row + 1:(y + 1) * row] for y in range(size[1]))
    return *size, [tuple(rgb[n:n + 3]) for n in range(0, len(rgb), 3)]


class Assets(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def disc(self, name: str, **files: bytes) -> Path:
        return write_disc(self.folder / name, {key.replace("_", "."): data for key, data in files.items()})

    def run_tool(self, *arguments) -> tuple[int, str]:
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = ua_assets.main([str(a) for a in arguments])
        return code, said.getvalue()

    def test_pictures(self):
        one, two = raw(4, 2, bytes([0, 1, 2, 3, 250, 251, 252, 255])), raw(2, 2, bytes([9, 8, 7, 6]))
        colors = struct.pack("<16H", *([0, 0x7FFF, 0x001F, 0x7C00] + [0] * 12))
        small = bytes(8) + colors + bytes([0x21, 0x03]) + bytes(128 * 64 - 2)
        disc = self.disc("disc.bin", ONE_RAW=one, BOTH_DAT=bytes(100) + two + b"mhwanh, but no picture", ICON_GFX=small)
        self.assertEqual(self.run_tool("pictures", disc, self.folder / "out")[0], 0)
        self.assertEqual(sorted(p.name for p in (self.folder / "out").iterdir()),
                         ["BOTH.DAT-000064.png", "ICON.GFX.png", "ONE.RAW.png"])
        self.assertEqual(read_png(self.folder / "out" / "ONE.RAW.png"),
                         (4, 2, [COLORS[n] for n in (0, 1, 2, 3, 250, 251, 252, 255)]))
        self.assertEqual(read_png(self.folder / "out" / "BOTH.DAT-000064.png"), (2, 2, [COLORS[n] for n in (9, 8, 7, 6)]))
        width, height, pixels = read_png(self.folder / "out" / "ICON.GFX.png")
        self.assertEqual((width, height, pixels[:5]),
                         (128, 128, [(255, 255, 255), (255, 0, 0), (0, 0, 255), (0, 0, 0), (0, 0, 0)]))

    def test_sounds(self):
        # The first block has the samples as they are, the second one adds 60/64 of the sample before.
        blocks = bytes([0x00, 0, 0x21, 0xF0] + [0] * 12) + bytes([0x14, 0, 0x01] + [0] * 13)
        blocks = blocks[:15] + b"\x10" + blocks[16:]
        bank = b"BANK" + struct.pack("<I8sII", 1, b"SIREN", 0, len(blocks)) + blocks
        disc = self.disc("disc.bin", A_BNK=bank)
        self.assertEqual(self.run_tool("sounds", disc, self.folder / "out")[0], 0)
        with wave.open(str(self.folder / "out" / "A.BNK" / "SIREN.wav")) as sound:
            self.assertEqual((sound.getnchannels(), sound.getsampwidth(), sound.getframerate(), sound.getnframes()),
                             (1, 2, ua_assets.RATE, 56))
            samples = struct.unpack("<56h", sound.readframes(56))
        self.assertEqual(samples[:4], (4096, 8192, 0, -4096))
        self.assertEqual(samples[27], 4096)
        self.assertEqual(samples[28:31], (256 + 3840, 3840, 3600))

    def test_model(self):
        points = [(0, 0, 0), (2, 0, 0), (2, 0, 1), (0, 0, 1)]
        faces = [(0, 1, 2, 3), (0, 1, 2, 0xFFFF)]
        body = b"\3\0\0\0".ljust(56, b"\0") + struct.pack("<4I", len(points), len(faces), 80, 80 + 12 * len(points))
        body = body.ljust(80, b"\0") + b"".join(struct.pack("<3i", *(v * 65536 for v in p)) for p in points)
        body += b"".join(bytes(4) + struct.pack("<4H", *f) + bytes(14) for f in faces)
        disc = self.disc("disc.bin", FLAG_PW3=body)
        self.assertEqual(self.run_tool("models", disc, self.folder / "out")[0], 0)
        lines = (self.folder / "out" / "FLAG.PW3.obj").read_text().splitlines()
        self.assertEqual(lines[2:], ["v 2.000 1.000 -0.000", "v 0.000 1.000 -0.000", "f 1 2 3 4", "f 1 2 3"])

    def test_nothing_there(self):
        disc = self.disc("disc.bin", README_TXT=b"nothing of interest")
        for kind in ("pictures", "sounds", "models"):
            self.assertEqual(self.run_tool(kind, disc, self.folder / "out")[0], 1)
        (self.folder / "Data").mkdir()
        with self.assertRaisesRegex(SystemExit, "no menu pictures"):
            self.run_tool("menus", self.folder, disc)

    def test_menus(self):
        plain = {key: bytes([n]) * (512 * 240) for n, key in enumerate(("a1", "a2", "a3", "a4", "b1", "b2", "b3", "b4"), 100)}
        # The name of the game: the glow in the upper half is color 10, and one letter stands in it.
        name = bytes([10]) * (256 * 84) + bytes([255]) * 5 + bytes([200]) + bytes([255]) * (256 * 172 - 6)
        known = {hashlib.sha256(pixels).hexdigest()[:10]: key for key, pixels in (*plain.items(), ("name2", name))}
        early = self.disc("early.bin", **{f"BDROP{n}_RAW": raw(512, 240, plain[f"a{n}"]) for n in (1, 2, 3, 4)})
        late = self.disc("late.bin", FE_DAT=bytes(7) + b"".join(raw(512, 240, plain[f"b{n}"]) for n in (1, 2, 3, 4))
                         + raw(256, 256, name))
        game = self.folder / "game"
        with mock.patch.dict(ua_assets.MENU_PICTURES, known, clear=True):
            with self.assertRaisesRegex(SystemExit, "no folder Data"):
                self.run_tool("menus", game, early, late)
            (game / "Data").mkdir(parents=True)
            self.assertEqual(self.run_tool("menus", game, early, late)[0], 0)
            place = game / "Data" / "Levels" / "Bg" / "PlayStation"
            pages = {path.stem: read_png(path) for path in place.iterdir()}
            self.run_tool("menus", game, late)
            late_only = {path.stem: read_png(path)[2][-1] for path in place.iterdir()}

        def dark(color: int) -> tuple[int, ...]:
            return tuple(int(part * 0.6) for part in COLORS[color])

        self.assertEqual({size[:2] for size in pages.values()}, {(512, 240)})
        self.assertEqual({page: size[2][-1] for page, size in pages.items()},
                         {"title": COLORS[101], "database": dark(100), "options": dark(102), "input": dark(103),
                          "save": dark(104), "about": dark(105), "multiplayer": dark(106), "arena": dark(107)})
        title = pages["title"][2]
        glow = tuple(min(255, a + b) for a, b in zip(COLORS[101], COLORS[10]))
        self.assertEqual(title[4 * 512 + 15:4 * 512 + 23], [COLORS[101]] + [glow] * 5 + [COLORS[200], glow])
        self.assertEqual(title[3 * 512 + 16], COLORS[101])
        self.assertEqual(late_only, {"title": COLORS[107], "arena": dark(107), "database": dark(104), "save": dark(104),
                                     "options": dark(105), "about": dark(105), "input": dark(106), "multiplayer": dark(106)})

    def test_no_game_files_in_this_repository(self):
        disc = self.disc("disc.bin", ONE_RAW=raw(1, 1, b"\0"))
        for place in (ROOT, ROOT / "docs"):
            with self.assertRaisesRegex(SystemExit, "outside of it"):
                self.run_tool("pictures", disc, place)


if __name__ == "__main__":
    unittest.main()
