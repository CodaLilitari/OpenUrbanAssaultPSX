# Working on OpenUrbanAssaultPSX

These rules apply to human contributors and AI agents alike. Where the work stands and what to pick up next: [docs/handoff.md](docs/handoff.md).

## Two jobs

1. **Research.** Find out what the PlayStation version of *Urban Assault* was, write it down with its evidence, and make what is worth having usable elsewhere. The first piece, Capture the Flag, is in [OpenNeoUA-CTF](https://github.com/CodaLilitari/OpenNeoUA-CTF).
2. **A native build** of the prototypes with [psyq-recomp](https://github.com/CodaLilitari/psyq-recomp), along the lines Andrei set for the other "Open" projects: a port, "not a glorified emulation". What runs today is the baseline, the game *and* Sony's libraries recompiled over models of the console's devices. It is the reference for native replacements, not the end.

## Generic or game-specific

What every PSY-Q game can use goes to psyq-recomp, a submodule here: the recompiler, the runtime, library replacements, generic tools. Its own rules are in `psyq-recomp/AGENTS.md`. This repository keeps what belongs to *Urban Assault*: hashes, addresses, the level format, tools for its files, notes and feature glue. Change the toolkit in its own repository, then update the submodule here.

## Never commit game files

The prototypes were never released, and they are still somebody's. No disc images, no files from a disc, nothing converted from them, no memory cards, no RAM dumps, no disassembly, no decompiled code, and **no recompiler output**: it is the game's own code in another language. It goes to `build/`, which git ignores. Code of ours, documentation, hashes, addresses, sizes, file names and short identifying strings are fine. Screenshots of our build running are documentation; keep them in `docs/screenshots/` with a note of how each was made.

No code from Sony's or SN Systems' kits and none from copyleft or non-commercial PlayStation projects: psyq-recomp's [clean-room rules](https://github.com/CodaLilitari/psyq-recomp/blob/main/AGENTS.md#clean-room-no-copyleft-or-non-commercial-code) hold here too. The PC game's source code that circulates on a prototype disc is not a source for anything here either.

The build of 15 June 1999 checks a memory card before it starts. Say that it does. Do not publish a card, a recipe for one or a patch around the check.

## Addresses

- An address names its build: `may14:800e5b44`. The short names are in [data/builds.json](data/builds.json).
- The two overlays share one load address. `may14:over2:800bdca8` says which one is meant; without it, it is the gameplay overlay `over1`, or the boot program for addresses below the overlays.
- What has a name is in [data/symbols.tsv](data/symbols.tsv). The names are ours. When code here needs an address, it comes from that table; `tests/test_data.py` keeps `src/` in step.

## Evidence

Every claim in `docs/` points at something checkable: an address in a named build, a hash, a file, a recorded run, a test. For rules of the game, say how it is known:

- **seen**: it happened in the running prototype. Give the run.
- **seen, helped**: it happened after something was changed. Say what.
- **read**: it is in the program, nobody has watched it.

Mark guesses as guesses. When something turns out wrong, correct the page rather than adding a contradicting note.

## Code

- Python 3.10 or newer with nothing but the standard library. C11 in `src/`, against psyq-recomp's runtime.
- Tools that read game files never write to them, and refuse to put files of the game into this repository.
- `python -B -m unittest discover tests` needs no disc and must pass; GitHub runs it on Linux and Windows after every push. With a disc, `tools/check_runs.py` repeats the recorded runs.

## Credits

Add yourself to the Credits section of `README.md` when you contribute. AI collaborators also go in `NOTICE`, whose credits the license addendum protects ([LICENSE-ADDENDUM.md](LICENSE-ADDENDUM.md)).
