#!/usr/bin/env python3
"""Turn a prototype disc into a native program, and run it.

    python -B tools/build.py --disc disc.bin                                a runner without a window
    python -B tools/build.py --disc disc.bin --run -- --frames 8000 --input runs/may14-ctf.txt --frame now.ppm
    python -B tools/build.py --disc disc.bin --player --sdl ../SDL3 --run   the same in a window, to play

All it needs is the disc image. It

1. recognises the build (data/builds.json) and takes the boot program and the two overlays from the disc;
2. translates their MIPS code into C with psyq-recomp. The C is derived from the game, so it stays under
   build/, which is never committed;
3. compiles that with psyq-recomp's runtime and this repository's src/ua_game.c into build/<id>/;
4. with --run, starts the result. Everything after -- goes to it: psyq-recomp's runtime/headless.c and
   runtime/play.c say what they understand, src/ua_game.c what --option adds.

Needs Python 3.10 or newer, a C11 compiler (gcc or clang; $CC or --cc names one) and, for --player, SDL3:
the folder of an unpacked SDL3-devel archive on Windows, or an installed SDL3 that pkg-config finds.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ua_disc  # noqa: E402

ROOT = ua_disc.ROOT
WINDOWS = platform.system() == "Windows"
FRONT_ENDS = {"headless": ["headless.c"], "play": ["play.c", "gpu_hw.c", "png_io.c"]}
NOT_RUNTIME = {name for names in FRONT_ENDS.values() for name in names} | {"game_none.c"}


def find_compiler() -> str | None:
    """$CC, or the first of gcc and clang that can compile C11, or LLVM's usual place on Windows."""
    if os.environ.get("CC"):
        return os.environ["CC"]
    candidates = [shutil.which("gcc"), shutil.which("clang")] + ([r"C:\Program Files\LLVM\bin\clang.exe"] if WINDOWS else [])
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "probe.c"
        source.write_text("#include <stdint.h>\n_Static_assert(sizeof(uint32_t) == 4, \"\");\nint main(void) { return 0; }\n")
        for cc in candidates:
            if cc and Path(cc).exists() and not subprocess.run(
                    [cc, "-std=c11", "-c", str(source), "-o", str(source.with_suffix(".o"))], capture_output=True).returncode:
                return cc
    return None


def find_sdl(folder: str | None, cc: str) -> tuple[list[str], list[str], Path | None]:
    """How to compile and link with SDL3, and the DLL that has to lie next to the program on Windows."""
    if folder:
        sdl = Path(folder).resolve()
        if WINDOWS:
            libraries = sdl / "lib" / "x64"
            linked = ["-L", str(libraries), "-l:SDL3.dll"] if "gcc" in Path(cc).name else [str(libraries / "SDL3.lib")]
            return ["-I", str(sdl / "include")], linked, libraries / "SDL3.dll"
        libraries = next((sdl / name for name in ("lib", "lib64") if (sdl / name).is_dir()), sdl)
        return ["-I", str(sdl / "include")], ["-L", str(libraries), "-lSDL3", f"-Wl,-rpath,{libraries}"], None
    if shutil.which("pkg-config"):
        found = subprocess.run(["pkg-config", "--cflags", "--libs", "sdl3"], capture_output=True, text=True)
        if not found.returncode:
            flags = found.stdout.split()
            return [f for f in flags if f[:2] == "-I"], [f for f in flags if f[:2] != "-I"], None
    raise SystemExit("SDL3 not found: name its folder with --sdl, or install its development package")


def compile_one(cc: str, flags: list[str], source: Path, target: Path, newest_header: float) -> str:
    if target.exists() and target.stat().st_mtime >= max(source.stat().st_mtime, newest_header):
        return ""
    done = subprocess.run([cc, *flags, "-c", str(source), "-o", str(target)], capture_output=True, text=True)
    return f"{source.name}:\n{done.stderr}" if done.returncode or done.stderr.strip() and "-w" not in flags else ""


def recompile(build: dict, disc, program: bytes, folder: Path) -> None:
    """The game's code as C in folder/code, from the files of its disc in folder/game."""
    game, code = folder / "game", folder / "code"
    game.mkdir(parents=True, exist_ok=True)
    (game / build["boot"]["name"]).write_bytes(program)
    command = [sys.executable, "-B", str(ua_disc.toolkit() / "recomp" / "psxrecomp.py"),
               str(game / build["boot"]["name"]), "--out", str(code)]
    for name, overlay in build["overlays"].items():
        text = overlay["text"]["name"]
        (game / text).write_bytes(ua_disc.read(disc, text))
        command += ["--overlay", f"{name}={game / text}@0x{build['overlay_text']}"]
    config = ROOT / "config" / f"{build['id']}.json"
    if config.exists():
        command += ["--config", str(config)]
    stamp, wanted = folder / "recompiled.txt", json.dumps(command) + str(newest([
        *(ua_disc.toolkit() / "recomp").rglob("*.py"), *([config] if config.exists() else [])]))
    if stamp.exists() and stamp.read_text() == wanted and (code / "recomp_table.c").exists():
        return
    sys.stdout.flush()
    subprocess.run(command, check=True)
    stamp.write_text(wanted)


def newest(paths) -> float:
    return max((p.stat().st_mtime for p in paths), default=0.0)


def build_program(build: dict, disc, program: bytes, front_end: str, cc: str, sdl: str | None = None,
                  optimise: str = "-O1", jobs: int = os.cpu_count() or 2) -> Path:
    folder = ROOT / "build" / build["id"]
    recompile(build, disc, program, folder)
    runtime, code = ua_disc.toolkit() / "runtime", folder / "code"
    flags = ["-std=c11", "-fwrapv", "-fno-strict-aliasing", "-g", "-I", str(runtime), "-I", str(code)]
    flags += ["-D_CRT_SECURE_NO_WARNINGS"] if WINDOWS else []
    links, dll = (["-lws2_32"] if WINDOWS else ["-lm", "-rdynamic"] if platform.system() == "Linux" else ["-lm"]), None
    if front_end == "play":
        cflags, sdl_links, dll = find_sdl(sdl or os.environ.get("SDL3_DIR"), cc)
        flags, links = flags + cflags, sdl_links + links
    objects = folder / f"obj-{front_end}"
    objects.mkdir(exist_ok=True)
    work = [(source, f"game_{source.stem}.o", [optimise, "-w"]) for source in sorted(code.glob("*.c"))]
    work += [(source, f"rt_{source.stem}.o", ["-O2"]) for source in sorted(runtime.glob("*.c")) if source.name not in NOT_RUNTIME]
    work += [(runtime / name, f"rt_{Path(name).stem}.o", ["-O2"]) for name in FRONT_ENDS[front_end]]
    work += [(ROOT / "src" / "ua_game.c", "ua_game.o", ["-O2", "-Wall", "-Wextra", f"-DUA_{build['id'].upper()}"])]
    headers = newest([*runtime.glob("*.h"), *code.glob("*.h")])
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        said = [text for text in pool.map(lambda w: compile_one(cc, flags + w[2], w[0], objects / w[1], headers), work) if text]
    if said:
        print("\n".join(said), file=sys.stderr, flush=True)
    if any(not (objects / name).exists() for _, name, _ in work):
        raise SystemExit("it did not compile")
    binary = folder / (front_end + (".exe" if WINDOWS else ""))
    subprocess.run([cc, *(str(objects / name) for _, name, _ in work), "-o", str(binary), *links], check=True)
    if dll:
        shutil.copyfile(dll, folder / dll.name)
    return binary


def command_for(build: dict, binary: Path, disc_image: str) -> list[str]:
    """How to start a built program: with the boot program, its stack and the disc."""
    return [str(binary), str(binary.parent / "game" / build["boot"]["name"]),
            "--stack", "0x" + build["system_cnf"]["STACK"], "--disc", str(Path(disc_image).resolve())]


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    split = argv.index("--") if "--" in argv else len(argv)
    argv, extra = argv[:split], argv[split + 1:]
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--disc", required=True, help="your disc image: a raw .bin, or a .cue with one data track")
    parser.add_argument("--player", action="store_true", help="with a window, sound and controllers, through SDL3")
    parser.add_argument("--sdl", help="SDL3's folder (default: $SDL3_DIR, then pkg-config)")
    parser.add_argument("--cc", help="the C compiler (default: $CC, then gcc or clang)")
    parser.add_argument("--opt", default="-O1", help="how much to optimise the game's code (default: -O1)")
    parser.add_argument("--run", action="store_true", help="start it, with everything after -- as its options")
    args = parser.parse_args(argv)

    with ua_disc.open_disc(args.disc) as disc:
        build, name, program = ua_disc.identify(disc)
        if not build:
            raise SystemExit(f"{args.disc}: {name} is not the program of a known build (data/builds.json)")
        print(f"{build['id']}: {ua_disc.title(build)}", flush=True)
        cc = args.cc or find_compiler()
        if not cc:
            raise SystemExit("no C11 compiler found: install gcc or clang, or name one with --cc")
        binary = build_program(build, disc, program, "play" if args.player else "headless", cc, args.sdl, args.opt)
        print(f"built {binary.relative_to(ROOT)}", flush=True)
        image = str(disc.track.path) if hasattr(disc.track, "path") else args.disc
    if not args.run:
        return 0
    command = command_for(build, binary, image) + (["--title", f"Urban Assault, {ua_disc.title(build)}"] if args.player else []) + extra
    if not args.player and "--report" not in extra:
        command += ["--report", str(binary.parent / "report.txt")]
    code = subprocess.run(command).returncode
    # The runner's own codes for "the game stopped by itself": psyq-recomp's runtime/runtime.h.
    if 1 <= code <= 7 and (binary.parent / "report.txt").exists():
        print((binary.parent / "report.txt").read_text(errors="replace").splitlines()[0])
    return 0 if code in (0, 6) else code


if __name__ == "__main__":
    sys.exit(main())
