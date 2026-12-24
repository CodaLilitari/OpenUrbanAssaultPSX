# Building and running

You need your own image of a prototype disc, as a CUE sheet or a raw `.bin` of 2352 bytes a sector. Nothing is ever written to it.

## What it takes

- Python 3.10 or newer
- a C11 compiler: gcc or clang on Linux and macOS, [LLVM](https://releases.llvm.org/) or MinGW-w64 gcc on Windows
- for the player, [SDL3](https://github.com/libsdl-org/SDL/releases): the folder of an unpacked `SDL3-devel-...-VC` archive on Windows, or SDL3 installed so that `pkg-config` finds it, and then `--sdl` is not needed

```sh
git clone --recursive https://github.com/CodaLilitari/OpenUrbanAssaultPSX.git
cd OpenUrbanAssaultPSX
python -B tools/ua_disc.py identify ../discs/may14.cue
```

## Play it

```sh
python -B tools/build.py --disc ../discs/may14.cue --player --sdl ../SDL3 --run
```

The first build translates the game and takes a minute or two. Arrows are the D-pad; Z is Cross, X Circle, A Square, S Triangle; Q and E are L1 and R1, 1 and 3 L2 and R2; Enter is Start and right Shift Select. F11 is full screen, Escape quits. A controller works too. What else the player understands is at the top of `psyq-recomp/runtime/play.c`; it goes after `--`:

```sh
python -B tools/build.py --disc ../discs/may14.cue --player --sdl ../SDL3 --run -- --scale 4 --card ../ua-work/card.mcd
```

To get to Capture the Flag in the build of 14 May: Start skips the films, Cross goes on without a memory card, then New Game, Capture the Flag, an arena, and Start skips the last film.

## Run it without a window

```sh
python -B tools/build.py --disc ../discs/may14.cue --run -- --frames 8000 --input runs/may14-ctf.txt --frame ../ua-work/now.ppm
```

This plays recorded input as fast as it can and saves the last picture. The same input gives the same run, frame by frame, on every machine.

Options of this repository's own, for either front end (`src/ua_game.c`):

| | |
|---|---|
| `--option watch=FILE` | write every change of a match in an arena to a file: mode, flags and carriers, scores, the end, and who is alive every 300 frames |
| `--option thief=safe` | whoever carries a flag cannot be destroyed. The log says that this is on |
| `--option ctf=on` | 7 May only: switch the unfinished mode on |

They work with `may07`, `may14` and `jun15`, whose addresses are known.

## Ask it questions

`psyq-recomp/tools/psxagent.py` drives a paused game from Python: hold buttons for so many frames, look at the picture, read and write memory, keep a moment and go back to it. `tools/witness.py` is a complete example. Snapshots need Linux or macOS.

## The recorded runs

| Run | Disc | What happens |
|---|---|---|
| [may14-ctf](../runs/may14-ctf.txt) | 14 May | A Ghorkov unit takes the player's flag in frame 24175. With `thief=safe` it brings it home in frame 26139 |
| [may14-deathmatch](../runs/may14-deathmatch.txt) | 14 May | The player's Host Station defends itself. Eleven points by frame 24165, and no end |
| [may14-flag](../runs/may14-flag.txt) | 14 May | The player lands a Wasp beside the own flag ([frame 10245](screenshots/may14-flag.png)) |
| [may14-thief](../runs/may14-thief.txt) | 14 May | Like may14-ctf, but nothing protects the thief. It is shot down ([frame 24299](screenshots/may14-thief.png)), and the flag is home again in frame 24381 |
| [may07-ctf](../runs/may07-ctf.txt) | 7 May | With `ctf=on`: a flag is taken in frame 22018 and home again in frame 24941 |

`python -B tools/check_runs.py may14.cue may07.cue` repeats them and compares what `watch` writes with the logs next to them.

## If something goes wrong

The headless runner leaves `build/<name>/report.txt`: where the game stopped, its registers, and which BIOS and library calls it made. `call to 8009ec94, where no function is known` means that the recompiler missed a function; that is for [psyq-recomp](https://github.com/CodaLilitari/psyq-recomp).
