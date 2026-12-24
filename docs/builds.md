# The builds

*Urban Assault* came out for Windows in 1998. Climax worked on a PlayStation version that was never released. Hidden Palace preserves its discs in the [Climax lot](https://hiddenpalace.org/Climax_lot#Urban_Assault_(PlayStation)). In September 2026 Coda compared 44 disc images and found 13 different sets of files. Her [inventory and its method](https://github.com/CodaLilitari/OpenNeoUA-CTF/blob/main/docs/psx-prototypes/PUBLIC_EVIDENCE.md#e1-build-inventory) are the base of [data/discs.tsv](../data/discs.tsv), which says for every disc which build it holds.

[data/builds.json](../data/builds.json) has the hashes and load addresses of each build. `python -B tools/ua_disc.py identify disc.cue` tells which one a disc is.

| Name | Made | Label on the disc | Discs | Files | How far the native build was taken |
|---|---|---|---:|---:|---|
| `dec18` | 1998-12-18 15:50:53 | none | 1 | 131 | Into the first mission |
| `feb17` | 1999-02-17 14:12:24 | Milestone 6.5 | 2 | 222 | Into the first mission |
| `mar11` | 1999-03-11 15:43:46 | Test Build | 1 | 241 | Menus and films. It stops while loading the first mission: the game follows a pointer it never set right (`800bcef8`). The build of the next day does not |
| `mar12` | 1999-03-12 12:06:34 | Milestone 7 | 2 | 241 | Into the first mission |
| `mar31` | 1999-03-31 20:15:51 | Milestone 8 | 3 | 161 | Into the first mission |
| `may07` | 1999-05-07 15:40:43 | Pre-Alpha | 4 | 171 | A match of Capture the Flag, with the mode switched on again |
| `may14` | 1999-05-14 14:03:47 | none | 6 | 174 | Matches of both arena modes; every rule of Capture the Flag |
| `may18` | 1999-05-18 18:17:29 | 1.01 Alpha Update 1 | 2 | 175 | A match of Capture the Flag |
| `may20` | 1999-05-20 16:13:29 | 1.02 | 5 | 175 | A match of Capture the Flag |
| `may27` | 1999-05-27 15:27:30 | 1.03 | 6 | 163 | A match of Capture the Flag |
| `jun07` | 1999-06-07 14:00:23 | 1.04 | 5 | 171 | A match of Capture the Flag |
| `jun07a` | 1999-06-08 10:14:38 | 1.04A | 1 | 171 | A match of Capture the Flag |
| `jun15` | 1999-06-16 14:46:09 | 1.05 | 6 | 172 | Up to its [check of the memory card](#the-memory-card-of-105) |

"Made" is the time in the disc's volume descriptor (sector 16); every file on the disc has the same one. It was read from the disc without a letter of each date, and from disc C of 7 June for `jun07a`. Two of the discs are younger than the dates they are catalogued under: `jun07a` was made on 8 June and `jun15` on 16 June.

## What is in them

Every build has a boot program (`PSX.EXE`, from 7 June on `SCES_019.63`) and two overlays that take turns at one address: `OVER1` is the game, `OVER2` the menus. `.TXT` is the overlay's code and `.DAT` its data; neither is text. The programs use Sony's PSY-Q libraries (`sys.c` 1.140 of January 1998) and keep a few names of source files: `MENU.C`, `makemenu.c`, `BUTTONS.C`, `MEMCARD.C`, `brief.c`, `app_init.c`.

What came when, by the words and files a build has:

| | First in |
|---|---|
| Menu with Campaign, Deathmatch and Capture the Flag; pause menu with music and effects volume; loading, saving and autosave; controller set-ups, vibration and calibration | `dec18` |
| Five languages to choose from; mission briefings; the adviser ("ANALYSIS RESULT"); the first film (`LOSE160F.STR`) | `feb17` |
| Films: an opening, six that run before missions and matches, an ending; setup screen for the arenas; the bomb's countdown on the screen | `mar11` |
| Rules of Capture the Flag | `may07` |
| Climax's logo; the sixteen arenas; scores on the screen; "You Are Victorious"; "Insert Pad" | `may14` |
| European product code `SCES_019.63` | `jun07` |
| Arenas load their own maps; flags on the map screen; the check of the memory card | `jun15` |

What the modes do in each build is on [the page about Capture the Flag](ctf.md#how-it-grew).

### From build to build

Found by comparing the files of each build with those of the one before (by hash) and the texts in its programs.

| | Compared with the build before |
|---|---|
| `dec18` | Only the first terrain set has graphics (`GFX/SET1GFX.BIN`), and there is one track of music. The sound effects are [another game's](new-on-psx.md#left-over-from-another-game). Save games are titled "URBAN INSULT TEST SAVE" |
| `feb17` | 139 files new, 125 of them for the briefings. Save games are titled "URBAN ASSAULT TEST SAVE" from here on |
| `mar11` | The other five terrain sets, the multiplayer maps, nine films. The briefings lose their line breaks, so words run together ("Special ProjectsBOTTOM LINE") |
| `mar12` | Only the programs, their texts and the films differ. `SCRIPTS.BIN` moves to `LDF`, unchanged |
| `mar31` | The line breaks are right. Briefings name places and units on the map and show a model of them. The films take half the space, with the same pictures in the same size |
| `may07` | Four new menu pictures. The menu texts are in one file for each language (`LANGS`) |
| `may14` | Climax's logo (`CLIMLOGO.STR`), five tracks of music instead of one, the model of the flag |
| `may18` | A second picture for the debriefing (`DEBRIEF1.RAW`) |
| `may20` | 18 files differ: the programs, their texts, and the graphics of terrain and units |
| `may27` | Most models have fewer faces. The menus' graphics and texts are packed into `JOIN/FE.DAT`. `TEST1.STR` is a second version of Climax's logo that glows at the end; no other build has it |
| `jun07` | A product code of its own ([below](#borrowed-product-codes)) |
| `jun07a` | Only the programs and their texts differ, six files |
| `jun15` | A finer copy of the Resistance's Host Station (`V56B.PW3`), and messages for the programmers such as "GAME ERROR: F2 Barrel Overflow" |

### Borrowed product codes

Until `may27` the discs call themselves `SLUS_005.05` (application identifier in sector 16), and save games are named after `SLES-01208` (in `PSX.EXE`). Both codes belong to *San Francisco Rush: Extreme Racing*, which Climax had brought to the PlayStation the year before ([American version](https://psxdatacenter.com/games/U/S/SLUS-00505.html), [European version](https://psxdatacenter.com/games/P/S/SLES-01208.html)). From `jun07` on both are `SCES-01963`.

## The memory card of 1.05

The last build starts with a check of its own: it reads a memory card, and stays on a red screen unless it finds certain data there. The screen is blue only while it looks (read; `jun15:8007d3e0` sets the colour). Coda [found this out](https://github.com/CodaLilitari/OpenNeoUA-CTF/blob/main/docs/psx-prototypes/PUBLIC_EVIDENCE.md#e5-june-startup-investigation) in August 2026. It was most likely meant for the testers' own cards (a guess).

This repository says that the check is there and leaves it at that. `jun15` builds and runs up to that check. What the documentation says about it was read from its program and its files.
