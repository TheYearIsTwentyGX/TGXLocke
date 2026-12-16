"""Spot checks for Emerald Kaizo 1.1, run by validate.py.

Each check cites the source it reads, all pinned as ``emerald_kaizo`` in sources.lock.json:

- the recompilation (CreamElDudJafar/Pokemon-Emerald-Kaizo), cited by file, read with ``UPDATE1_1``;
- the ROM dump of 1.0 (Isotarge/emerald-kaizo-db, src/*.json) and its copy of the hack's encounter
  sheet (encounters.csv);
- Kaizo Dex v1.1.1 (willhoop/kaizodex): trainers.json and changes.json, quoted as they spell it;
- nuzlocke.app's emkaizo lists (domtronn/nuzlocke.data leagues/ and routes/).

The values below are copied from those files, not from the build. The build's own cross-check
(kaizo_xcheck.py) compares every species, move, learnset, trainer and table; measured when this
file was written: 386 species, 354 moves and 386 learnsets equal the 1.0 ROM dump (the 1.0 build);
all 527 trainers match it; 302 wild tables equal the sheet but 8, which say so in their notes;
437 of Kaizo Dex's 450 records match a 1.1 trainer whole, the rest for reasons kaizo_xcheck names;
1,288 of its 1,292 natures agree; every boss has a second source that agrees with it whole, but
SHF, which is new in 1.1.
"""

# Kaizo Dex changes.json "moves": the moves the hack puts in other moves' slots, as it lists them.
NEW_MOVES = {  # id: (type, power, accuracy, the move it replaces)
    "drill_run": ("ground", 80, 100, "horn_drill"),
    "earth_power": ("ground", 90, 100, "fissure"),
    "head_smash": ("rock", 150, 100, "skull_bash"),
    "wild_charge": ("electric", 90, 100, "spark"),
    "x_scissors": ("bug", 80, 100, "fury_cutter"),
    "draco_meteor": ("dragon", 120, 100, "eruption"),
    "force_palm": ("fighting", 60, 100, "arm_thrust"),
    "shadow_sneak": ("ghost", 40, 100, "astonish"),
    "flash_cannon": ("steel", 90, 100, "metal_sound"),
    "ice_shard": ("ice", 40, 100, "icicle_spear"),
}

# Kaizo Dex changes.json "stats", in its order: HP, Atk, Def, SpA, SpD, Spe.
STATS = {"sableye": [95, 125, 125, 65, 115, 20], "dusclops": [90, 100, 130, 60, 130, 25],
         "wailord": [160, 110, 64, 110, 110, 1], "ditto": [100] * 6, "houndoom": [75, 90, 50, 130, 80, 110]}


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    sp, mv, g = D["species"], D["moves"], D["g"]
    ch = D["types"]["chart"]
    bosses = {b["id"]: b for b in D["bosses"]}
    special = D["special"]

    def trainer_of(bid, starter=None, player=None):
        return next(v["trainer"] for v in bosses[bid]["variants"]
                    if v["player_starter"] == starter and (player is None or v.get("player") == player))

    def party(tid):
        return [(m["species"], m["level"]) for m in D["trainers"][tid]["party"]]

    def stats(s):
        b = sp[s]["base_stats"]
        return [b["hp"], b["atk"], b["def"], b["spa"], b["spd"], b["spe"]]

    def evo(a, b):
        return next((e for e in sp[a].get("evolutions", []) if e["to"] == b), {})

    def table(area, method):
        return next(({s["species"]: s["rate"] for s in m["species"]}, m) for e in D["enc"]
                    if e["area"] == area and e["variant"] == "default" for m in e["methods"] if m["method"] == method)

    fact("A hack over Emerald, version 1.1 (the recompilation's include/config.h: UPDATE1_1)",
         D["hack"] == ["emerald"] and g["hack"]["version"] == "1.1" and g["version_group"] == "emerald")
    fact("Gen 3 rules: no Fairy; the type decides physical or special (include/battle.h IS_TYPE_PHYSICAL), "
         "so Fire Punch is special and Shadow Ball physical",
         "fairy" not in ch and mv["fire_punch"]["category"] == "special" and mv["shadow_ball"]["category"] == "physical"
         and mv["drill_run"]["category"] == "physical")

    # Kaizo Dex changes.json
    fact("Kaizo Dex changes.json 'moves': ten new moves, each in an old move's slot, with its type, power and accuracy",
         all(m in mv and (mv[m]["type"], mv[m]["power"], mv[m]["accuracy"]) == (t, p, a) and old not in mv
             for m, (t, p, a, old) in NEW_MOVES.items()))
    fact("Kaizo Dex changes.json: Shadow Sneak and Ice Shard move first ('Priority move')",
         mv["shadow_sneak"]["priority"] == 1 and mv["ice_shard"]["priority"] == 1)
    fact("Kaizo Dex changes.json 'tms': TM08 Seismic Toss (was Bulk Up), TM32 Draco Meteor (was Double Team)",
         D["machines"]["tm08"]["move"] == "seismic_toss" and D["machines"]["tm32"]["move"] == "draco_meteor")
    fact("Kaizo Dex changes.json 'stats': Sableye, Dusclops, Wailord (Speed 1), Ditto (100s), Houndoom",
         all(stats(s) == v for s, v in STATS.items()))
    fact("Kaizo Dex changes.json 'abilities': Ditto Shadow Tag, Torchic Speed Boost/Blaze, Tyranitar Intimidate, "
         "Kyogre Pressure/Run Away",
         sp["ditto"]["abilities"] == ["shadow_tag"] and sp["torchic"]["abilities"] == ["speed_boost", "blaze"]
         and sp["tyranitar"]["abilities"] == ["intimidate"] and sp["kyogre"]["abilities"] == ["pressure", "run_away"])
    fact("Kaizo Dex changes.json 'abilities': a repeated ability is one (Voltorb 'Static', not Static/Static)",
         sp["voltorb"]["abilities"] == ["static"] and sp["bulbasaur"]["abilities"] == ["overgrow"])
    fact("Kaizo Dex changes.json 'evos': Kadabra at 55, Machoke at 50, Onix at 45, Seadra at 55, Pidgey at 16, Ponyta at 25",
         evo("kadabra", "alakazam").get("level") == 55 and evo("machoke", "machamp").get("level") == 50
         and evo("onix", "steelix").get("level") == 45 and evo("seadra", "kingdra").get("level") == 55
         and evo("pidgey", "pidgeotto").get("level") == 16 and evo("ponyta", "rapidash").get("level") == 25)

    # 1.1 against 1.0: the recompilation's UPDATE1_1 blocks, and the 1.0 ROM dump.
    fact("1.1 raises Pursuit to 50 (src/data/battle_moves.h, UPDATE1_1; the 1.0 ROM dump's moves.json has 40)",
         mv["pursuit"]["power"] == 50)
    fact("1.1 gives Skill Swap 1 PP (src/data/battle_moves.h, UPDATE1_1; 10 in 1.0)", mv["skill_swap"]["pp"] == 1)
    fact("1.1 has both Future Sight (Phoebe's Gardevoir, Kaizo Dex) and Hidden Power (Fighting), and no Snatch",
         "future_sight" in mv and "hidden_power_fighting" in mv and "snatch" not in mv
         and "future_sight" in D["trainers"]["phoebe"]["party"][3]["moves"])
    fact("Deoxys has its Attack Forme stats, 50/180/20/180/20/150 (src/pokemon.c; Kaizo Dex's Champion lists Deoxys-F)",
         stats("deoxys") == [50, 180, 20, 180, 20, 150])

    # Trainers: Kaizo Dex trainers.json (1.1) and nuzlocke.app leagues/emkaizo.txt.
    fact("Sidney leads with Tentacruel at 100 in 1.1 (Kaizo Dex); 1.0 led with Sableye (the ROM dump, nuzlocke.app e1)",
         party("sidney") == [("tentacruel", 100), ("jolteon", 100), ("tauros", 100), ("sableye", 100), ("machamp", 100),
                             ("houndoom", 100)])
    fact("Champion Steven: Metagross, Starmie, Jirachi, Mewtwo, Aerodactyl, Deoxys, all 100 (Kaizo Dex; nuzlocke.app c)",
         party(trainer_of("champion")) == [("metagross", 100), ("starmie", 100), ("jirachi", 100), ("mewtwo", 100),
                                           ("aerodactyl", 100), ("deoxys", 100)])
    rox = D["trainers"][trainer_of("roxanne")]["party"]
    fact("Roxanne: Nosepass 15, Lileep, Anorith, Relicanth, Shuckle 14, Lunatone 15; Anorith holds a Lum Berry and knows "
         "X-Scissors (Kaizo Dex, Rustboro Gym)",
         [(m["species"], m["level"]) for m in rox] == [("nosepass", 15), ("lileep", 14), ("anorith", 14), ("relicanth", 14),
                                                      ("shuckle", 14), ("lunatone", 15)]
         and rox[2]["held_item"] == "lum_berry" and "x_scissors" in rox[2]["moves"])
    fact("Wallace is fought in the Sootopolis Gym before Juan, both counted as the eighth gym (Kaizo Dex 'Leader #1 Wallace', "
         "'Leader #2 Juan'; nuzlocke.app 8a, 8b)",
         bosses["wallace_sootopolis_gym"]["gym"] == 8 and bosses["juan"]["badge"] == "rain"
         and bosses["wallace_sootopolis_gym"]["nzsav"] == "8a" and bosses["juan"]["nzsav"] == "8b"
         and bosses["wallace_sootopolis_gym"]["order"] < bosses["juan"]["order"]
         and party(trainer_of("wallace_sootopolis_gym"))[0] == ("kingdra", 76))
    fact("Red on Route 104: Eevee, Bulbasaur, Charmander, Squirtle, Pikachu at 9 (Kaizo Dex; nuzlocke.app red1); a mini-boss",
         party(trainer_of("red_route_104")) == [("eevee", 9), ("bulbasaur", 9), ("charmander", 9), ("squirtle", 9), ("pikachu", 9)]
         and bosses["red_route_104"]["kind"] == "mini_boss" and bosses["red_route_104"]["nzsav"] == "red1")
    fact("Red on Victory Road leads Ho-Oh 87 (Kaizo Dex)", party(trainer_of("red_victory_road"))[0] == ("ho_oh", 87))
    fact("Rivals by the player's character and starter: as May, Brendan's Route 103 Pokémon is the starter strong against "
         "yours (src/data/trainer_parties.h sParty_BrendanRoute103*)",
         party(trainer_of("rival_route_103", "treecko", "may")) == [("torchic", 5)]
         and party(trainer_of("rival_route_103", "torchic", "may")) == [("mudkip", 5)]
         and party(trainer_of("rival_route_103", "mudkip", "may")) == [("treecko", 5)])
    fact("Every rival battle carries nuzlocke.app's May id (r0 to r3); its Brendan ids (b0 to b3) import onto them",
         [bosses[b]["nzsav"] for b in ("rival_rustboro", "rival_route_110", "rival_route_119", "rival_lilycove")]
         == ["r0", "r1", "r2", "r3"])
    fact("1,288 of Kaizo Dex's 1,292 trainer natures agree with the game's formula (kaizo_xcheck); Phoebe's Gardevoir is Careful",
         D["trainers"]["phoebe"]["party"][3]["nature"] == "careful")

    # Wild tables: the hack's encounter sheet (the ROM dump's encounters.csv) and nuzlocke.app routes/emkaizo.txt.
    rates, _ = table("littleroot_town", "surf")
    fact("Littleroot Town surf: Squirtle 60, Totodile 30, Croconaw 5, Wartortle 5 (encounter sheet; nuzlocke.app)",
         rates == {"squirtle": 60, "totodile": 30, "croconaw": 5, "wartortle": 5})
    cave = next(l for l in D["locs"] if l["id"] == "cave_of_origin")
    fact("Cave of Origin: the hack links Ruby and Sapphire's B1F to B3F again (data/maps/CaveOfOrigin_1F warps), "
         "each with the sheet's table",
         {"cave_of_origin_unused_ruby_sapphire_map1", "cave_of_origin_unused_ruby_sapphire_map2",
          "cave_of_origin_unused_ruby_sapphire_map3"} <= set(cave["encounter_areas"]))
    _, m104 = table("route104", "super_rod")
    fact("Route 104's Super Rod: the game's Magikarp and Gyarados, with a note giving the sheet's Golduck, Whiscash and Seaking",
         "Whiscash" in m104.get("notes", "") and {s["species"] for s in m104["species"]} == {"magikarp", "gyarados"})

    # Gifts, statics and trades (the recompilation's map scripts and src/data/trade.h).
    st = {(x["species"], x["location"]) for x in special if x["type"] == "static" and x.get("level") == 100}
    fact("Celebi and Mewtwo at 100 in the Aqua Hideout; Entei, Raikou and Suicune at 100 in New Mauville (map scripts)",
         {("celebi", "aqua_hideout"), ("mewtwo", "aqua_hideout"), ("entei", "new_mauville"), ("raikou", "new_mauville"),
          ("suicune", "new_mauville")} <= st)
    fact("Steven gives Jirachi in place of Beldum, after the Champion (MossdeepCity_StevensHouse/scripts.inc)",
         any(x["type"] == "gift" and x.get("species") == "jirachi" and "flag:champion" in x["requires"] for x in special)
         and not any(x.get("species") == "beldum" for x in special))
    fact("In-game trades give Moltres, Zapdos and Articuno (src/data/trade.h)",
         {x["species"] for x in special if x["type"] == "trade"} >= {"moltres", "zapdos", "articuno"})
    return c
