# The builds

*Urban Assault* came out for Windows in 1998. Climax worked on a PlayStation version that was never released. Hidden Palace preserves its discs in the [Climax lot](https://hiddenpalace.org/Climax_lot#Urban_Assault_(PlayStation)). In September 2026 Coda compared 44 disc images and found 13 different sets of files. Her [inventory and its method](https://github.com/CodaLilitari/OpenNeoUA-CTF/blob/main/docs/psx-prototypes/PUBLIC_EVIDENCE.md#e1-build-inventory) are the base of [data/discs.tsv](../data/discs.tsv), which says for every disc which build it holds.

[data/builds.json](../data/builds.json) has the hashes and load addresses of each build. `python -B tools/ua_disc.py identify disc.cue` tells which one a disc is.

| Name | Date | Label on the disc | Discs | Files | How far the native build was taken |
|---|---|---|---:|---:|---|
| `dec18` | 1998-12-18 | none | 1 | 131 | Into the first mission |
| `feb17` | 1999-02-17 | Milestone 6.5 | 2 | 222 | Into the first mission |
| `mar11` | 1999-03-11 | Test Build | 1 | 241 | Menus and films. It stops while loading the first mission: the game follows a pointer it never set right (`800bcef8`). The build of the next day does not |
| `mar12` | 1999-03-12 | Milestone 7 | 2 | 241 | Into the first mission |
| `mar31` | 1999-03-31 | Milestone 8 | 3 | 161 | Into the first mission |
| `may07` | 1999-05-07 | Pre-Alpha | 4 | 171 | A match of Capture the Flag, with the mode switched on again |
| `may14` | 1999-05-14 | none | 6 | 174 | Matches of both arena modes; every rule of Capture the Flag |
| `may18` | 1999-05-18 | 1.01 Alpha Update 1 | 2 | 175 | A match of Capture the Flag |
| `may20` | 1999-05-20 | 1.02 | 5 | 175 | A match of Capture the Flag |
| `may27` | 1999-05-27 | 1.03 | 6 | 163 | A match of Capture the Flag |
| `jun07` | 1999-06-07 | 1.04 | 5 | 171 | A match of Capture the Flag |
| `jun07a` | 1999-06-07 | 1.04A | 1 | 171 | A match of Capture the Flag |
| `jun15` | 1999-06-15 | 1.05 | 6 | 172 | Up to its [check of the memory card](#the-memory-card-of-105) |

## What is in them

Every build has a boot program (`PSX.EXE`, from 7 June on `SCES_019.63`) and two overlays that take turns at one address: `OVER1` is the game, `OVER2` the menus. `.TXT` is the overlay's code and `.DAT` its data; neither is text. The programs use Sony's PSY-Q libraries (`sys.c` 1.140 of January 1998) and keep a few names of source files: `MENU.C`, `makemenu.c`, `BUTTONS.C`, `MEMCARD.C`, `brief.c`, `app_init.c`.

What came when, by the words and files a build has:

| | First in |
|---|---|
| Menu with Campaign, Deathmatch and Capture the Flag; loading, saving and autosave; controller set-ups, vibration and calibration | `dec18` |
| Five languages to choose from; mission briefings; the adviser ("ANALYSIS RESULT"); pause menu with music and effects volume | `feb17` |
| Films: an opening, six that run before missions and matches, an ending; setup screen for the arenas; the bomb's countdown on the screen | `mar11` |
| Rules of Capture the Flag | `may07` |
| Climax's logo; the sixteen arenas; scores on the screen; "You Are Victorious"; "Insert Pad" | `may14` |
| European product code `SCES_019.63` | `jun07` |
| Arenas load their own maps; flags on the map screen; the check of the memory card | `jun15` |

What the modes do in each build is on [the page about Capture the Flag](ctf.md#how-it-grew).

## The memory card of 1.05

The last build starts with a check of its own: it reads a memory card, and stays on a blue screen unless it finds certain data there. Coda [found this out](https://github.com/CodaLilitari/OpenNeoUA-CTF/blob/main/docs/psx-prototypes/PUBLIC_EVIDENCE.md#e5-june-startup-investigation) in August 2026. It was most likely meant for the testers' own cards (a guess).

This repository says that the check is there and leaves it at that. `jun15` builds and runs up to the blue screen. What the documentation says about it was read from its program and its files.
