# What is new on the PlayStation

Compared with the PC game of 1998. Addresses are of the build of 14 May 1999 unless they name another; what came when is on [the page about the builds](builds.md#what-is-in-them).

## New to play

- **[Capture the Flag](ctf.md).** A whole mode with its own rules, and computer opponents that play for the flag.
- **Arenas against the computer.** Sixteen of the PC's 54 multiplayer maps, for one person against one to three factions. On the PC these maps are for people only, and nothing on them says how a computer should play. Here every Host Station but the player's has its AI settings in the map (record 1 in [formats.md](formats.md#records)).
- **Deathmatch that counts kills.** Every destroyed unit is a point, and the points are on the screen during the match (`800be4b4`, `80114718`). A network match on the PC shows scores too, but adds up sectors, units, power stations and upgrades in them.

All three are now in [OpenNeoUA-CTF](https://github.com/CodaLilitari/OpenNeoUA-CTF).

## Made for the console

- **The cockpit.** The PC's windows are gone. There is one picture with a dial at the left for creating units and giving orders, displays along the bottom, bars for energy and damage, and marks that point to what is outside the view. The dial and the displays are there from the first build. A column at the left edge disappears in March.
- **Controllers.** Eight button layouts to choose from (since `mar11`), vibration (`800baa18` is what is sent to the motors), and a calibration for analogue sticks, manual or automatic.
- **Memory card.** Load, save, autosave and format, with a warning when there is no card.
- **Five languages** at the start: English, Italian, Spanish, German, French.
- **Menu pictures.** Eight rendered scenes that the PC game does not have: four in the builds up to March, four new ones from May on (`SCREENS/BDROP1.RAW` to `BDROP4.RAW`, later inside `MERGE/GAME.DAT` and `JOIN/FE.DAT`). [OpenNeoUA-CTF](https://github.com/CodaLilitari/OpenNeoUA-CTF) can show them: `tools/ua_assets.py menus` takes them from your own discs.
- **A flag** on a pole, nine faces, for Capture the Flag. It is in `UNIT.BIN` since `may14`, the first build in which the mode can be played.
- **The alarm.** Of 59 sound effects one is new: a rising siren of half a second, where the PC beeps (`ALARM`).
- **Logos.** Psygnosis and Climax have a film each. The first one reads "Psygnosis presents", so Psygnosis was going to publish the game. The opening still shows the PC game's logos, Microsoft and TerraTools.
- **Loading** shows "Host Station Systems Initialising" and three rising bars. Before March it was a turning CD.

## The same as on the PC

- **Units.** `LISTS/VEHICLE.TXT` has 53 names. Fifty of them are in the PC game's own texts, and the other three are spellings of Host Stations and of the 5PO. Their models are the PC's as well. Of the 89 different ones in `jun15`, 45 have at least four fifths of their points at the same places as a model of the PC game, most of them moved as a whole, and 17 more at least half of them: tanks and jets were reworked more. Weapons and effects are new shapes for old things. The build of June has the Resistance's Host Station a second time with a finer underside (`V56B.PW3`).
- **Maps.** From March on the discs hold all 98 levels of the PC game, 44 for one player and 54 for several, each the same in every sector, and no other level ([how this was compared](formats.md#every-level-of-the-pc-game)). The two builds before that have the 44. The campaign's map names 42 missions, three of them for training; the other two are most likely the PC's `demo` and `DEBUG`.
- **Music.** The PC game's five tracks. Until 7 May there is only the first.
- **Voices.** 62 lines each in English, French and German, and 31 more in `UABANKV1.BNK`. They are the PC's recordings, cut shorter and most of them sped up without changing the pitch. A few are put together from two recordings, and one German line is still the English one.
- **Films.** The opening, the five films about the other factions, winning and losing are the PC's. A sixth film, `INT6DONE.STR`, is the first 26 seconds of the one about the Mykonians.
- **Factions, sectors, power stations, key sectors, beam gates, tech upgrades and the Stoudson Bomb** with its countdown. The level format holds the same things as the PC's ([formats.md](formats.md)).

Music, voices, effects and films were compared by their sound and their pictures, models by their points.

## Left over from another game

`BANKS/GAMESND.BNK` is on every disc. Its 29 sounds are those of a racing game, with names like `CARSTART`, `SKID1`, `CONES`, `CHECK`, `START` and `RUSH`. Together with the [borrowed product codes](builds.md#borrowed-product-codes) it is most likely from *San Francisco Rush*. `dec18` still uses it: the bank is loaded with the first mission (seen: its list is at `dec18:80046138` in frame 2101), and the build has no other effects. Later programs do not name it any more.

## Not there

- **Playing against people.** The buttons of a second controller are collected in every frame (`80066f10`), and nothing uses them.
- **All of the translation.** The menus are in five languages, with placeholders in places ([Coda's evidence E2](https://github.com/CodaLilitari/OpenNeoUA-CTF/blob/main/docs/psx-prototypes/PUBLIC_EVIDENCE.md#e2-interface-assets-and-modes)). The texts of the game itself exist in English and French only, and the French file is half English (`OVERENG.DAT`, `OVERFRE.DAT` in `jun15`).
