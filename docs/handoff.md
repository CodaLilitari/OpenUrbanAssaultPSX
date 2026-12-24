# Handoff

State of 23 December 2026. The rules for working here are in [AGENTS.md](../AGENTS.md).

## What there is

- **All thirteen builds** are described ([builds.md](builds.md)) and build with `tools/build.py`. Eleven run into the game.
- **Capture the Flag** is known completely, and twelve statements about it can be asked of the running game (`tools/witness.py`; [ctf.md](ctf.md)).
- **The levels** are the PC game's, all 98, and the arenas' records decode completely (`tools/ua_levels.py`).
- **Pictures, sounds, films and models** are read and compared with the PC game's (`tools/ua_assets.py`; [formats.md](formats.md#pictures)). What only the PlayStation has is in [new-on-psx.md](new-on-psx.md).
- **Five recorded runs** with their logs (`data/runs.json`, `tools/check_runs.py`).
- **The PC version** of all this is in [OpenNeoUA-CTF](https://github.com/CodaLilitari/OpenNeoUA-CTF).
- **Hidden Palace**, the prototype wiki, has the findings on its pages about the thirteen builds, most of them on [the one for 14 May](https://hiddenpalace.org/Urban_Assault_(May_14,_1999_prototype)). When something turns out wrong here, correct it there too.

The research began with Coda's, in [OpenNeoUA-CTF/docs/psx-prototypes](https://github.com/CodaLilitari/OpenNeoUA-CTF/tree/main/docs/psx-prototypes). It has the inventory of the discs, the first run of the mode and a list of open questions; [ctf.md](ctf.md) answers most of them.

## How it was found out

The program was read with a decompiler, build by build, and functions were matched between builds by their instructions with the addresses masked. That gave the addresses in [data/symbols.tsv](../data/symbols.tsv). None of that output is here (see the rules). Then the builds were made to run, and what had been read was tried in the running game.

Three faults of psyq-recomp turned up on the way and are fixed there: an overlay's switch tables that lie in the main program, a function hidden behind a call that never returns, and calls into what a smaller overlay left of a larger one.

## Traps

- `OVER1` and `OVER2` share an address. An address without its overlay means nothing.
- The menu overlay is smaller than the game's. In `jun07` the menu calls a function at the end of the game's overlay, which is still in memory.
- `may07` sets the mode back to the campaign before the level loads. If it is switched on too early, the level is looked for in a place that the disc does not have. `src/ua_game.c` does it when the level's records are read.
- Unit numbers are used again. A number means the same unit only as long as that unit lives.
- A Host Station gets energy every frame. To destroy one from outside, set its energy below zero, not to a small number.
- The build stamps in `build/<name>/recompiled.txt` watch the toolkit's Python files. A change of its C files is seen by the compiler step.

## What to do next

1. **Library glue for `may14`**, following OpenMKSF's `src/lib*_glue.c`, so that the models of the devices can be switched off one by one ([roadmap.md](roadmap.md)).
2. **Play it in a window.** The player builds on Linux and, with MinGW-w64, for Windows, and shows the menus on both (Linux on a virtual screen, Windows under Wine 11). Nobody has played it with a controller, listened to it or tried it on a real Windows PC.
3. **`mar11`.** Its stop looks like the game's own fault: a pointer at `80033918` becomes `160`, an offset nobody has turned into an address. Whether a console survives this depends on what the BIOS keeps down there.
4. **The campaign.** Its maps are the PC's. Whether its enemies, squads and upgrades are too is not known: compare the records with the PC files' blocks. The table that says where each level is in `LDF.BIN` is still to be found.
