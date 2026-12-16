"""Spot checks of well-known Scarlet and Violet facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_gen9.py or gen9_curated.py fails
validation. Sources (facts only): Bulbapedia's Gym Leader, Elite Four, Titan Pokémon, Team Star,
Tera Raid Battle, TM and version-exclusive pages, and PKHeX's tables of the games.
"""

BADGES = ["bug", "grass", "electric", "water", "normal", "ghost", "psychic", "ice"]
# Each Gym Leader's ace, its level and its Tera Type.
GYMS = [("katy", "teddiursa", 15, "bug"), ("brassius", "sudowoodo", 17, "grass"), ("iono", "mismagius", 24, "electric"),
        ("kofu", "crabominable", 30, "water"), ("larry", "staraptor", 36, "normal"), ("ryme", "toxtricity_low_key", 42, "ghost"),
        ("tulip", "florges", 45, "psychic"), ("grusha", "altaria", 48, "ice")]
TITANS = {"titan_stony_cliff": ("klawf", 16), "titan_open_sky": ("bombirdier", 20), "titan_lurking_steel": ("orthworm", 29),
          "titan_false_dragon": ("tatsugiri", 57)}
QUAKING = {"scarlet": "great_tusk", "violet": "iron_treads"}
# Bulbapedia, "Version-exclusive Pokémon": this version's, the other's. Armarouge and Ceruledge are left out: both
# evolve from Charcadet with an item, and the data does not model which version gives which armor.
EXCLUSIVE = {
    "scarlet": ({"larvitar", "drifloon", "stunky", "deino", "skrelp", "great_tusk", "flutter_mane", "koraidon"},
                {"bagon", "misdreavus", "gulpin", "clauncher", "dreepy", "iron_treads", "iron_bundle", "miraidon"}),
    "violet": ({"bagon", "misdreavus", "gulpin", "clauncher", "dreepy", "iron_treads", "iron_bundle", "miraidon"},
               {"larvitar", "drifloon", "stunky", "deino", "skrelp", "great_tusk", "flutter_mane", "koraidon"}),
}
SEAS = {"west_paldean_sea", "south_paldean_sea", "east_paldean_sea", "north_paldean_sea"}
RAID_GATES = {1: [], 2: [], 3: ["badges:3"], 4: ["badges:6"], 5: ["boss:ai_professor"], 6: ["boss:ai_professor"]}


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    g = D["g"]
    fact("Complete, version group scarlet_violet, Florian and Juliana, Generation IX, Paldea, the story order free",
         g["status"] == "complete" and g["version_group"] == "scarlet_violet" and g["generation"] == 9 and g["region"] == "paldea"
         and [p["id"] for p in g["players"]] == ["florian", "juliana"] and g.get("free_order") is True)
    fact("Eight badges in the recommended order, each won from its leader",
         [b["id"] for b in g["badges"]] == BADGES and all(b["boss"] for b in g["badges"]))
    fact("No HMs: the ride's five abilities, each after its Titan",
         list(g["field_moves"]) == ["dash", "swim", "high_jump", "glide", "climb"]
         and all(f["hm"] is None and len(f["requires"]) == 1 and f["requires"][0].startswith("boss:titan_") for f in g["field_moves"].values()))
    fact("Encounter conditions are biome, time and star rating; breeding is a picnic",
         g["mechanics"]["encounter_conditions"] == ["biome", "time", "stars"] and g["mechanics"]["breeding"]["location"] is None)

    ch = D["types"]["chart"]
    fact("Gen 6+ type chart: 18 types, Fairy beats Dragon", len(ch) == 18 and ch["fairy"]["dragon"] == 2 and ch["dragon"]["fairy"] == 0)
    mv = D["moves"]
    fact("Gen 9 moves: Tera Blast (Normal, 80), Make It Rain (Steel, 120), Salt Cure (Rock, 40), Kowtow Cleave (Dark, 85)",
         mv["tera_blast"]["type"] == "normal" and mv["tera_blast"]["power"] == 80 and mv["make_it_rain"]["type"] == "steel"
         and mv["make_it_rain"]["power"] == 120 and mv["salt_cure"]["type"] == "rock" and mv["salt_cure"]["power"] == 40
         and mv["kowtow_cleave"]["type"] == "dark" and mv["kowtow_cleave"]["power"] == 85)
    fact("Moves the games cut are not moves here (Return, Hidden Power, Pursuit, Max Flare)",
         not {"return", "hidden_power", "pursuit", "max_flare"} & set(mv))
    M = D["machines"]
    fact("171 TMs (TM001 Take Down to TM171 Tera Blast), no HMs or TRs",
         sum(k.startswith("tm") for k in M) == 171 and not any(k.startswith(("hm", "tr")) for k in M)
         and M["tm001"]["move"] == "take_down" and M["tm171"]["move"] == "tera_blast")

    S = D["species"]
    fact("Paldean forms: Wooper Poison/Ground, Tauros's Combat Breed Fighting; Clodsire from Paldean Wooper",
         S["wooper_paldea"]["types"] == ["poison", "ground"] and S["tauros_paldea_combat"]["types"] == ["fighting"]
         and S["wooper_paldea"]["evolutions"][0]["to"] == "clodsire")
    fact("Gen 9 starters: Sprigatito, Fuecoco, Quaxly; Meowscarada Grass/Dark, Skeledirge Fire/Ghost, Quaquaval Water/Fighting",
         g["starters"] == ["sprigatito", "fuecoco", "quaxly"] and S["meowscarada"]["types"] == ["grass", "dark"]
         and S["skeledirge"]["types"] == ["fire", "ghost"] and S["quaquaval"]["types"] == ["water", "fighting"])
    mine, theirs = EXCLUSIVE[game]
    fact("Version exclusives: " + ", ".join(sorted(mine)) + " here, not the other version's",
         all(S[s]["version_exclusive"] == game for s in mine) and not any(S[s]["obtainable"] for s in theirs))

    enc = D["enc"]
    tables = [m for e in enc for m in e["methods"]]
    locs = D["locs"].values() if isinstance(D["locs"], dict) else D["locs"]
    reqs = {l["id"]: l["requires"] for l in locs}
    fact("Every table sums to 100", all(sum(s["rate"] for s in m["species"]) == 100 for m in tables))
    fact("Wild tables are split by biome, approximate",
         all(m.get("approximate") for m in tables)
         and all(any(x.startswith("biome:") for x in m.get("conditions", [])) for m in tables if m["method"] in ("overworld", "overworld_water")))
    prairie = {s["species"] for e in enc if e["location"] == "south_province_area_one" for m in e["methods"]
               if m["method"] == "overworld" and m.get("conditions") == ["biome:prairie"] for s in m["species"]}
    fact("South Province (Area One)'s prairie: Lechonk, Fletchling, Hoppip, Tarountula", {"lechonk", "fletchling", "hoppip", "tarountula"} <= prairie)
    fact("The Paldean Seas need Swim", all(reqs[s] == ["field_move:swim"] for s in SEAS))
    fact("Area Zero opens once all three stories are done", reqs["area_zero"] == ["boss:nemona_champion", "boss:arven_lighthouse", "boss:penny"])
    raids = [m for m in tables if m["method"] == "tera_raid"]
    fact("Tera Raid Battles: one table per star rating, 3★ after three badges, 4★ after six, 5★ and 6★ after the ending",
         sorted(int(m["conditions"][0][6:]) for m in raids) == [1, 2, 3, 4, 5, 6]
         and all(m["requires"] == RAID_GATES[int(m["conditions"][0][6:])] for m in raids))
    tms = {p["item"] for p in D["placements"] if p["item"].startswith("tm")}
    fact("Over 160 of the 171 TMs have a place or a boss's recipe", len(tms) > 160)

    sp = {x["id"]: x for x in D["special"]}
    st = sp["starter"]
    fact("Starters Sprigatito, Fuecoco, Quaxly at Lv5 in Cabo Poco",
         st["species_options"] == ["sprigatito", "fuecoco", "quaxly"] and st["level"] == 5 and st["location"] == "cabo_poco")
    trades = {x["id"]: (x["location"], x["requested_species"], x["level"]) for x in D["special"] if x["type"] == "trade"}
    fact("In-game trades: Flabébé for Snom (Cortondo), Pincurchin for Haunter (Levincia), Paldean Wooper for Wooper (Cascarrafa)",
         trades == {"trade_snom": ("cortondo", "flabebe", 10), "trade_haunter": ("levincia", "pincurchin", 25),
                    "trade_wooper": ("cascarrafa", "wooper_paldea", 18)})
    fixed = {s["species"] for e in enc for m in e["methods"] if m["method"] in ("fixed", "fixed_tera") for s in m["species"]}
    fact("Fixed spawns hold no starter or Gimmighoul, the trade towns have no wild table, and the chests are 17 statics",
         not fixed & (set(g["starters"]) | {"gimmighoul"})
         and sum(x["id"].startswith("gimmighoul_") for x in D["special"]) == 17
         and not any(e["location"] in ("levincia", "cortondo", "cascarrafa") for e in enc))
    fact("The four Treasures of Ruin at Lv60", all(sp[r]["level"] == 60 for r in ("wo_chien", "chien_pao", "ting_lu", "chi_yu")))
    ride = "koraidon" if game == "scarlet" else "miraidon"
    fact(f"{ride.title()} Lv72 in Area Zero after the ending", sp["ride_legendary"]["species"] == ride and sp["ride_legendary"]["level"] == 72
         and "boss:ai_professor" in sp["ride_legendary"]["requires"])

    bosses = {b["id"]: b for b in D["bosses"]}
    T = D["trainers"]

    def ace(bid, i=0):
        p = T[bosses[bid]["variants"][i]["trainer"]]["party"]
        m = max(p, key=lambda m: m["level"])
        return m["species"], m["level"], m.get("tera_type")

    for leader, sp_, lv, tera in GYMS:
        fact(f"{leader.title()}'s ace is {sp_} Lv{lv}, Tera {tera.title()}; it sets the cap",
             ace(leader) == (sp_, lv, tera) and bosses[leader]["level_cap"] == lv)
    for bid, (sp_, lv) in {**TITANS, "titan_quaking_earth": (QUAKING[game], 45)}.items():
        fact(f"The {bid[6:].replace('_', ' ').title()} Titan is {sp_} Lv{lv}", bosses[bid]["kind"] == "titan" and ace(bid)[:2] == (sp_, lv))
    fact("Nemona battles before the third, fifth and seventh Gym, whichever they are",
         [bosses[b].get("before_gym") for b in ("nemona_third_gym", "nemona_fifth_gym", "nemona_seventh_gym")] == [3, 5, 7])
    fact("Nemona's teams follow the player's starter", all(len(bosses[b]["variants"]) == 3 for b in bosses if b.startswith("nemona_")))
    fact("Clavell needs all five Team Star bases; Arven's last battle all five Titans",
         bosses["clavell"]["requires"] == [f"boss:{b}" for b in ("giacomo", "mela", "atticus", "ortega", "eri")]
         and bosses["arven_lighthouse"]["requires"] == [f"boss:titan_{t}" for t in
                                                        ("stony_cliff", "open_sky", "lurking_steel", "quaking_earth", "false_dragon")])
    fact("The Champion Assessment needs eight badges; Geeta's ace Glimmora Lv62, Tera Rock",
         bosses["rika"]["requires"] == ["badges:8"] and ace("geeta") == ("glimmora", 62, "rock"))
    fact("Every boss but the AI professor has a nuzlocke.app id",
         all(b.get("nzsav") for k, b in bosses.items() if k != "ai_professor"))
    fact("The ruleset hints cover Tera Raid Battles and the Exp. Share",
         any("Tera Raid" in h for h in g.get("rule_hints", [])) and any("Exp. Share" in h for h in g.get("rule_hints", [])))
    return c
