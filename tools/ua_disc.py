#!/usr/bin/env python3
"""Tell which build of the Urban Assault prototype a disc image holds, and read files from it.

    python -B tools/ua_disc.py identify disc.cue
    python -B tools/ua_disc.py ls disc.cue
    python -B tools/ua_disc.py extract disc.cue ../ua-work/may14 /PSX.EXE /OVER1.TXT /LDF/LDF.BIN

A disc image is a CUE sheet or a raw .bin (2352 bytes a sector). Nothing is ever written into it or
next to it. The builds are those of data/builds.json, told apart by the hash of the program the disc
boots. Needs Python 3.10 or newer and the psyq-recomp submodule.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def toolkit() -> Path:
    for candidate in (ROOT / "psyq-recomp", ROOT.parent / "psyq-recomp"):
        if (candidate / "recomp" / "psxrecomp.py").exists():
            return candidate
    raise SystemExit("psyq-recomp not found: run `git submodule update --init`, or put it next to this repository")


def builds() -> list[dict]:
    return json.loads((ROOT / "data" / "builds.json").read_text(encoding="utf-8"))["builds"]


def title(build: dict) -> str:
    return f"{build['date']}, {build['label']}" if build["label"] else build["date"]


def open_disc(path: str | Path):
    """psyq-recomp's disc reader on a CUE sheet or a raw image."""
    sys.path.insert(0, str(toolkit() / "tools"))
    import psxdisc
    try:
        return psxdisc.Disc(str(path))
    except (OSError, psxdisc.DiscError) as error:
        raise SystemExit(f"{path}: {error}")


def boot_name(system_cnf: str) -> str:
    """The program SYSTEM.CNF starts: "BOOT = cdrom:\\PSX.EXE;1" is PSX.EXE."""
    match = re.search(r"^\s*BOOT\s*=\s*cdrom:\\*([^;\s]+)", system_cnf, re.M | re.I)
    if not match:
        raise SystemExit("SYSTEM.CNF does not name a program to boot")
    return match[1].replace("\\", "/")


def read(disc, name: str) -> bytes:
    return disc.read_file(disc.find("/" + name.lstrip("/")))


def identify(disc) -> tuple[dict | None, str, bytes]:
    """The build a disc holds (None if it is none of the known ones), its boot program's name and bytes."""
    name = boot_name(read(disc, "SYSTEM.CNF").decode("ascii", "replace"))
    program = read(disc, name)
    digest = hashlib.sha256(program).hexdigest()
    return next((b for b in builds() if b["boot"]["sha256"] == digest), None), name, program


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("identify", "which build is it?"), ("ls", "list its files"), ("extract", "copy files from it")):
        command = commands.add_parser(name, help=text)
        command.add_argument("disc", help="a .cue sheet or a raw .bin")
        if name == "extract":
            command.add_argument("folder", help="where to write them, outside of this repository")
            command.add_argument("files", nargs="*", help="paths on the disc (default: every file)")
    args = parser.parse_args(argv)

    with open_disc(args.disc) as disc:
        if args.command == "ls":
            for entry in disc.entries():
                if not entry.is_dir:
                    print(f"{entry.size:10d}  {entry.path}")
            return 0
        if args.command == "extract":
            folder = Path(args.folder).resolve()
            if folder == ROOT or ROOT in folder.parents:
                raise SystemExit("game files do not belong in this repository: choose a folder outside of it")
            for entry in [disc.find("/" + f.lstrip("/")) for f in args.files] or [e for e in disc.entries() if not e.is_dir]:
                target = folder / entry.path.strip("/").split(";")[0]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(disc.read_file(entry))
                print(target)
            return 0
        build, name, program = identify(disc)
        if not build:
            print(f"unknown build: {name}, {len(program)} bytes, sha256 {hashlib.sha256(program).hexdigest()}")
            return 1
        print(f"{build['id']}: {title(build)}")
        wrong = [part["name"] for overlay in build["overlays"].values() for part in overlay.values()
                 if hashlib.sha256(read(disc, part["name"])).hexdigest() != part["sha256"]]
        print("overlays as expected" if not wrong else f"these files differ from the known build: {', '.join(wrong)}")
        return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
