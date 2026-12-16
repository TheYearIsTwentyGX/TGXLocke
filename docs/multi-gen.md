# Many generations and ROM hacks

TGXLocke started as a Gen 3 tracker. This document describes how it handles the other generations and ROM hacks.

- **Rules:** everything that differs between generations is one value, the game's `Mechanics`. Every rule reads it, so nothing assumes Gen 3.
- **Data:** the data contract is v2 (`docs/data-schema.md`). It keeps the v1 files valid and adds what later games need: encounter conditions, an open set of methods and optional files.
- **ROM hacks:** a ROM hack is a base game plus patch files. Its mechanics can be overridden, and its difficulty variants are separate game ids that share the base's data.

## The mechanics model

`domain/model/Mechanics.kt` holds one `Mechanics` per game, reached as `data.game.mechanics`.

| Field | What it covers | Values |
|---|---|---|
| `generation` | the generation the rules come from | 1–9 |
| `statModel` | how stats are computed | `GEN1_SPECIAL` (one Special stat, DVs and stat exp), `GEN2_DV` (split Special, DVs and stat exp), `MODERN` (IVs, EVs, natures) |
| `abilities`, `natures`, `genders`, `heldItems` | whether each exists | abilities and natures from Gen 3; genders and held items from Gen 2. Let's Go has no abilities or held items. |
| `categorySplit` | physical or special | `BY_TYPE` up to Gen 3, `PER_MOVE` from Gen 4 |
| `typeChart` | which chart era, for labels and validation | `GEN1` (15 types), `GEN2_5` (17), `GEN6_PLUS` (18, with Fairy) |
| `damageFormula` | the damage formula | `GEN1`, `GEN2`, `GEN3` (the FireRed decomp's, unchanged), `GEN4`, `GEN5`, `GEN6_PLUS` |
| `critMultiplier`, `maxEv` | numbers that moved | 2.0 and 255 up to Gen 5; 1.5 and 252 from Gen 6 |
| `badgeBoosts` | stat → badge id, for the badges that boost a stat | Gen 1–4 only |
| `encounterConditions` | which condition kinds the game's tables use | `time`, `season`, `weather`, `swarm`, `radar`, `dual_slot`, `radio`, … |
| `smogonGen` | the Smogon format the shared `sets.json` comes from | `rby`, `gsc`, `adv`, `dpp`, `bw`, `xy`, `sm`, `ss`, `sv` |
| `breeding` | where breeding opens, which times egg moves | for example, "the Four Island Day-Care" behind `flag:sevii_4_7` |

The table holds the data. The type chart itself is still data (`types.json`), and `GameData.types` is the list of types in this game's chart, so Fairy appears only where it exists.

### How a game's mechanics resolve

Each layer overrides the one before:

1. `Mechanics.forGeneration(generation)` gives the generation's defaults.
2. The version group (`domain/model/VersionGroups.kt`) adds its tweaks. Its ids are PokeAPI's version-group names with underscores (`firered_leafgreen`, `ruby_sapphire`, `platinum`). It holds:
   - the badge boosts: Kanto's in Gen 1 and FRLG (two different maps), Johto's, and Hoenn's (Stone, Dynamo, Balance, Mind);
   - the day-care;
   - the condition kinds;
   - Let's Go's and Legends Arceus's missing abilities and held items.
3. A ROM hack gets its base game's resolved mechanics (see below).
4. The game's own `game.json` `mechanics` block comes last. Its fields use the names above in snake_case. Each field is optional, and `badge_boosts` replaces the whole map.

A `game.json` without `version_group`, such as the Gen 3 files that predate v2, falls back to `VersionGroups.forGame(id)`. So `leafgreen` resolves to `firered_leafgreen` with no rebuild.

### What reads it

| Where | What changes |
|---|---|
| `Stats` | stat formulas for DVs and stat exp, or IVs and EVs. The HP DV comes from the others. Gen 1 uses one Special stat. |
| `DamageCalc` | the formula, category by `categoryOf(move)`, the crit multiplier and the badge boosts. Abilities count only where they exist, and natures likewise. |
| `BossPrep` | neutral spreads (DV 8, or IV 15). Natures and abilities are dropped where they don't exist. |
| `TeamAnalysis` | iterates `data.types`. Ability immunities count only where abilities exist. |
| `NatureGrades` | no grades where natures don't exist. Physical or special follows the split. The split note is written only for a by-type split. |
| `Movesets` | category by the split, the egg-move timing from `breeding`, and the Smogon label from `smogonGen` |
| `LevelCaps` | a boss's `enforced_level_cap` comes before its party's highest level |
| UI | Hides what doesn't exist: nature, ability, gender and held item rows and pickers, "Best natures", the calculator's nature button, and boss abilities and items. Uses "DVs" and "Stat Exp" in place of "IVs" and "EVs" for Gen 1 and 2. Shows one "Spc" row for Gen 1. Labels footnotes with the chart era and the Speed badge. Names the evil team from `game.json` `evil_team`. |

The screenshots `docs/screenshots/gen2-*` show LeafGreen's data under Crystal's rules: `data.withMechanics(VersionGroups.byId("crystal")!!.mechanics)`.

### Verified against

- `DamageFormulaTest` pins one or more golden cases per formula. Each case comes from a Python port of `@smogon/calc`'s mechanics files (`tools/data/tests/golden/damage_reference.py`). Gen 3 keeps its own 20 decomp-derived tests, unchanged.
- The Gen 1, Gen 2–5 and Gen 6+ type charts are pinned against PokeAPI's `past_damage_relations` at a fixed commit (`tools/data/tests/golden/type_charts.json`). `python3 -I -m unittest discover -s tools/data/tests -t tools/data` checks the charts in `tgxdata/typechart.py` against those files.

## Contract v2, in short

`docs/data-schema.md` is authoritative. In short, v1 files are valid v2 files, and v2 adds:

- `game.json`: `version_group`, `mechanics`, `hack`, `patches`, and a `preview` status.
- Shared folders, one of:
  - `shared/gen<N>` when a whole generation agrees;
  - `shared/<version_group>` otherwise (for example `shared/platinum`).

  `natures.json`, `abilities.json` and `sets.json` are optional (none exist in Gen 1–2).
- `encounters.json`:
  - each method object can carry `conditions[]`, and rates sum to 100 per (method, conditions) table;
  - methods are an open set;
  - `slots[]` is optional.
- `bosses.json`: `enforced_level_cap`.
- `species.json`: `abilities` may be empty, and `female_percent` may be null (Gen 1).
- `game.json`: `rival_paths`, and boss variants' `rival_path`, for a rival whose teams follow early battles rather than the starter (Yellow). A run stores the choice in `Run.rivalPath`, picked in New run and Run settings; `Boss.teamFor(run)` and `levelCap(run)` use it.

### Encounter methods

An unknown method still loads, with a prettified label. The known methods are:

- `land`, `dark_grass`, `rustling_grass`
- `surf`, `rippling_water`
- `rock_smash`, `headbutt`
- the rods: `old_rod`, `good_rod`, `super_rod`, `fishing_bubbles`
- `dust_cloud`, `shadows`, `honey_tree`
- `horde`, `sos`, `island_scan` (the last two are opt-in: `EncounterMethod.isOptIn`, counted only when the ruleset's `sosAndIslandScan` is on)
- `hideaway`: the Grand Underground's Hideaways (opt-in: `EncounterMethod.isHideaway`, counted only when the ruleset's `hideaways` is on)
- Gen 6 terrain: `tall_grass`, `swamp`, `snow`, `sand`, `yellow_flowers`, `red_flowers`, `purple_flowers`, `rough_terrain`, `seaweed`
- X and Y's ambushes: `ceiling`, `rustling_bush`, `dirt`, `sky`, `trash_can`
- Alola: `fishing_rod` (the one rod), `rustling_tree`, `sand_cloud`, `water_splashes`, `berry_pile`, `chase`
- `overworld`, `symbol`, `wanderer`
- Sword and Shield: `overworld_flying`, `overworld_ground`, `overworld_water`, `wanderer_water`, `berry_tree`; `max_raid` is opt-in (`EncounterMethod.isRaidDen`, counted only when the ruleset's `maxRaidDens` is on)
- `safari`, `bug_contest`
- `raid`, `max_raid`, `tera_raid`
- `gift_egg`, `trade`

The Kotlin type is a value class with that catalogue (label, rod or not, sort order). Rods are found from the data, not a fixed list. The slot key `<place>#<rod>` is unchanged.

### Encounter conditions

Conditions describe circumstances, which you can choose or wait for. `requires[]` stays the monotonic progression gate. A Poké Radar table, for example, has both `conditions: ["radar"]` and `requires: ["item:poke_radar"]`.

| Token | Meaning |
|---|---|
| `time:morning`, `time:day`, `time:dusk`, `time:night` | time of day (dusk from Gen 7) |
| `season:spring` … `season:winter` | Gen 5 seasons |
| `weather:<id>` | overworld weather (Gen 7 and Gen 8+; Sword and Shield's are `normal`, `overcast`, `raining`, `thunderstorm`, `intense_sun`, `snowing`, `snowstorm`, `sandstorm`, `fog`) |
| `stars:<n>` | a Max Raid den table by star rating (Sword and Shield) |
| `swarm`, `radar`, `radio:<station>` | DPPt and HGSS replacement slots |
| `dual_slot:<game>` | a GBA cartridge in the DS's slot |
| `daily:<id>` | one-a-day spawns |
| `story:<flag>` | a table that changes with the story without being a gate |
| `rare` | a Hideaway's rare Pokémon, which can take the place of its usual ones |
| `munchlax_tree` | the honey trees where Munchlax can appear (DPPt and BDSP) |
| `variant:<id>` | added by the loader for a v1 `variant` other than `default` |

A table without conditions is the default. The route's picker offers the union of every table's species. Odds after dupes (`Encounters.oddsAfterDupes`) and the place screen's tables (`LocationReference`) are keyed by `EncounterTable(method, conditions)` and labelled "Grass or cave, Night".

## Adding a mainline game

1. **Pick its version group** in `VersionGroups.kt`. If the group is missing, add it with its tweaks: badge boosts, day-care, condition kinds.
2. **Write a source module** under `tools/data/tgxdata/` that emits v2. Prefer a pret decomp, pinned by commit in `sources.lock.json`. Fill gaps from PokeAPI's static mirror through `tgxdata/pokeapi.py`, which is pinned, rate-limited and cached by `tgxdata/remote.py`. Map onto the contract's ids and tokens; don't invent parallel ones. Keep shared pipeline files (`build.py`, `validate.py`) to small additive hooks.
3. **Curate the progression** by hand: the timeline, badges, field moves and story flags, the gates, starters, gifts and statics, and the boss order.
4. **Spot-check** well-known facts in a per-game module, registered in `validate.py`'s `SPOT_CHECKS`. Cross-check wild species against a second source where one exists.
5. **Ship it as `preview`** until it has been checked in play, then set it to `complete`. A preview game is bundled only with `-Ptgx.games=…`. `GameStatus` keeps preview games out of New run.
6. **Write a test on the real data:** route building, lockout, one damage case, and the level caps.

## Platinum, the first Gen 4 game

Platinum proves the model end to end. `data/games/platinum` and `data/shared/platinum` come from pret/pokeplatinum, which keeps its data as JSON: species, moves (with the Gen 4 per-move `class`), maps, encounters, trainers and text. Every file is read raw at the commit pinned in `sources.lock.json`.

```sh
python3 -I tools/data/tgxdata/platinum.py   # once: caches about 4,100 files (resumable, rate-limited)
python3 -I tools/data/build_platinum.py     # offline; rewrites data/games/platinum and data/shared/platinum
```

- **Mechanics:** the `platinum` version group gives Gen 4: the per-move split, the Gen 4 damage formula, no badge boosts, natures, abilities and genders, and Smogon DPP sets (pkmn/smogon `gen4.json`). The type chart is the Gen 2–5 chart from `tgxdata/typechart.py`.
- **Wild tables:** pokeplatinum's `land_encounters` is the morning table. Day and night swap land slots 2 and 3, a swarm swaps 0 and 1, the Poké Radar 4, 5, 10 and 11, and a Gen 3 cartridge in the DS swaps 8 and 9 (`src/wild_encounters.c`). The builder writes each as a full table with its conditions (`time:morning`, `swarm`, `radar`, `dual_slot:firered`), and only where it differs from the morning table. Swarms and the dual slots need `flag:national_dex`; the radar needs `item:poke_radar`.
- **Places:** pokeplatinum's `locationName` groups become places. Small named buildings fold into their town, and every group is either placed or listed as excluded in `tgxdata/platinum_curated.py`, so the build fails on a new one.
- **Gifts and statics:** read from each map's `scripts.s` (`GivePokemon`, `GiveEgg`, `StartLegendaryBattle`…) and matched against the curated list; the build fails on one it doesn't know.
- **Bosses:** the 8 leaders, Barry (keyed by the player's starter: pokeplatinum names `rival_route_201_chimchar` for the Chimchar player), the Galactic commanders and Cyrus, the Elite Four and Cynthia. `players` lists Lucas and Dawn; no boss differs by player.
- **Gates:** each place needs what the story needs to reach it: badges, HMs (Rock Smash, Cut, Defog, Strength, Surf, Rock Climb, Waterfall), the Bicycle, the Galactic events and the National Pokédex for the post-game (Stark Mountain, the Resort Area, the Fight and Survival Areas, Routes 224–230). A Galactic event is a `boss:<id>` gate, met by beating that boss: Spear Pillar needs Cyrus at the Galactic HQ, for example.
- **Trainers:** every trainer the scripts start a battle with (`events.json` trainers, `StartTrainerBattle`, `StartTagBattle`), placed at their map. Nature, ability and gender come from the Gen 4 trainer personality, ported in `tgxdata/gen4_trainers.py` from `TrainerData_BuildParty` (`src/trainer_data.c`): a seed of IV scale, level, species and trainer id, one LCRNG step per trainer class id, and 120 or 136 by the class's gender. `tools/data/tests/test_gen4_trainers.py` pins Roark's team (lax, bold, jolly).
- **Special tables:** honey trees (one table for the 21 trees, and a `munchlax_tree` table, from `src/honey_tree.c`'s group and slot rates), the Great Marsh daily pools before and after the National Pokédex (`daily:great_marsh`), the Trophy Garden's daily Pokémon (`daily:trophy_garden`), and Mt. Coronet's Feebas tiles (`special_tiles` on B1F).
- **Opt-in conditions:** the Poké Radar and dual-slot tables stay in the data, but count only when the run turns on the ruleset toggle "Poké Radar and dual-slot encounters" (`Ruleset.radarAndDualSlot`, default off). `EncounterConditions.isOptIn` names them; `WildTables.of` filters them out for routes, odds and the place screen. The toggle shows only for games whose mechanics have such conditions.
- **Specials:** roamers (Mesprit, Cresselia, and the Kanto birds after the National Pokédex), the four in-game trades, gifts (starter, Togepi egg, Eevee, Porygon, Riolu egg, fossils), statics (Giratina, Dialga and Palkia, Uxie and Azelf, Spiritomb, the Friday Drifloon, Rotom, Heatran, Regigigas and the Regis). Darkrai, Shaymin and Arceus are statics marked `event_only`, kept out of the route.
- **Items:** item balls, hidden items (`gHiddenItems` against each map's hidden-item flags), scripted gifts (TMs from leaders carry their badge), marts by badge count and each mart's specialties (the Veilstone Dept. Store), and the Game Corner prizes.
- **Tutors:** the shard tutors on Route 212, in Snowpoint City and in the Survival Area, with their shard costs, plus the ultimate moves and Draco Meteor (`special_tutor` in the learnsets).
- **Import:** nuzlocke.app's key for Platinum is `pt`.
- **Checks:** `tgxdata/platinum_checks.py` (31 spot checks in validate.py), the pokemondb Platinum learnset cross-check, and `PlatinumTest` (route, lockout, time-of-day odds, the Gen 4 split, caps, natures, gates, honey and daily tables, the toggle, specials, items, tutors).

### Known gaps

- TM08, TM61 and TM73 have no placement: they are sold for Battle Points, and the Battle Frontier's exchange stock isn't read.
- Route 222 is gated on the Icicle Badge; the game's own blocker may come earlier.
- The daily pools are spread evenly over the day's two slots, so their rates are rounded whole numbers; they are marked `approximate`.
- The Underground isn't modelled.

## Diamond and Pearl

`data/games/diamond`, `data/games/pearl` and `data/shared/diamond_pearl`. pret/pokediamond keeps its data in binary archives, so there is no source tree to read. `tools/data/build_dp.py` derives from the *built* Platinum data (species, abilities, natures, types, Smogon sets, the item catalogue, sprites and the map's areas are copied, so run it after `build_platinum.py`) and reads what differs from pinned public sources, listed in `sources.lock.json` under `diamond_pearl`.

```sh
python3 -I tools/data/tgxdata/dp.py         # once: PokeAPI files and Bulbapedia pages, cached
python3 -I tools/data/build_dp.py           # offline; rewrites data/games/{diamond,pearl} and data/shared/diamond_pearl
```

- **Mechanics:** the `diamond_pearl` version group (the same Gen 4 rules as Platinum). `shared/diamond_pearl` holds Platinum's moves with the 20 that differ in D/P (from PokeAPI's `past_values`: Dig 60, Fly 70, Hypnosis 60%, Absorb 20 PP, Leaf Blade 70…). The machines are identical to Platinum's.
- **Badge order:** Coal, Forest, Cobble, Fen, **Relic** (Fantina), Mine, Icicle, Beacon. Platinum puts Fantina third. Caps: 14, 22, 30, 30, 36, 39, 42, 49; Elite Four 57, 59, 61, 63; Cynthia 66 (her D/P team has Spiritomb, Roserade, Gastrodon, Lucario, Milotic, Garchomp, no Togekiss).
- **Wild tables:** PokeAPI gives one record per slot with one condition each (time of day, swarm, Poké Radar, a GBA cartridge in slot 2). `tgxdata/dp_encounters.py` sums the records compatible with each state into the same table shapes Platinum uses. A `swarm`, `radar` or `dual_slot:<game>` variant is written only where it adds a species. PokeAPI has no slot numbers, so the Platinum `slots[]` are not written. The Great Marsh and Trophy Garden daily pools are equal-share `approximate` tables. Honey trees come from Bulbapedia's Honey tree page and Feebas from the `feebas_tiles` variant.
- **Cross-check:** every build compares each place's species per method (swarm and radar apart) between PokeAPI and Bulbapedia's catch tables (`tgxdata/dp_xcheck.py`: 594 sets compared, 0 unexplained; the 36 explained are honey trees and Feebas). It fails the build on an unexplained difference.
- **Places:** Platinum's locations and areas reused where the place exists in D/P (Lake Verity has before and after areas; the Lost Tower has its floors), the Platinum-only places dropped (the Regis' ruins, the Distortion World, the Battle Frontier), the Resort Area kept for its water tables (Golduck, Goldeen, Seaking, Gyarados), the postgame routes 224–230 and the Sendoff Spring, Snowpoint Temple and Stark Mountain kept, and the event islands (Newmoon, Flower Paradise, Hall of Origin) behind `flag:event`.
- **Bosses:** 26 bosses, 36 team variants. nuzlocke.app's league list (`leagues/dp.txt`) gives the order and the teams; each is matched to Bulbapedia's D/P `{{Party}}` for moves, ability and held item (36 of 36 matched). Where the two disagree on a level, Bulbapedia is followed and the difference is in `NZ_LEVEL_FIX`. Barry has three teams at each of his five battles, keyed by the player's starter. Mars and Jupiter at Spear Pillar are one double battle. Cyrus fights twice. Boss IVs and natures are not published for D/P, so they are null.
- **Specials:** the starter (Lake Verity, Lv5), the roamers (Mesprit and Cresselia), the four in-game trades, Eevee, the Happiny and Riolu eggs, the fossils, and the statics (Spiritomb, Drifloon, Rotom, Uxie, Azelf, Heatran, Regigigas, and Dialga in Diamond or Palkia in Pearl). Darkrai, Shaymin and Arceus are event-only. There is no Porygon, Togepi egg or Giratina gift, and the Regis' ruins are Platinum's. Togepi is wild on Route 230's Poké Radar (Lv18 and 23).
- **Tutors:** Draco Meteor (Route 210) and the starters' ultimate moves (Route 228). There are no shard tutors.
- **Import:** nuzlocke.app's keys are `d` and `p`.
- **Checks:** `tgxdata/dp_checks.py` (28 spot checks in validate.py), the pokemondb `/moves/4` learnset cross-check (54 of 54 identical in both games), and `DiamondPearlTest`.

### Known gaps

- **Super Rod:** Bulbapedia lists one spot for Diamond, Pearl and Platinum together (the Fisherman near Route 225's gate, after the champion). It is not independently checked for D/P.
- Marts are not placed in the item list, and the Underground's goods are not modelled.
- Platinum's item catalogue (445 entries) is reused for names and descriptions; items only Platinum adds stay in it, though nothing places them.
- Only the bosses' trainers are listed: Platinum's other trainers come from the decompilation's scripts, which D/P has no equivalent of.
- The daily pools are approximate; there are no slot numbers.

## HeartGold and SoulSilver

`data/games/heartgold`, `data/games/soulsilver` and `data/shared/heartgold_soulsilver` come from pret/pokeheartgold, read file by file at the commit pinned in `sources.lock.json` (JSON where the decomp has it, plus NARCs for moves, learnsets, egg moves and NPC trades, and the map scripts and events).

```sh
python3 -I tools/data/tgxdata/hgss.py   # once: caches about 3,900 files (resumable, rate-limited)
python3 -I tools/data/build_hgss.py     # offline; run after build_platinum.py. Rewrites both games and shared/heartgold_soulsilver
```

- **Mechanics:** the `heartgold_soulsilver` version group: Gen 4 (per-move split, Gen 4 damage, no badge boosts), Smogon DPP sets, the Route 34 Day-Care, and the encounter conditions `time`, `swarm` and `radio`. Moves, abilities and species names reuse Platinum's; the build checks every move against HGSS's own move data.
- **Wild tables:** morning, day and night land tables; the radio's Hoenn and Sinnoh Sound, which replace land slots 2–5 (`radio:hoenn_sound`, `radio:sinnoh_sound`); swarms from `sSwarmMapLUT` (land, surf or fishing: the fish swarm takes slots of each rod's table); the night fishing slot; Rock Smash; Headbutt trees as a common table and a `tree:rare` one (and `tree:secret` where a map has them). Radio and swarms need `flag:national_dex`, which Oak gives at Olivine's port after the Hall of Fame.
- **Safari Zone:** the twelve areas' base tables (each slot 10%), as areas of one place. Placed objects and Baoba's layout changes are not modelled; `game.json` notes say so.
- **Bug-Catching Contest:** the four sets of `mushi_encount.csv` (the first any day, the other three after the National Dex), one `bug_contest` special each, sharing `choice_group: bug_contest`, so they are one slot. The contest map's placeholder wild table is dropped.
- **Places:** MAPSECs in story order with their gates, curated in `tgxdata/hgss_curated.py`. Gates are badges, HMs, the Squirtbottle, Executive Proton at the Slowpoke Well (`boss:proton_slowpoke_well`), the Clear or Tidal Bell, the wings, `flag:champion` for Kanto, Red for the Embedded Tower and Cerulean Cave, and all 16 badges for Mt. Silver.
- **Specials:** starters, the Togepi egg, Eevee, Shuckle, Tentacool, Tyrogue, Dratini, the Kanto and Hoenn starters, Lapras, Sudowoodo, the Red Gyarados, the Rocket HQ Electrodes, Ho-Oh and Lugia (Lv45 for the cover mascot, Lv70 for the other), Suicune, the Kanto birds, Snorlax, Mewtwo, Kyogre (HeartGold, Blue Orb) or Groudon (SoulSilver, Red Orb) and Rayquaza; roamers (Raikou and Entei on 16 Johto routes, Latias or Latios on Kanto's 25 after the Lost Item); the NPC trades from `files/a/1/1/2`; both Game Corners; fossils by version. Celebi, the Spiky-eared Pichu, Primo's eggs, Arceus's Sinjoh gift and the Enigma Stone's Latios or Latias are `event_only`. The Pokéwalker is not modelled.
- **Bosses:** 16 leaders, the rival seven times (keyed by the player's starter; the variant comes from his ace), Elder Li, Eusine and the Kimono Girls, the Rocket executives (Ariana at the HQ is the multi battle with Lance), the Elite Four, Lance and Red, plus the leaders' and League's rematches as optional postgame bosses. `players` lists Ethan and Lyra; no boss differs by player.
- **Trainers:** every trainer, with natures, abilities and genders from the Gen 4 personality (`tgxdata/gen4_trainers.py`), including HGSS's per-trainer gender and ability overrides.
- **Items:** item balls, hidden items, scripted gifts (the version's bell and wings, the orb from Mr. Pokémon after Red), marts by badge count and special marts, and Game Corner prizes.
- **Tutors:** the Frontier Access tutor's moves with their BP cost, Headbutt in Ilex Forest, and Blackthorn's Draco Meteor and ultimate moves (`special_tutor`).
- **Import:** nuzlocke.app's keys are `hg` and `ss`.
- **Checks:** `tgxdata/hgss_checks.py` (34 spot checks per game), the pokemondb HeartGold/SoulSilver learnset cross-check (54 species, all identical), and `HeartGoldSoulSilverTest` (route per starter and player, rival variants, caps, radio and swarm tables, the contest slot, version differences, gates, lockout, the Gen 4 damage calc, nzsav keys).

### Known gaps

- Safari Zone object bonuses and area layouts, and the Pokéwalker, are not modelled.
- Kenya (the Spearow loan) and the Olivine Gym's Steelix swap are not encounters here. The Skull and Armor Fossils (only by trading) are left out.
- Rematch teams are one per leader; the phone-call variations are not read.

## X, Y, Omega Ruby and Alpha Sapphire

`data/games/{x,y,omega_ruby,alpha_sapphire}` and `data/shared/{x_y,omega_ruby_alpha_sapphire,gen6}` come from PokeAPI's static mirror (pinned), Bulbapedia (each page pinned by revision and sha256 in `tools/data/gen6_bulbapedia.lock.json`; CC BY-NC-SA, facts only) and nuzlocke.data's leagues. There is no decompilation to read.

```sh
python3 -I tools/data/tgxdata/gen6.py   # once; needs network. PokeAPI files, Bulbapedia pages, sprites and Smogon's gen6 sets, cached under the source cache's remote/
python3 -I tools/data/build_gen6.py     # offline; run after build_gen5.py (it starts from Black 2's species and moves)
```

- **Mechanics:** the `x_y` and `omega_ruby_alpha_sapphire` version groups: Gen 6 damage (crits 1.5×), the Gen 6 chart with Fairy, EVs capped at 252, Smogon XY sets, Day Cares on Route 7 and Route 117. Moves, types, stats and abilities are PokeAPI's rewound to Generation VI (`past_values` after X and Y's version group; `past_types`, `past_stats` and `past_abilities` from Generation VI on). Status moves have power 0 and variable-power moves 1, as in Gen 5.
- **Rule hints:** `game.json` `rule_hints[]` (the Exp. Share that can't be split, hordes, and in Omega Ruby and Alpha Sapphire the DexNav) show under Rules on New run and in Run settings. They are advice, not rules: nothing enforces them.
- **Wild tables:** hordes are their own `horde` tables, counted as the place's encounter like any other method. X and Y's colour of grass is a method (`tall_grass`, `swamp`, `snow`), as are the flower beds, rough terrain and the ambushes; Rock Smash is TM94 in Kalos and HM06 in Hoenn, and Dive opens Hoenn's `seaweed`. DexNav-only species are in each place's notes, not its tables. The Friend Safari is one approximate static with every species any safari can hold.
- **Bosses:** the rival is the other player character, keyed by player and starter (six teams). A curated `after` places a gym in a city you pass early (Clemont in Lumiose, Norman in Petalburg) and the postgame bosses where they come.
- **Status:** X and Y are complete. Omega Ruby and Alpha Sapphire are a preview: their wild tables have one full source (Bulbapedia; PokeAPI checks the species at 83 of 87 places but the four Mirage spots are PokeAPI's alone, scaled and approximate), so they miss the two-source bar.
- **Checks:** `tgxdata/gen6_checks.py` (about 35 per game), the pokemondb `/moves/6` cross-check (40 species per tab, all identical) and `Gen6GameTest`.

### Known gaps

- Items are the HMs, rods and the key items that gate specials, as in Gen 5. Trainers are the bosses only.
- The Battle Maison, Kiloude's rival rematches, soaring in the sky and the Pokémon Bank are not modelled.

## Sun, Moon, Ultra Sun and Ultra Moon

`data/games/{sun,moon,ultra_sun,ultra_moon}` and `data/shared/{sun_moon,ultra_sun_ultra_moon,gen7}` come from PKHeX's dumps of the games' own tables (pinned commit; data resources only), Bulbapedia (each page pinned by revision and sha256 in `tools/data/gen7_bulbapedia.lock.json`; CC BY-NC-SA, facts only), PokeAPI, nuzlocke.data's leagues, and for the Ultra games Project Pokémon's trainer dump and SciresM's encounter dumps (sha256 in `sources.lock.json`). The builder reads no other built game.

```sh
python3 -I tools/data/tgxdata/gen7.py   # once; needs network
python3 -I tools/data/build_gen7.py     # offline
```

- **Mechanics:** the `sun_moon` and `ultra_sun_ultra_moon` version groups: Gen 6+ damage (crits 1.5×), the Gen 6 chart (Gen 7 changed no matchups), per-move split, EVs to 252, Smogon SM sets, breeding at the Paniola Ranch Nursery. Moves are PokeAPI's rewound to Generation VII; status moves have power 0 and variable-power moves 1. Z-Moves are not in `moves.json`: a Z-Crystal changes one of a Pokémon's moves for one turn, which the game notes and rule hints say. Moves, species, forms and items differ between the pairs (Photon Geyser, the Ultra Beasts Poipole to Blacephalon, the Ultra games' items), so each pair has its own shared folder.
- **Badges and field moves:** the Z-Crystals from trials and grand trials are the badges, in story order, each with its boss, so level caps and `badge:` gates follow the island challenge. The seven Poké Rides are field moves with no HM, each gated by the trial that gives it.
- **Wild tables:** day and night tables come twice (`time:day`, `time:night`). Each area's `sos` table is the allies its Pokémon call, weighted by how often each caller appears (approximate); `island_scan` is one Pokémon on one weekday. `Ruleset.sosAndIslandScan` (off by default; "SOS and Island Scan encounters" in the ruleset editor, shown only for games with such tables) decides whether they count: `WildTables.counts` is the rule, tested in `EncounterRulesTest` and `Gen7GameTest`.
- **Bosses:** totems (with their allies), captains, kahunas, Hau (the starter weak to yours), Gladion, Team Skull, the Aether Foundation, the Elite Four, and the champion (Kukui, or Hau in the Ultra games), by starter. Ultra Necrozma and the Ultra games' postgame captains are placed by `after`.
- **Status:** all four are complete: learnsets have two sources (PKHeX and PokeAPI), boss teams two (Bulbapedia and nuzlocke.data's leagues, which agree on all but Olivia's levels and Ultra Necrozma; the Ultra games also the trainer dump, 55 of 55), and the Ultra games' wild tables two (Bulbapedia and SciresM's dump). Sun and Moon's wild species are checked against PKHeX's slots; their rates have Bulbapedia only.
- **Checks:** `tgxdata/gen7_checks.py` (about 40 per game) and `Gen7GameTest`.

### Known gaps

- Trainers are the bosses only; `tutors.json` is empty (tutor moves are in the learnsets).
- Ultra Space Wilds' wild Pokémon (only its legendaries, as specials), Ultra Wormholes, Episode RR, the Battle Tree and Battle Agency, Poké Pelago and the Festival Plaza are not modelled. Dusk Lycanroc's Rockruff is an event, so it is not reachable.

## Sword and Shield

`data/games/{sword,shield}` and `data/shared/{sword_shield,gen8}` come from PKHeX's dumps of the games' tables (pinned commit; data resources only), PokeAPI's encounter tables and move data, Bulbapedia (pages pinned by revision and sha256 in `tools/data/gen8_bulbapedia.lock.json`; CC BY-NC-SA, facts only) and nuzlocke.data's league. Ids are Ultra Sun's built data where they exist.

```sh
python3 -I tools/data/tgxdata/gen8.py   # once; needs network
python3 -I tools/data/build_gen8.py     # offline
```

- **Mechanics:** the `sword_shield` version group: Gen 6+ damage, the Gen 6 chart, per-move split, crits 1.5×, EVs to 252, Smogon SS sets, breeding at the Route 5 Nursery, encounter conditions `weather` and `stars`. Moves are PokeAPI's rewound to Generation VIII; Max, G-Max and Z-Moves are left out. Machines are TM00–TM99 and TR00–TR99 (`kind: "tr"`); the app labels and sorts them by prefix (`Machines` in `ItemReference.kt`).
- **The Wild Area:** each zone is a place of kind `wild_area` (`LocationKind.WILD_AREA`), so one-per-route becomes one per zone. Weather tables come once per weather, or once without conditions when every weather agrees. Overworld and random encounters are separate methods; wanderers have equal approximate rates.
- **Max Raid dens:** `max_raid` tables per zone and star rating (`stars:<n>`), gated by the badge that opens the rating, approximate. `Ruleset.maxRaidDens` (off by default; "Max Raid dens" in the ruleset editor, shown only for games with dens, `WildTables.hasRaidDens`) decides whether they count: `WildTables.counts` is the rule, tested in `Gen8GameTest`.
- **Badges and field moves:** eight badges with their leaders (Fighting and Rock in Sword, Ghost and Ice in Shield); the Rotom Bike's Water Mode is a field move gated by `boss:hop_circhester`.
- **Status:** both complete. Learnsets have three sources (PKHeX, PokeAPI, a pokemondb sample), boss teams two (Bulbapedia and nuzlocke.data, 29 of 29), wild rates one (PokeAPI), with each place's species checked against PKHeX's slots. Curated corrections (`WILD_FIXES`, `WILD_DROPS`) are reported on each build.
- **Checks:** `tgxdata/gen8_checks.py` and `Gen8GameTest`.

### Known gaps

- The Isle of Armor and the Crown Tundra are not modelled (their species are in `species.json`, unreachable). Trainers are the bosses only; `tutors.json` is empty.
- Wild levels are before the Hall of Fame; the post-game Lv60 tables are left out. Wild rates have one source.

## Brilliant Diamond and Shining Pearl

`data/games/{brilliant_diamond,shining_pearl}` and `data/shared/brilliant_diamond_shining_pearl` come from PKHeX's dumps of the games' tables (pinned commit: species, learnsets, items, the gift and static lists and its wild slots), the games' FieldEncountTable and Grand Underground tables (pinned commit and sha256 in `sources.lock.json` under `bdsp`), Bulbapedia (each page pinned by revision and sha256 in `tools/data/bdsp_bulbapedia.lock.json`), PokeAPI and nuzlocke.data's `leagues/bdsp.txt`. The builder reuses the *built* Diamond and Pearl data for the place ids, story order and boss list, and Ultra Sun's for the sprites (`shared/gen7/sprites`, which covers every species up to 493), so it runs after `build_dp.py` and `build_gen7.py`.

```sh
python3 -I tools/data/tgxdata/bdsp.py   # once; needs network
python3 -I tools/data/build_bdsp.py     # offline
```

- **Mechanics:** the `brilliant_diamond_shining_pearl` version group: Generation 8 rules (Gen 6+ damage, crits 1.5×, the chart with Fairy, EVs to 252, Smogon SS sets), Diamond and Pearl's encounter conditions without the GBA slot, breeding at the Solaceon Town Nursery. Moves are the games' 512 usable ones (PKHeX's `DummiedMoves`), with PokeAPI's Generation VIII numbers.
- **Field moves:** TMs 93-100. They are used from the Pokétch, so each needs its TM and its badge (`item:tm96`, `badge:mine`) and `hm` is null.
- **Wild tables:** the games' own slot tables: 12 grass slots with morning, day and night replacements, swarms, the Poké Radar, Surf and the three rods, honey trees (with the Munchlax trees), the Great Marsh and Trophy Garden daily Pokémon, and the roamers. Every build compares each table with Bulbapedia's catch tables and with PKHeX's slots and stops on a difference it does not explain.
- **The Grand Underground:** one place (`grand_underground`, after Eterna City) with one area per Hideaway (18). Each has a `hideaway` table per stage: the start, `story:strength`, `story:defog`, `story:icicle_badge`, `story:waterfall` and `story:national_dex`, each gated by what it needs, plus its `rare` Pokémon. Which Pokémon a Hideaway shows is weighted by its type preferences per visit, so rates are an equal share and marked approximate; levels run 16-63 by badges. `Ruleset.hideaways` ("Grand Underground Hideaways" in the ruleset editor, off by default, shown only for games with Hideaways) decides whether they count: `WildTables.counts` is the rule, tested in `EncounterRulesTest` and `BdspGameTest`. With the rule off the place has no slots and leaves the route; with it on, it is one encounter, or one per Hideaway with one encounter per area.
- **Specials:** the starters, the fossils (Cranidos and Shieldon in both versions, the other regions' after Dialga or Palkia), Eevee, the eggs, the trades, the roamers, the statics, Giratina at Turnback Cave after the Champion, and Ramanas Park's legendaries after the National Dex. Darkrai, Shaymin and Arceus are events.
- **Bosses:** Diamond and Pearl's: Barry by starter, the gyms in that order, Team Galactic, the Elite Four and Cynthia, each team matched against Bulbapedia's BDSP parties (36 of 36) and nuzlocke.app's league file.
- **Status:** both are complete. Learnsets have two sources (PKHeX and PokeAPI, all 493 species identical; pokemondb's `/moves/8` sample, 45 of 45), wild tables two (the slot tables and Bulbapedia), boss teams two.
- **Checks:** `tgxdata/bdsp_checks.py` (24 per game) and `BdspGameTest`.

### Known gaps

- Trainers are the bosses only.
- The Hideaways' type-preference weights are not modelled (an equal share each), nor the statues that raise them. Super Contests, the Battle Tower, Pokémon Hotels and the Amity Square walks are not modelled.

## Scarlet and Violet

`data/games/{scarlet,violet}` and `data/shared/{scarlet_violet,gen9}` come from PKHeX's dumps of the games' tables (the same pinned commit: species, learnsets, evolutions, TMs, the wild, fixed and Tera Raid tables, the static and gift lists), Bulbapedia (each page pinned by revision and sha256 in `tools/data/gen9_bulbapedia.lock.json`; CC BY-NC-SA, facts only), PokeAPI (move data, the second learnset source) and nuzlocke.data's `leagues/sv.txt`. Ids are Sword's and Ultra Sun's built data where they exist, so the builder runs after `build_gen8.py`.

```sh
python3 -I tools/data/tgxdata/gen9.py   # once; needs network
python3 -I tools/data/build_gen9.py     # offline
```

- **Mechanics:** the `scarlet_violet` version group: Gen 6+ damage, the Gen 6 chart, per-move split, crits 1.5×, EVs to 252, Smogon SV sets, encounter conditions `biome`, `time` and `stars`, breeding at a picnic (`breeding.location` null), and `terastal`. Moves are the 697 the games can use (PKHeX's `DummiedMoves` left out), PokeAPI's rewound to Generation IX. Machines are TM001–TM171; the DLCs' TM172–TM229 are left out.
- **Free order:** `free_order: true` (see "A story in any order" below). The recommended order is by level, from nuzlocke.data's route files and Bulbapedia. Nemona's mid-game battles carry `before_gym: 3`, `5` and `7`; Clavell needs the five Team Star bases, Arven's last battle the five Titans, the Champion Assessment `badges:8`, and Area Zero all three finales.
- **Places:** the games' own areas: the provinces' numbered areas, the named wilds (Poco Path, Inlet Grotto, Tagtree Thicket, Asado Desert, Glaseado Mountain, Casseroya Lake…), the four Paldean Seas (`field_move:swim`), the towns with wild Pokémon, Area Zero and one `tera_raids` place. A page's sub-areas (Bulbapedia) are areas of the place. The ride's abilities (Dash, Swim, High Jump, Glide, Climb) are `field_moves` with no HM, each after its Titan.
- **Wild tables:** Bulbapedia's spawn lists per place, one `overworld` (land and air) or `overworld_water` table per biome (`biome:<id>`). Times of day with the same spawns share a table (`time:` tokens, several when they agree; none when all four do), and rates are the spawn weights within a biome, `approximate`. Each species must be in PKHeX's slots for that place or the build stops; levels are kept inside PKHeX's range for that species and place (24 rows narrowed, one with no overlap kept and reported). Fixed spawns are `fixed` and `fixed_tera` tables, an equal share each. Bulbapedia's special rows that are not spawns stay out of them: the in-game trades become `trade` specials (Flabébé for Snom at Cortondo, Pincurchin for Haunter at Levincia, Paldean Wooper for Wooper at Cascarrafa, each checked against PKHeX's `TradeGift_SV`), the starters and Former Titans are PKHeX's gifts and statics, and Gimmighoul's chests are 17 statics, one per place, from PKHeX (Bulbapedia's 13 chest places are all among them).
- **Tera Raids:** `tera_raid` tables per star rating (`stars:1`–`6`) from PKHeX's raid table with the game's own weights per version. 3★ need `badges:3`, 4★ `badges:6`, 5★ and 6★ the ending (`boss:ai_professor`). `Ruleset.teraRaids` (off by default; "Tera Raid Battles" in the ruleset editor, shown only when `WildTables.hasTeraRaids`) decides whether they count: `WildTables.counts` is the rule.
- **Tera Types:** boss party members may have `tera_type`. Boss cards show it, and the damage calculator offers "<Pokémon> Terastallized": the defender then has its Tera Type alone, and the attacker's STAB is ×1.5 on its Tera Type or ×2 when that is one of its own (Tera Blast takes the Tera Type). The golden cases in `damage_cases.json` match `@smogon/calc` 0.12.0.
- **Bosses:** Nemona (by starter: Cabo Poco, South Province, before the 3rd, 5th and 7th gym, and after the League), the eight gyms, the five Titans (Great Tusk in Scarlet, Iron Treads in Violet), Team Star's five bases, Clavell (by starter) and Penny, Arven at the lighthouse, the Elite Four and Geeta, and the AI Professor at the end. Teams are Bulbapedia's, checked against nuzlocke.app's league (30 of 32; the two differences are explained in `gen9_curated.LEAGUE_EXPLAINED`) and the Titans against PKHeX (5 of 5).
- **Status:** both complete. Learnsets have three sources (PKHeX, PokeAPI: 786, 787 and 785 of 787 per tab; pokemondb's `/moves/9` sample, 42 of 42), wild species and levels two (Bulbapedia, PKHeX), rates one (Bulbapedia), boss teams two.
- **Checks:** `tgxdata/gen9_checks.py` (42 per game) and `Gen9GameTest`. Renders: `docs/screenshots/gen9-*`.

### Known gaps

- The Teal Mask and the Indigo Disk are not modelled (their species are in `species.json`, unreachable).
- Outbreaks, Pokémon sizes, the weather and the Let's Go auto battles are not modelled; trainers are the bosses only, and `tutors.json` is empty.
- Your own Pokémon's Terastallization is not in the calculator, nor the 60-power floor of a Tera-type move.
- Armarouge and Ceruledge are obtainable in both versions here: the data does not model which version gives which armor.

## A story in any order

Scarlet and Violet's three storylines (8 gyms, 5 Titans, 5 Team Star bases) can be played in any order. A game whose `game.json` says `free_order: true` lets each run keep its own order of the route line.

- **One owner.** `domain/logic/StoryOrder.kt` decides the order. `RouteBuilder`, `LevelCaps` (`progression(run, data)` and `next`), the Bosses tab, the death sheet and the attempt history all read it. For every other game it is the data's `order`, as before. `StoryOrderTest` checks every bundled game's line and caps against the old sort.
- **The run's order.** `Run.storyOrder` holds route entry ids: a location's id, or `boss:<id>`. It is empty until the player moves something, and empty again after "Back to recommended". Ids it lacks (new data) go back after their predecessor in the recommended order, and unknown ids drop.
- **Gates are the only constraints.** A move is refused when it would put a place or boss before a boss its gate names: `boss:`, `badge:`, `badges:<n>`, and a field move through its own gates. The refusal names what is missing ("Sea needs Titan first."). Nothing is pinned by hand.
- **Bosses placed by gym count.** A boss with `before_gym: n` sits just before the player's n-th gym in the run's order, and moves with the gyms.
- **The level cap** is the first unbeaten, non-optional, in-scope boss in the run's order: the same rule as every game, over the player's order. Under "Every boss" the Titans and the evil team count.
- **Beating ahead of the plan.** `RunEdits.beatBoss(run, data, …)` moves a boss beaten out of order up to just before the first boss still unbeaten, unless that breaks a gate. The line records the path the player took.
- **Moving things.** On the route line, a place's or boss's long-press menu has "Move up" and "Move down". On the Bosses tab, "Reorder" adds up and down arrows to each row, steps within the current filter (so moving among gyms steps past gyms), and offers "Back to recommended". Run settings has "Story order" with the same reset. Renders: `docs/screenshots/story-order-{bosses,route}-{light,dark}.png`.
- **Known gaps.** `StoryTiming` ("After Katy") and the Dex's "where to find" use the recommended order: they are cached per game, and they are advice, not rules.

## ROM hacks: the overlay

A hack is a folder under `data/games/<id>/` whose `game.json` names a base:

```json
{
  "schema_version": 2, "kind": "game",
  "id": "emerald_imperium", "name": "Pokémon Emerald Imperium", "status": "preview",
  "hack": {"base": "emerald", "version": "1.3", "url": "https://github.com/…", "credits": "…"},
  "evil_team": "Teams Magma and Aqua",
  "mechanics": {"category_split": "per_move", "type_chart": "gen6_plus", "damage_formula": "gen6_plus", "crit_multiplier": 1.5},
  "patches": {
    "types": "patches/types.json", "moves": "patches/moves.json", "abilities": "patches/abilities.json",
    "species": "patches/species.json", "learnsets": "patches/learnsets.json",
    "encounters": "patches/encounters.json", "trainers": "patches/trainers.json", "bosses": "patches/bosses.json"
  }
}
```

### Resolution

- **`game.json`** is an RFC 7386 merge patch over the base's resolved `game.json`:
  - objects merge key by key;
  - arrays and scalars replace;
  - `null` deletes.

  So a hack inherits the starters, badges, timeline and files unless it overrides them. `patches` belongs to each layer and is never inherited.
- **Every other file** is read from the root game, the first non-hack in the chain. Each layer's patch for that file is then applied, base first. A file the root has no copy of starts empty, so a hack can add one.
- **Mechanics** resolve as the base's mechanics, then the hack's `mechanics` block. The version group is the root's.
- **Chains** are allowed and cycles are refused. A difficulty variant is a hack whose base is the hack: `radred_hardcore` over `radred` patches only `trainers` and `bosses`, and shares everything else.

### Patch files

```json
{"schema_version": 2, "kind": "patch", "target": "species",
 "replace": null,
 "merge":  { },
 "remove": ["<key>"],
 "upsert": {"<key>": { }},
 "append": [ ]}
```

The ops are applied in this order:

1. `replace` swaps the whole file.
2. `merge` is a merge patch over the file's top level. Use it for `types.json`'s `chart`, for example.
3. `remove` deletes records by key.
4. `upsert` merge-patches each record. A record that doesn't exist is created, and its key field is filled in from the key.
5. `append` adds records with no key, such as `item_locations`.

Record keys:

| File | Key |
|---|---|
| species, moves, abilities, natures, items, locations, trainers, bosses, special_encounters, `types[]` | `id` |
| machines | `item` |
| learnsets, sets | the map key (species id) |
| encounters | `area`, or `area#variant` when the variant is not `default` |
| tutors | `move@location` |

A new record's fields follow the merge-patch rules, so `null` values are dropped; leave them out.

### Expressing a pokeemerald-expansion fork

Emerald Imperium and Inclement Emerald are Gen 3 games built with later generations' rules. Each part maps onto the overlay like this:

| The hack has | The overlay says |
|---|---|
| Fairy | `types` patch: `merge` adds the `fairy` row and column to `chart` and changes Steel's resistances; `upsert` adds `fairy` to `types[]`. The mechanics give `type_chart: gen6_plus`. |
| the per-move split | `mechanics.category_split: per_move`, plus a `moves` patch that upserts each move's `category` |
| new moves and abilities | upserts into `moves` and `abilities`. Abilities are names and text only: the calculator models a few by id, and others don't change numbers. |
| an expanded dex | `species` upserts with new ids and `dex` numbers past 386, `learnsets` entries, and sprites in the hack's own folder (`games/<hack>/sprites/…`). Bundling copies `games/<hack>/**`. |
| new wild tables | `encounters` upserts keyed by area, with `conditions` where the hack has day and night |
| trainers, wild tables and the rest | a converter: `tools/data/tgxdata/expansion.py` reads the hack's tree (`trainers.party` or `trainer_parties.h`, `wild_encounters.json`, species and move tables, scripts) and `hack_build.py` builds the game. |
| the hack's own level caps | `bosses` upserts with `enforced_level_cap` |
| a hard mode | a second game id whose base is the hack, with `trainers` and `bosses` patches only |
| an original game's own mode | the same, on the original game, with `hack.mode: true` (Black 2's Challenge Mode): the picker lists it with its generation, its card shows the mode's name from the parenthesis of its game name |

### What the loader implements, and what is design only

**Implemented and tested:**
- `OverlayResolver` (Kotlin) and `tgxdata/overlay.py` (Python) implement the same semantics: chains, cycle refusal, every op, and the record keys above.
- `JsonGameDataRepository` lists hacks with their resolved mechanics. Mainline games stream-decode; hack files are patched as JSON trees before decoding.
- `validate.py` validates hacks as resolved. `--overlay-dir` adds a root such as the test fixtures.
- Gradle's `bundleGameData` follows `hack.base`, so bundling a hack brings its base chain.
- The fixture `app/src/test/resources/fixtures/games/tiny_hack` sits over LeafGreen, with `tiny_hack_hard` over it. `HackMechanicsTest`, `OverlayResolverTest` and `test_overlay.py` check that every patched file reaches the domain:
  - Fairy, and the split;
  - a new species with dex number 387;
  - a Route 1 night table and headbutt;
  - Brock's party and enforced cap;
  - the hard variant's inheritance.

**Built from a hack's source:** Emerald Imperium and Inclement Emerald (`data/games/emerald_imperium`, `inclement_emerald` and their variants). `hack_build.py` builds each as a whole game, then `overlay_hacks` diffs it against Emerald (a variant against its hack) and writes the smallest patch that reproduces it: `remove` and `upsert` when that is under half the file, else `replace`. Both hacks regenerate nearly every file (1,000+ species, a new move and ability list, their own tables), so their patches are mostly `replace` and the overlay is about the size of a whole game. It is still an overlay rather than a full game because it inherits what the hacks keep from Emerald (badges, field moves, story flags, players, encounter methods, natures), the difficulty variants patch only `trainers` and `bosses`, and the hacks list under Emerald's version group with their base named. `EmeraldHacksTest` covers a run with every starter and player, lockout, the split and Fairy in the calculator, and natures and abilities. The New run picker shows ROM hacks in their own group, each card subtitled with its base ("Emerald hack").

**Built from a hack's documentation:** Renegade Platinum (`data/games/renegade_platinum`, and `renegade_platinum_classic` over it). The hack has no public source, so `tools/data/tgxdata/renegade_build.py` starts from the built Platinum data and applies Drayano's v1.3.0 documents to it: the docs' baseline (Ultra Sun's base stats, types, held items and move numbers) comes from PokeAPI, then each document's changes on top. The result is diffed into an overlay on Platinum like the Emerald hacks. See "Renegade Platinum" in `docs/data-schema.md` for what it models.

- **Rules.** The `platinum` version group (Gen 4 damage, per-move split, Smogon DPP sets less those using a replaced move). `mechanics.type_chart` is `gen6_plus` for the label, but the chart in `types.json` is Gen 4's plus Fairy's Gen 6 matchups: the docs add Fairy and name no other change, so Steel still resists Ghost and Dark.
- **Classic.** Drayano's Classic patch drops the changes marked (Complete). It is a variant over Renegade Platinum that patches only `species` and `learnsets`.
- **Checks.** `tgxdata/renegade_checks.py` (33 checks for Complete, 3 for Classic), each citing the doc line it reads; nuzlocke.app's `renplat` route and league lists are the second source (48 of its 57 places list exactly our species; the rest differ in layout only). `RenegadePlatinumTest` covers a run per starter and player, Lucas or Dawn's team, story order, the four League teams, lockout, damage under the chart, Classic, evolutions and the nzsav import. The pokemondb learnset cross-check does not apply: pokemondb has no Renegade Platinum learnsets.

**Built from a hack's documentation, too:** Sacred Gold and Storm Silver (`data/games/sacred_gold` over HeartGold, `storm_silver` over SoulSilver, and each one's `_classic` variant over it). `tools/data/tgxdata/sgss_build.py` starts from the built HeartGold or SoulSilver data and applies Drayano's v1.0.5 documents, with Black and White's move numbers from PokeAPI, then diffs the result into an overlay. See "Sacred Gold and Storm Silver" in `docs/data-schema.md`.

- **Rules.** HeartGold's version group with nothing changed: no Fairy, the Gen 4 chart and per-move split.
- **Classic.** Drayano's Classic patch drops every change made to Pokémon (stats, types, abilities, TM and level-up moves). It is a variant over the Complete game that patches only `species` and `learnsets`; the evolution items stay.
- **Status.** `preview`: learnsets have one source. The SGSS wiki's Pokédex pages agree with 363 of the 368 lists the docs change, but they are generated from the same documents, not from the ROM. Flipping `status` in the four `game.json` files (via `sgss_build.py`) bundles them.
- **Checks.** `tgxdata/sgss_checks.py` (27 checks for Sacred Gold, 26 for Storm Silver, 5 for each Classic), each citing the doc line it reads; nuzlocke.app's `sacredgold`, `stormsilv` and `sssg` lists are the second source (every species it lists at a place is ours there, and 69 of its 90 places list exactly ours; 34 of its 42 boss teams are ours exactly, the rivals differ only by layout, and three teams differ where it is older than v1.0.5). `SacredGoldStormSilverTest` covers the rules, a run per starter, the rival's counter-pick, Lyra or Ethan by player, story order and caps, the changed level-up moves, item evolutions, Classic and the nzsav ids.

**Built from a hack's documentation, too:** Blaze Black 2 and Volt White 2 Redux (`data/games/blaze_black_2_redux` over Black 2, `volt_white_2_redux` over White 2, and each one's `_challenge` variant over it). `tools/data/tgxdata/redux_build.py` starts from the built Black 2 or White 2 data and applies Drayano's v1.4.1 documents, with Sword and Shield's numbers from PokeAPI as the docs' baseline, then diffs the result into an overlay. See `docs/data-schema.md`.

- **Challenge Mode.** A variant over the Redux game, not a `hack.mode` overlay: it lists with the ROM hacks, patches `trainers` and `bosses`, and carries its own timeline (Lance).
- **Status.** `preview`: learnsets have one source. Flipping `status` in the four `game.json` files (via `redux_build.py`) bundles them.
- **Checks.** `tgxdata/redux_checks.py` (31 checks for each version, 7 for each Challenge Mode), each citing the doc line it reads; nuzlocke.app's `blazevolt2` lists are the second source (every Normal boss team agrees; 56 of its 58 places list our species). `ReduxTest` covers both versions' rules, a run per starter, Hugh's counter-pick, the teams and caps, the mini-bosses, Challenge Mode and Lance, Route 4's version bird and the nzsav ids.

**Built from a hack's public data:** Radical Red (`data/games/radical_red`, and `radical_red_hardcore` over it). The hack's source is closed, so `tools/data/tgxdata/radred_build.py` starts from the built FireRed data and the expansion records the Emerald hacks already carry, then applies the Radical Red Pokédex's `data.js`. It cross-checks the dex against the official v4.1 documents, a ROM extraction and a community wiki (`radred_xcheck.py`), and diffs the result into an overlay on FireRed. Hardcore patches only `trainers` and `bosses`. See "Radical Red" in `docs/data-schema.md` for the sources, what agrees and what is not modelled.

- **Rules.** FireRed's version group with `mechanics` overrides (per-move split, Gen 6+ chart and damage, 252 EVs, no badge boosts). Natures and movesets use the in-game heuristic over the expanded movepool, labelled "Smogon has no sets for this hack".
- **Progression.** The dex opens each place, table, item and trainer at a stage (the milestone before it): the build turns stages into `badge:`, `boss:` and `flag:champion` gates and orders the timeline by the official trainer order.
- **Checks.** `tgxdata/radred_checks.py` (28 checks for Normal, 6 for Hardcore), each citing a line of the official documents. `RadicalRedTest` covers both modes' rules, a run per starter (27), the rival's counter-pick, story order, caps in both modes, Route 1 by day and night, lockout, damage with the split and Fairy, the new evolution conditions, the heuristic sets and the nzsav import.

**Built from a hack's documents and data files:** Run & Bun (`data/games/run_and_bun`). Its data files are public (dekzeh/runandbundex) but not its build, so `tools/data/tgxdata/runbun.py` drops them into the pokeemerald-expansion 1.3.0 tree they came from, and `runbun_build.py` builds that like the other Emerald hacks, then replaces the trainers, bosses, items and specials with the official documents' and checks every trainer set against both damage calculators. `hack_build.py`'s `builder` key dispatches to it; `badge_list()`, `game_mechanics()` and `game_sources()` are the hooks it overrides.

- **Rules.** Emerald's version group with `mechanics` overrides (per-move split, Gen 6+ chart and damage, 1.5× crits, no EVs, no badge boosts). Bosses carry `enforced_level_cap`, the hack's own cap list.
- **Checks.** `tgxdata/runbun_checks.py` (29 checks), each citing a document line, sheet or file; nuzlocke.app's `emrunbun` lists are the second source (all 35 league teams agree by species and level; 59 of its 71 places list the same species). `RunAndBunTest` covers the rules, a run per starter and player, May by starter, exact boss sets, doubles and the League's choice, the cap list and the next cap, Route 101 and lockout, damage with the split, Fairy and 1.5× crits, the changed evolutions and gifts, and the nzsav import.

**Built from a recompilation:** Emerald Kaizo (`data/games/emerald_kaizo`). The hack is a binary patch, but a recompilation of it in pret's pokeemerald layout is public, with 1.1's changes behind `#ifdef UPDATE1_1`. `tools/data/tgxdata/kaizo_build.py` reads it with Emerald's own Hoenn readers (`KaizoBuild` is a `HoennGameBuild`) and diffs the result into an overlay on Emerald. It also builds the tree without `UPDATE1_1` and checks that 1.0 build against a dump of the 1.0 ROM, so the recompilation itself is tested, not only the 1.1 edits.

- **Rules.** Emerald's, unchanged: the type decides physical or special, no Fairy, Gen 3 damage. The hack's new moves (Drill Run, Earth Power, typed Hidden Powers and Weather Balls) take old moves' slots, so they are ordinary move records.
- **Bosses.** Emerald's, plus the battles the hack adds as `mini_boss` (Red four times, the Trick House trios, Vito, SHF), Wallace in the Sootopolis Gym before Juan, and Steven as Champion. Rivals are keyed by starter and player; nuzlocke.app files them under each character (`b0` Brendan, `r0` May), and the import maps both onto the boss.
- **Checks.** `tgxdata/kaizo_xcheck.py` runs on every build and fails on any difference it cannot explain: the 1.0 build against the ROM dump (all 386 species, 354 moves, 386 learnsets and 527 trainers agree), the wild tables against the hack's encounter sheet (8 of 302 differ and say so), the 1.1 trainers against Kaizo Dex (437 records, 1,288 of 1,292 natures agree), and bosses and routes against nuzlocke.app. Every boss has a second source that agrees with its team, but SHF, new in 1.1. `tgxdata/kaizo_checks.py` (28 checks) cites a source for each fact. `EmeraldKaizoTest` covers the rules, the new moves and the type split, a run per starter and player, the rivals, the mini-bosses and caps, the statics and Cave of Origin's floors, and the nzsav import.

**Built from a hack's engine source:** Unbound (`data/games/unbound`, with `unbound_difficult` and `unbound_insane` over it). Its engine (CFRU) and species expansion (DPE) are public on their Unbound branches, so `tools/data/tgxdata/unbound_build.py` parses them with `decomp.py` under Unbound's defines, starting from the built FireRed data and the expansion records the other hacks carry for names, then diffs the result into an overlay on FireRed. The trainer sheets give each difficulty's bosses and caps; the Location Guide gives the specials and item places. See "Unbound" in `docs/data-schema.md`.

- **Rules.** FireRed's version group with `mechanics` overrides (per-move split, Gen 6+ chart and damage, 1.5× crits, 252 EVs, no badge boosts). Swarms are tables with `swarm:<species>` conditions, read "Swarm: Joltik".
- **Status.** `preview`: the wild tables and bosses have second sources, but the learnsets and move data have one. Flipping `status` to `complete` in the three `game.json` files (via `unbound_build.py`) bundles them.

**Redux's known gaps:**
- Only the Complete patch is modelled; the Classic patch and Easy Mode are not. The Challenge Mode level bug the docs describe is not modelled.
- Postgame battles are trainers, not bosses. Colress at Twist Mountain is left out: his team is Pokéstar props.
- Hugh's first battle, in Aspertia City, has no team in the docs; it is Black 2's, with Redux abilities.
- 19 tables whose rates do not sum to 100 are scaled and marked approximate. Black 2's Route 8 tables are dropped where the docs give the Moor of Icirrus.
- Legendaries in `Legendary Locations.txt` give no level. Mew, Celebi, Giratina and Keldeo are placed where you leave for Faraway Island, the Entralink, Unity Tower and Pledge Grove.
- The docs' own level-cap guide disagrees with their teams for Drayden (Normal) and Wattson, Lenora and Hugh on Route 6 (Challenge); the caps follow the teams. nuzlocke.app's Challenge list has older teams for Brycen and Burgh.

**Sacred Gold and Storm Silver's known gaps:**
- In-game trades and the Game Corner's Pokémon were changed but the docs list neither, so both are left out. The Covenant Orb ("after finishing any in-game trade") is placed at HeartGold's first trade, in Violet City.
- Arceus is not an encounter: it needs the other 492 species and the sixteen Plates, and the docs give no level. The Mind Plate is not in HeartGold's item list, so it is left out.
- Radio and swarm tables keep HeartGold's shares (the sound's species 40%, the swarm species its slot) with the doc's list scaled to the rest; they are marked approximate. Headbutt trees, the Safari Zone and 19 other areas the docs do not list are HeartGold's. The doc areas Mt. Silver, Route 2 North and South and Mt. Mortar are matched to HeartGold's areas by inference.
- Trainer natures are not documented, and IVs are HeartGold's. Teams without a detailed set get the Gen 4 default moves.
- The docs disagree with themselves in places, and the build says so and follows the stated rule: Pryce's Mamoswine is Lv44 in his list and Lv43 in its set (the set wins, as nuzlocke.app agrees); TM16 and TM33 swap names in `Item Locations.txt`; three species gain a third ability (Glalie's Levitate, Budew's Leaf Guard, Roserade's Technician take the second slot); five level-up marks name a move the species does not learn, so it is added; Mt. Moon 2F and Mt. Silver's tables sum to 99 and 95 and are scaled.
- Black and White's move numbers come from PokeAPI. The SGSS wiki's move pages (generated, not from a ROM) disagree on six of them (Tackle's power, Glare, Poison Gas, Fury Cutter, Future Sight's power, Curse's type); this data follows PokeAPI.

**Renegade Platinum's known gaps:**
- Steel's Ghost and Dark resistances are inferred from the docs' silence, not stated.
- Trainers without a detailed set in `Trainer Pokemon.txt` (the Elite Four and Cynthia among them) get the Gen 4 default moves (the last four level-up moves), IV 0 and their species' first ability; the real values are not documented. Natures the docs give as "?" are null.
- The Poké Radar table is the docs' radar species plus the morning table scaled to the remaining share. Platinum's swarm, daily and dual-slot tables are dropped where the docs give a place's table, since the docs list none.
- Rematch teams, the Battle Frontier, Game Corner held-item prizes and Rotom's forms are not modelled. Mt. Coronet 7F (in the docs) has no area in pokeplatinum.
- nuzlocke.app's `cyr3` (Cyrus's scripted Palkia and Dialga) has no boss.
- `Pokemon Changes.txt` lists Volbeat's and Illumise's new stats as a second "Old" line; the build reads it as "New" and says so. Route 203's and Route 230's rod rates sum to 95 and 105; they are scaled to 100.

**Design only:**
- converters from documentation spreadsheets, for hacks without source;
- ability and move effects beyond the ids the calculator already knows;
- a hack whose mechanics need a formula the model lacks (such as a custom damage formula).

### Licensing

Ship a hack's data only when its source is open and its licence allows it (for example, a pokeemerald-expansion fork on GitHub), or when the data is facts transcribed from public documentation. Never ship assets taken from a closed hack's ROM. Record provenance in `hack.url` and `hack.credits` and in `game.json` `sources`, and pin the commit in `tools/data/sources.lock.json`.
