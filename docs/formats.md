# File formats

What was needed for the arenas, so far. Offsets are hexadecimal, numbers are little-endian. `tools/ua_levels.py` reads all of it from your own disc.

## Levels: `LDF/LDF.BIN`

One file holds every level, each at the start of a CD sector (a multiple of `800`). The program knows where: the table of the sixteen arenas is at `may14:80117494` and `jun15:8011ac88`, eight bytes each, first the offset divided by `800`, then the size in bytes. The game gets a level through `may14:800c8b78` and its records through `may14:800c8770`. Where the table of the other levels is has not been looked up.

| Offset | |
|---|---|
| `0` | terrain set, 1 to 6: which `SETS/SET*.BIN`, `LDF/SET*.BIN` and `GFX/SET*GFX.BIN` it uses |
| `1` | sky |
| `2` to `9` | not looked at |
| `a`, `b` | width and height in sectors |
| `c` | four maps, a byte for each sector, row by row: terrain, owner, height, building |
| after that | records, to the end |

They are the PC level file's `typ_map`, `own_map`, `hgt_map` and `blg_map`, in that order.

A sector is 1200 units wide in the file and 2400 in the running game. `x` counts to the right and `z` downwards from 0 to negative numbers, so the sector of a record is `x / 1200` and `-z / 1200`. Inside the game a sector's number is its row times the map's width, plus its column.

### Records

A record starts with its kind. The game skips a byte that is none of these. A list is a count and that many entries, `ff` for none.

| Kind | Holds | In the PC file |
|---|---|---|
| 1 Host Station | owner, vehicle, then in four bytes each x, y, z, energy, reload, viewing angle; a byte; `ff`, or something else and sixteen numbers for its AI | `begin_robo` |
| 2 beam gate | sector x and y, building closed, building open, two levels it leads to (`ff` for none), a byte, a list of key sectors (x, y) | `begin_gate` |
| 3 squad | owner, vehicle, number of units, x and z in four bytes each, two bytes | `begin_squad` |
| 4 Stoudson Bomb | sector x and y, building idle, active, set off; type; countdown in milliseconds in four bytes; a list of key sectors | `begin_item` |
| 5 change of a vehicle | vehicle, two bytes, then pairs of what and how much up to `ff`. Kinds 3 and 14 have four bytes, the others one | `modify_vehicle` |
| 6 change of a weapon | weapon, then pairs up to `ff`, four bytes each | `modify_weapon` |
| 7 what a faction can build | owner, a list of vehicles, a list of buildings | `begin_enable` |
| 8 tech upgrade | sector x and y, building, a byte, and either `00` with a type, an optional change of a vehicle and a counted list of changes of weapons, or anything else with a vehicle and a building for each of four factions | `begin_gem` |

The sixteen AI numbers are eight pairs of a budget and a delay, for the same eight things and in the same order as in a PC file: `con`, `def`, `rec`, `rob`, `pow`, `rad`, `saf`, `cpl`.

The player's Host Station starts with a quarter of the energy its record gives, or with a fixed minimum if that is more (`may14:800c6954`).

### Every level of the PC game

`tools/ua_levels.py compare` looks at every CD sector of the file that could be the start of a level and searches the PC game's level files for one with the same maps:

```sh
python -B tools/ua_levels.py compare disc.cue "C:/Games/Urban Assault/LEVELS"
```

From `mar11` on it finds all 98, and all four maps of each are the same in every sector. `dec18` and `feb17` have the 44 levels for one player. Nothing in the file is left over that could be another level. The records after the maps were compared for the Host Stations of the sixteen arenas only, which stand where the PC game has them.

## Flags in memory

Four entries of eight bytes at `may14:80037990` ([data/symbols.tsv](../data/symbols.tsv) has the other builds): the home sector's number in four bytes, the carrier's unit number in two (`ffff` for nobody), the owner in one (0 for an unused entry). A unit has `27c` bytes until May and `280` in June.

## Pictures

`tools/ua_assets.py pictures` turns both kinds into PNG files.

**256 colors** (`.RAW`, and inside `MERGE/*.DAT`, `JOIN/*.DAT` and `BRIEF1/MAPS.BIN`). The header begins with `mhwanh`. Width, height and the number of colors are at `8`, `a` and `c`, two bytes each with the high byte first. The colors are at `20`, three bytes each, and the pixels at `320`, a byte each. Full screens are 512 by 240 points for a 4:3 picture, and 512 by 256 in the copies for European televisions (`*PAL.RAW`).

**16 colors** (`.GFX`). Eight empty bytes, sixteen colors of two bytes in the console's own format, and from `28` on the pixels, two in a byte, the left one in the low half. The file does not say how wide it is: 128 points if it is `2028` bytes long, otherwise 256. `BOSS.GFX` and `RECON5A.GFX` fit neither.

## Sounds: `BANKS/*.BNK`

`BANK`, the number of sounds in four bytes, then 16 bytes for each: the name, padded to eight, where it starts and how long it is. Places count from the end of this list. The sounds are the console's ADPCM without a header of their own. All of them run at 8000 samples a second: that is where they match the PC game's recordings. `tools/ua_assets.py sounds` makes WAV files.

Music is ordinary CD audio, track 2 and, since `may14`, tracks 2 to 6.

## Models: `UNITMODL/UNIT.BIN` and `.PW3`

`UNIT.BIN` has one model after the other, each at the start of a CD sector; a `.PW3` is a single one. `tools/ua_assets.py models` writes them as OBJ files, without textures.

| Offset | |
|---|---|
| `0` | 3 |
| `38`, `3c` | number of points and of faces, four bytes each |
| `40`, `44` | where the points and the faces start |
| `50` | the points: x, y and z in four bytes each, the lower two of them behind the point. Z is up |
| after that | the faces, `1a` bytes each: four bytes not looked at, four point numbers of two bytes (for a triangle the last one is the third again, or none), four pairs of texture coordinates, the texture in two bytes, four bytes not looked at |

The oldest build has a file for each model, `.PSW`, and `.PV2` and `.PSV` exist too. Those were not read.

## Films: `STR/*.STR`

Sony's usual format, 320 by 160 points, 15 pictures a second, with stereo sound. ffmpeg plays them if they are copied from the disc with whole sectors of 2352 bytes.

## Not looked at yet

`TEST_ART` and `SETS` (terrain), `MISSBRF1` and `MISSBRF2` apart from their pictures (briefings), `LDF/SCRIPTS.BIN`, and what else `MERGE` and `JOIN` contain.
