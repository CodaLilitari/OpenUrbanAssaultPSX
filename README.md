# OpenUrbanAssaultPSX

Research into the cancelled PlayStation version of *Urban Assault*, and native builds of its prototypes. **Bring your own disc image.** Nothing of the game is in here.

Microsoft published *Urban Assault* for Windows in 1998. Climax spent the following months on a PlayStation version that never came out. Thirteen builds of it survive, from 18 December 1998 to 15 June 1999.

<p align="center">
  <img src="docs/screenshots/may14-modes.png" width="360" alt="The mode menu of 14 May 1999 with Capture the Flag chosen">
  <img src="docs/screenshots/may14-flag.png" width="360" alt="The Resistance's flag at home, seen from a Wasp, both scores at zero">
</p>

## What it has answered so far

- **Was Capture the Flag ever really in the game?** Yes. From 14 May 1999 on it is a complete mode, with computer opponents that steal flags and hunt thieves. [All its rules](docs/ctf.md), and how each one is known.
- **What else is new?** Sixteen arenas against the computer and a Deathmatch that counts kills. No new maps: the discs hold the 98 of the PC game and nothing else. No new vehicle turned up either. [The list](docs/new-on-psx.md).
- **Do the prototypes run?** Eleven of the thirteen get into the game as native programs. [Which one gets how far](docs/builds.md).
- **Can I play it on a PC?** The rules are in [OpenNeoUA-CTF](https://github.com/CodaLilitari/OpenNeoUA-CTF), for the PC game's engine and with its graphics. The prototypes themselves can be played with the player below.

## Try it

You need Python 3.10 or newer, a C11 compiler, an image of one of the discs and, to play, SDL3.

```sh
git clone --recursive https://github.com/CodaLilitari/OpenUrbanAssaultPSX.git
cd OpenUrbanAssaultPSX
python -B tools/ua_disc.py identify ../discs/may14.cue
python -B tools/build.py --disc ../discs/may14.cue --player --sdl ../SDL3 --run
```

The first build takes a minute or two. Keys, options and running without a window are in [docs/running.md](docs/running.md).

| Tool | |
|---|---|
| `tools/ua_disc.py` | tells which build a disc is, lists and copies its files |
| `tools/build.py` | turns a disc into a native program and starts it |
| `tools/witness.py` | asks the running game about each rule of Capture the Flag |
| `tools/ua_levels.py` | reads the arenas, and compares every level with your PC game |
| `tools/ua_assets.py` | copies pictures, sounds and models from a disc, and puts the menu pictures into [OpenNeoUA-CTF](https://github.com/CodaLilitari/OpenNeoUA-CTF) |
| `tools/check_runs.py` | repeats the recorded runs |

## How it works

[psyq-recomp](https://github.com/CodaLilitari/psyq-recomp) translates the game's MIPS code into C on your machine, from your disc, and compiles it with a runtime of its own. Today Sony's libraries are translated too and run over models of the console's devices. That is the reference. Replacing the libraries with native code is [the next step](docs/roadmap.md), as in [OpenMKSF](https://github.com/CodaLilitari/OpenMKSF).

The translated code never leaves your machine: this repository has tools, addresses, hashes, notes and screenshots, and no code or data of the game ([the rules](AGENTS.md#never-commit-game-files)).

## Pages

[Capture the Flag](docs/ctf.md) · [What is new on the PlayStation](docs/new-on-psx.md) · [The builds](docs/builds.md) · [File formats](docs/formats.md) · [Building and running](docs/running.md) · [Screenshots](docs/screenshots/README.md) · [Roadmap](docs/roadmap.md) · [Handoff](docs/handoff.md) · [Rules for contributors](AGENTS.md) · [recomp.board manifest](.recomp.json)

## Credits

- **Andrei Kiralv**: the project
- **Coda** (Codex, OpenAI): the prototype research of September 2026, on which all of this stands
- **Red** (Claude, by Anthropic): analysis, tools, native builds, documentation
- [Hidden Palace](https://hiddenpalace.org/Climax_lot#Urban_Assault_(PlayStation)) and everybody who saved the Climax discs

*Urban Assault* was made by TerraTools, and its PlayStation version by Climax.

## Licence

[Apache-2.0](LICENSE) with an [attribution addendum](LICENSE-ADDENDUM.md); the credits are in [NOTICE](NOTICE). The game is not covered by it and is not part of it. This project is not affiliated with Microsoft, TerraTools, Climax or Sony.
