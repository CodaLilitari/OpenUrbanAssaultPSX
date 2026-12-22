"""ua_disc.py on a disc made up here. Needs psyq-recomp, whose disc reader it uses."""
import contextlib
import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(Path(__file__).resolve().parent)]
import ua_disc  # noqa: E402
from made_up_disc import write_disc  # noqa: E402

CNF = b"BOOT = cdrom:\\PSX.EXE;1\r\nTCB = 4\r\nEVENT = 10\r\nSTACK = 801fff00\r\n"
PROGRAM, TEXT = b"PS-X EXE" + bytes(5000), bytes(range(256)) * 9


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Disc(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.disc = write_disc(self.folder / "disc.bin", {"SYSTEM.CNF": CNF, "PSX.EXE": PROGRAM, "OVER1.TXT": TEXT})

    def run_tool(self, *arguments) -> tuple[int, str]:
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = ua_disc.main([str(a) for a in arguments])
        return code, said.getvalue()

    def test_unknown_disc(self):
        code, said = self.run_tool("identify", self.disc)
        self.assertEqual(code, 1)
        self.assertIn(f"unknown build: PSX.EXE, {len(PROGRAM)} bytes, sha256 {sha256(PROGRAM)}", said)

    def test_known_disc(self):
        build = {"id": "new", "date": "1999-05-14", "label": "Made up", "boot": {"name": "PSX.EXE", "sha256": sha256(PROGRAM)},
                 "overlays": {"over1": {"text": {"name": "OVER1.TXT", "sha256": sha256(TEXT)}}}}
        with mock.patch.object(ua_disc, "builds", lambda: [build]):
            self.assertEqual(self.run_tool("identify", self.disc), (0, "new: 1999-05-14, Made up\noverlays as expected\n"))
            build["overlays"]["over1"]["text"]["sha256"] = "0" * 64
            code, said = self.run_tool("identify", self.disc)
        self.assertEqual(code, 1)
        self.assertIn("differ from the known build: OVER1.TXT", said)

    def test_files(self):
        code, said = self.run_tool("ls", self.disc)
        self.assertEqual((code, len(said.splitlines())), (0, 3))
        self.run_tool("extract", self.disc, self.folder / "out", "/OVER1.TXT")
        self.assertEqual((self.folder / "out" / "OVER1.TXT").read_bytes(), TEXT)
        self.assertEqual([p.name for p in (self.folder / "out").iterdir()], ["OVER1.TXT"])

    def test_no_game_files_in_this_repository(self):
        for place in (ROOT, ROOT / "docs"):
            with self.assertRaises(SystemExit):
                self.run_tool("extract", self.disc, place)

    def test_boot_name(self):
        self.assertEqual(ua_disc.boot_name("BOOT=cdrom:SCES_019.63;1\r\n"), "SCES_019.63")
        self.assertEqual(ua_disc.boot_name("TCB = 4\nBOOT = cdrom:\\PSX.EXE;1\n"), "PSX.EXE")


if __name__ == "__main__":
    unittest.main()
