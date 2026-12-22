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

## Not looked at yet

`UNITMODL` and `TEST_ART` (models), `SETS` (terrain), `GFX`, `MENU` and `SCREENS` (pictures), `BANKS` (sound), `STR` (films, Sony's usual format), `MISSBRF1` and `MISSBRF2` (briefings), `LDF/SCRIPTS.BIN`, `MERGE` and `JOIN` (containers).
