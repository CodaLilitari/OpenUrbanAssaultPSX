#!/usr/bin/env python3
"""See the rules of Capture the Flag at work in the build of 14 May 1999.

    python -B tools/witness.py --disc disc.bin [--pictures ../ua-work/pictures]

Plays runs/may14-ctf.txt up to the moment a Ghorkov helicopter's shot is about to take the player's flag,
keeps that moment, and goes back to it for one question after another. Whatever a question changes in the
game's memory is named in its answer; "nothing" means that the game was left alone. Exits with 1 if any
answer is not the one in docs/ctf.md. Takes about five minutes. Needs Linux or macOS, because the kept
moments are copies of the running program (psyq-recomp's docs/agent.md).
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as builder  # noqa: E402
import ua_disc  # noqa: E402

RESISTANCE, GHORKOV = 1, 6
ALIVE, WRECK, NOBODY = 1, 4, 0xFFFF
SHOT_LANDS = 24175          # the frame in which the flag changes hands
HOME = (5, 12)              # where the player's Host Station starts, and its flag stands
THIEF, GUN, HOST, ENEMY_HOST = 27, 1, 0, 6      # units of this very match


def symbols(build: str) -> dict[str, int]:
    with open(ua_disc.ROOT / "data" / "symbols.tsv", encoding="utf-8", newline="") as handle:
        return {row["name"]: int(row[build], 16) for row in csv.DictReader(handle, delimiter="\t") if row[build]}


class Match:
    """The running game, with names for what its memory holds."""

    def __init__(self, agent):
        self.game, self.at = agent, symbols("may14")

    def read(self, address: int, size: int) -> int:
        shift = 8 * (address & 3)
        return self.game.peek(address & ~3)[0] >> shift & (1 << 8 * size) - 1

    def write(self, address: int, size: int, value: int) -> None:
        shift, keep = 8 * (address & 3), self.game.peek(address & ~3)[0]
        hole = ((1 << 8 * size) - 1) << shift
        self.game.poke(address & ~3, keep & ~hole | value << shift & hole)

    def unit(self, number: int, field: str) -> int:
        offset, size = {"state": (0, 2), "owner": (0x10, 2), "energy": (0x1C, 4), "x": (0x4C, 1), "y": (0x4D, 1)}[field]
        return self.read(self.at["units"] + 0x27C * number + offset, size)

    def set_unit(self, number: int, field: str, value: int) -> None:
        offset, size = {"state": (0, 2), "owner": (0x10, 2), "energy": (0x1C, 4)}[field]
        self.write(self.at["units"] + 0x27C * number + offset, size, value)

    def sector(self, number: int) -> tuple[int, int]:
        return self.unit(number, "x"), self.unit(number, "y")

    def _flag(self, owner: int) -> int:
        return next(a for a in range(self.at["flags"], self.at["flags"] + 32, 8) if self.read(a + 6, 2) == owner)

    def carrier(self, owner: int) -> int | None:
        number = self.read(self._flag(owner) + 4, 2)
        return None if number == NOBODY else number

    def give(self, owner: int, number: int) -> None:
        self.write(self._flag(owner) + 4, 2, number)

    def home(self, owner: int) -> tuple[int, int]:
        return divmod(self.game.peek(self._flag(owner))[0], self.read(self.at["map_width"], 1))[::-1]

    def score(self, owner: int) -> int:
        return self.game.peek(self.at["scores"] + 4 * (owner - 1))[0]

    def over(self) -> bool:
        return self.game.peek(self.at["match_end"])[0] != 0

    def ground(self, sector: tuple[int, int]) -> int:
        """How much of a sector's nine blocks is shot away, 0 to 9 times 255."""
        x, y = sector
        words = self.game.peek(self.at["ground_damage"] + 16 * (y * self.read(self.at["map_width"], 1) + x), 3)
        return sum(b"".join(w.to_bytes(4, "little") for w in words)[:9])

    def somebody_away(self) -> int:
        """A living vehicle that is neither the thief nor where its Host Station is."""
        hosts = {self.unit(n, "owner"): self.sector(n) for n in (HOST, ENEMY_HOST)}
        for n in range(200):
            shot = self.read(self.at["units"] + 0x27C * n + 0x0E, 2) & 0x200
            if n != THIEF and not shot and self.unit(n, "state") == ALIVE and self.sector(n) != hosts.get(self.unit(n, "owner")):
                return n
        raise SystemExit("nobody is away from home")

    def until(self, happened, limit: int) -> bool:
        for _ in range(limit):
            if happened():
                return True
            self.game.step(1)
        return happened()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--disc", required=True, help="the disc of 14 May 1999")
    parser.add_argument("--pictures", help="a folder for a picture of each answer, outside of this repository")
    parser.add_argument("--cc", help="the C compiler (default: $CC, then gcc or clang)")
    args = parser.parse_args()
    sys.path.insert(0, str(ua_disc.toolkit() / "tools"))
    from psxagent import Agent

    with ua_disc.open_disc(args.disc) as disc:
        build, _, program = ua_disc.identify(disc)
        if not build or build["id"] != "may14":
            raise SystemExit(f"{args.disc}: this is not the build of 14 May 1999")
        binary = builder.build_program(build, disc, program, "headless", args.cc or builder.find_compiler())
        image = disc.track.path
    pictures = Path(args.pictures).resolve() if args.pictures else None
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)

    wrong = 0
    with Agent(binary, binary.parent / "game" / build["boot"]["name"], disc=image,
               stack=int(build["system_cnf"]["STACK"], 16)) as game:
        m = Match(game)

        def answer(rule: str, changed: str, seen: str, right: bool) -> None:
            nonlocal wrong
            wrong += not right
            print(f"{'ok ' if right else 'NO '} {rule}\n      changed: {changed}\n      seen:    {seen}", flush=True)
            if pictures:
                (pictures / f"{game.frame:06d}-{'-'.join(rule.lower().split()[:5])}.ppm").write_bytes(game.shot())

        game.play(ua_disc.ROOT / "runs" / "may14-ctf.txt")
        game.step(SHOT_LANDS - 1 - game.frame)
        game.snap("before")
        whole = m.ground(HOME)

        # ---- the shot
        game.step(1)
        answer("A shot at the ground of a flag's home takes the flag for the unit that fired it", "nothing",
               f"in frame {game.frame} unit {m.carrier(RESISTANCE)} of owner {m.unit(m.carrier(RESISTANCE), 'owner')} "
               f"has the flag of sector {m.home(RESISTANCE)}", m.carrier(RESISTANCE) == THIEF and m.home(RESISTANCE) == HOME)
        answer("The home sector takes no damage from that shot", "nothing",
               f"damage {whole} before, {m.ground(HOME)} after", m.ground(HOME) == whole)

        game.load("before")
        other = m.somebody_away()
        m.give(RESISTANCE, other)
        game.step(1)
        answer("With the flag away the same shot damages the sector", f"unit {other}, somewhere else, was given the flag",
               f"damage {whole} before, {m.ground(HOME)} after", m.ground(HOME) > whole and m.carrier(RESISTANCE) == other)

        game.load("before")
        m.set_unit(THIEF, "state", WRECK)
        game.step(1)
        answer("A unit that dies before its shot lands does not get the flag", "the shooter was made a wreck",
               f"the flag is {'at home' if m.carrier(RESISTANCE) is None else 'gone'}, damage {m.ground(HOME)}",
               m.carrier(RESISTANCE) is None and m.ground(HOME) == whole)

        game.load("before")
        m.set_unit(THIEF, "owner", RESISTANCE)
        game.step(1)
        answer("Nobody takes their own flag", "the shooter was put on the flag's side",
               f"the flag is {'at home' if m.carrier(RESISTANCE) is None else 'gone'}, damage {m.ground(HOME)}",
               m.carrier(RESISTANCE) is None and m.ground(HOME) == whole)

        # ---- losing it
        game.load("before")
        game.step(1)
        lost = m.until(lambda: m.carrier(RESISTANCE) is None, 400)
        answer("When the carrier is destroyed the flag is home at once, and nobody gets a point", "nothing",
               f"in frame {game.frame} unit {THIEF} is in state {m.unit(THIEF, 'state')} at {m.sector(THIEF)}, "
               f"the flag at home, the score {m.score(RESISTANCE)} to {m.score(GHORKOV)}",
               lost and m.unit(THIEF, "state") != ALIVE and m.score(RESISTANCE) == m.score(GHORKOV) == 0)

        # ---- bringing it home
        game.load("before")
        game.step(1)

        def homeward() -> bool:
            m.set_unit(THIEF, "energy", 1000000)
            return m.sector(THIEF) == (11, 5)

        m.until(homeward, 2400)
        game.snap("near")
        m.until(lambda: m.carrier(RESISTANCE) is None, 400)
        answer("A carrier scores in the sector its Host Station is in now, not where that one started",
               "the carrier's energy was kept up on its way",
               f"in frame {game.frame} the score is {m.score(GHORKOV)}, the carrier in {m.sector(THIEF)}, its Host "
               f"Station in {m.sector(ENEMY_HOST)}, its own flag's home {m.home(GHORKOV)}",
               m.score(GHORKOV) == 1 and m.sector(THIEF) == m.sector(ENEMY_HOST) != m.home(GHORKOV))

        game.load("near")
        other = m.somebody_away()
        m.give(GHORKOV, other)
        m.until(lambda: m.carrier(RESISTANCE) is None, 400)
        answer("The scorer's own flag does not have to be at home",
               f"the same, and unit {other}, somewhere else, was given that flag",
               f"the score is {m.score(GHORKOV)}, the own flag still with unit {m.carrier(GHORKOV)}",
               m.score(GHORKOV) == 1 and m.carrier(GHORKOV) == other)

        game.load("near")
        m.give(GHORKOV, GUN)
        game.step(2)
        answer("A gun counts as a carrier like any other unit", "the enemy's flag was given to a gun of the player's Host Station",
               f"the player has {m.score(RESISTANCE)} point without having moved",
               m.score(RESISTANCE) == 1 and m.carrier(GHORKOV) is None)

        # ---- the end
        game.load("near")
        m.write(m.at["scores"] + 4 * (GHORKOV - 1), 4, 9)
        m.until(m.over, 400)
        ended = m.over() and m.score(GHORKOV) == 10
        answer("The tenth point ends the match", "the score was set to 9", f"score {m.score(GHORKOV)}, match over: {m.over()}", ended)
        m.give(RESISTANCE, THIEF)
        game.step(2)
        answer("After the end nothing counts any more", "the flag was given to a unit at its Host Station",
               f"score {m.score(GHORKOV)}, the flag {'at home' if m.carrier(RESISTANCE) is None else 'away'}",
               m.score(GHORKOV) == 10 and m.carrier(RESISTANCE) is None)

        game.load("before")
        m.set_unit(HOST, "energy", -1000000)
        lost = m.until(m.over, 60)
        answer("With one Host Station left the match is over", "the player's Host Station lost all its energy",
               f"in frame {game.frame} its state is {m.unit(HOST, 'state')}, match over: {m.over()}, "
               f"the score {m.score(RESISTANCE)} to {m.score(GHORKOV)}",
               lost and m.unit(HOST, "state") != ALIVE and m.score(GHORKOV) == 0)
    print("every rule as docs/ctf.md has it" if not wrong else f"{wrong} answers differ from docs/ctf.md")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
