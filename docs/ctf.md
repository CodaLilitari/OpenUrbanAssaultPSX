# Capture the Flag

**Was it ever really in the game? Yes.** The build of 14 May 1999 has a complete mode: flags on the map, vehicles that steal them, points, an end, and computer opponents that play for the flag. It stayed until the last known build of 15 June 1999. The two weeks before that show how it was made.

The rules below can be played on a PC today: [OpenNeoUA-CTF](https://github.com/CodaLilitari/OpenNeoUA-CTF) has them, written anew for the PC engine ([its page about them](https://github.com/CodaLilitari/OpenNeoUA-CTF/blob/main/docs/psx-ctf.md)).

## The rules

How each one is known: **seen** means it happened in the running build of 14 May. **Helped** means something was changed first, and the note says what. **Read** means it is in the program and nobody has watched it. `tools/witness.py` repeats everything that was seen, on your own disc ([below](#see-it-yourself)).

| Rule | | Where (`may14:`) |
|---|---|---|
| Every Host Station has a flag. Its home is the sector the Host Station starts in | seen | `800c6954`, `800e5f5c` |
| There are four places for flags, so four factions at most | read | `80037990` |
| A shot that hits the ground of the home sector takes the flag. The unit that fired it is the carrier | seen | `80100a58` |
| The shooter must still be alive when the shot lands | helped: the shooter was made a wreck | |
| Nobody takes the flag of their own faction | helped: the shooter was put on the flag's side | |
| While the flag is at home, shots do not damage that sector, whoever fired them | seen | |
| With the flag away they do | helped: the flag was given to somebody else | |
| Any unit can carry a flag, a Host Station's gun as well. Such a gun scores at once | helped: a flag was given to a gun | `800e5b44` |
| A carrier in the sector of its own Host Station scores a point, and the flag is home again | helped: the carrier's energy was kept up on its way | `800e5b44` |
| That is the sector the Host Station is in now. There is no fixed base | the same run: it had moved on from its start | |
| The carrier's own flag may be away | helped: that flag was given away | |
| A destroyed carrier loses the flag once its wreck is on the ground. The flag is home at once. It never lies about, and there is no timer | seen | `80100a58`, state 4 |
| The tenth point ends the match | helped: the score was set to nine | `800e5b44` |
| Nothing counts after the end | the same run | |
| The match also ends when fewer than two factions have a Host Station | helped: the player's lost all its energy | `800e4fa4` |
| The flag of a destroyed faction stays, and can still be taken | read | |
| Destroyed units give no points in this mode | read | `800be4b4` |

Two consequences that look like oversights. A carrier that is shot down but still falling has the flag until it hits the ground, and nothing in `800e5b44` asks whether it is alive, so it would still score if it came down in the right sector. And the player who loses reads "You Are Victorious" at the end, like the winner (seen).

## The opponents

All of this is read from the program, apart from what the last paragraph says.

- **Where to go.** The AI gives every sector a value: 200 for the one it is in, less with the distance, some more for buildings and power stations. The home of an enemy flag gets **1000 on top** (`800e60e0`). It skips sectors it owns already, so an AI that has conquered the sector does not go for that flag again.
- **The thief.** While its own flag is away, a Host Station looks at no other target than the carrier, wherever that is (`800e262c`).
- **The way home.** An AI unit that took a flag drops its orders and flies home (`80100a58`). After the capture its squad is free again (`800e5b44`).
- **No repairs.** In this mode damaged squads do not turn back.

Seen in the recorded run: a Ghorkov squad flies to the player's flag, takes it with a shot in frame 24175, heads for home and is shot down 205 frames later.

## How it grew

| Build | |
|---|---|
| `dec18`, `feb17` | "Capture the Flag" can be chosen in the menu, and leads to the map of the campaign (seen: `dec18`, frame 1900 with Start at 900, Cross at 1100, Down at 1500 and 1570, Cross at 1640). In the game there is no trace of it |
| `mar11`, `mar12`, `mar31` | The menu goes on to a setup screen with a map, its opponents, its size and how hard it is. The maps are called `MAP_ONE` to `MAP_FOUR`, but the first one reads "MAP ONEMAP TWOMAP", and its opponents are all five other factions, the Sulgogars and the Black Sect among them. Starting the match leads to the briefing of the campaign mission Drak (seen in all three: frames 5400 and 7600 with Start at 3500, Cross at 4500 and 4750, Down at 5050 and 5110, Cross at 5200, 5500 and 5800, Start at 6400 and 6800). In the game there is still nothing |
| `may07` | The rules are there, and with them the programmers' own messages, which no other build has: `Race %i has flag %i`, `Attack flag carrier`, `Flag captured`, `User has flag`, `Other has flag %i, %i`, `Removing flag`. But the mode is set back to the campaign on the way into the level, so nobody can play it. The points are counted, but no score is on the screen, and a tenth point ends nothing |
| `may14` | Playable from the menu, with the sixteen maps, scores on the screen and an end. Whatever arena you choose, the first one is loaded (`80060ba0` asks `800c8b78` for number 0) |
| `may18`, `may20`, `may27`, `jun07`, `jun07a` | The same |
| `jun15` | Every arena loads its own map, and the map screen shows the flags' homes (`800eb9f4`) |

With the mode switched on again on the way in, `may07` plays: a flag is taken in frame 22018 and is home again in frame 24941 (`runs/may07-ctf.txt`, [config/may07.json](../config/may07.json)).

## Deathmatch

The other arena mode has the same setup screen and the same maps.

- A point for every enemy unit destroyed by a shot (`may14:800be4b4`; seen). Ramming (`800c0a84`) and an explosion next to the player (`800f7900`) count for the player only (read).
- There is no limit: in [runs/may14-deathmatch.txt](../runs/may14-deathmatch.txt) the player's Host Station has eleven points in frame 24165, and the match goes on (seen). It ends when fewer than two factions have a Host Station (read; it is the rule that was seen in Capture the Flag).

On the PC a network match shows scores as well, but they are a sum of many things: conquered sectors, destroyed units, power stations and upgrades, each worth something else. The prototype keeps such a sum too (`may14:80083e70`), and does not show it here.

## The arenas

There are sixteen, and all of them are multiplayer maps of the PC game: terrain, heights, buildings, the owners of the sectors and the places of the Host Stations are the same. The table is [data/arenas.tsv](../data/arenas.tsv). The other 38 multiplayer maps are on the disc as well, and no menu leads to them ([levels](formats.md#every-level-of-the-pc-game)).

The player always has the Resistance, and everybody else is the computer. The setup screen shows each map's opponents, its size and how hard it is; none of that can be changed there. Nobody can join in: the game collects the buttons of a second controller in every frame (`may14:80066f10`), and nothing ever looks at them.

## See it yourself

```sh
python -B tools/witness.py --disc disc.cue --pictures ../ua-work/pictures
```

This needs the disc of 14 May. It plays [runs/may14-ctf.txt](../runs/may14-ctf.txt) from power-on to the frame before the first flag is taken, then asks one question after the other, each time from a snapshot. It changes one thing in the game's memory, lets it run, and prints what was changed and what happened. It takes about five minutes.

To watch the state of a match while it runs, `--option watch=FILE` writes every change of it to a file, and `--option thief=safe` makes carriers indestructible ([docs/running.md](running.md)).

## Still open

- Nobody has played a match to the end by hand, with a flag stolen by the player.
- The build of 15 June was not run: it checks a memory card first ([docs/builds.md](builds.md#the-memory-card-of-105)). What is said about it is read.
- What a unit's kind has to do with taking a flag was not looked at beyond "it fired the shot". Bombs dropped by aircraft are shots too.
