#!/usr/bin/env python3
"""Repeat the recorded runs and compare what happens in them with the logs in runs/.

    python -B tools/check_runs.py may14.cue may07.cue
    python -B tools/check_runs.py may14.cue --record

Every run of data/runs.json whose disc is among the given ones is built and played from power-on. The log is
what --option watch writes (src/ua_game.c): the mode, the flags, the scores, the end and who is alive. The
same input gives the same log on every machine, so any difference means that the toolkit or this repository
changed what the game does. --record writes the new logs instead: look at the difference before committing it.
"""
from __future__ import annotations

import argparse
import difflib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as builder  # noqa: E402
import ua_disc  # noqa: E402

ROOT = ua_disc.ROOT


def runs() -> list[dict]:
    return json.loads((ROOT / "data" / "runs.json").read_text(encoding="utf-8"))["runs"]


def play(run: dict, build: dict, binary: Path, image: Path) -> str:
    """The log of one run."""
    with tempfile.TemporaryDirectory(prefix="ua-run-") as folder:
        log = Path(folder) / "watch.log"
        command = builder.command_for(build, binary, str(image)) + ["--frames", str(run["frames"]), "--input", str(ROOT / run["input"]),
                                                                    "--option", f"watch={log}"]
        for name, value in run["options"].items():
            command += ["--option", f"{name}={value}"]
        done = subprocess.run(command, cwd=folder, capture_output=True, text=True, errors="replace")
        if done.returncode not in (0, 6):                       # 6: the frames are used up
            raise SystemExit(f"{run['name']}: the game stopped with exit code {done.returncode}\n{done.stderr[-2000:]}")
        return log.read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("discs", nargs="+", help=".cue sheets or raw .bin images")
    parser.add_argument("--record", action="store_true", help="write the logs instead of comparing them")
    parser.add_argument("--cc", help="the C compiler (default: $CC, then gcc or clang)")
    args = parser.parse_args(argv)
    cc = args.cc or builder.find_compiler()
    if not cc:
        raise SystemExit("no C11 compiler found: install gcc or clang, or name one with --cc")
    wrong = played = 0
    for path in args.discs:
        with ua_disc.open_disc(path) as disc:
            build, name, program = ua_disc.identify(disc)
            mine = [run for run in runs() if build and run["build"] == build["id"]]
            if not mine:
                print(f"{path}: {'no run for ' + build['id'] if build else name + ' is not the program of a known build'}")
                continue
            binary = builder.build_program(build, disc, program, "headless", cc)
            image = disc.track.path
        for run in mine:
            seen, expected = play(run, build, binary, image), ROOT / run["log"]
            played += 1
            if args.record:
                expected.write_text(seen, encoding="utf-8", newline="\n")
                print(f"{run['name']}: recorded {len(seen.splitlines())} lines")
                continue
            lines = list(difflib.unified_diff(expected.read_text(encoding="utf-8").splitlines(), seen.splitlines(),
                                              run["log"], "now", lineterm="", n=1))
            print(f"{run['name']}: {'the same' if not lines else 'DIFFERENT'}. {run['shows']}")
            print("\n".join(lines[:40])) if lines else None
            wrong += bool(lines)
    if not played:
        raise SystemExit("none of these discs has a recorded run")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
