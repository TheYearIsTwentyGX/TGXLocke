"""Spot checks of well-known Sword and Shield facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_gen8.py or gen8_curated.py fails
validation. Sources (facts only): Bulbapedia's gym leader, rival, Champion Cup, Wild Area, move and
version-exclusive pages, and PKHeX's tables of the games.
"""

# Each gym leader's ace and its level: the level caps.
GYMS = {
    "sword": [("milo", "eldegoss", 20), ("nessa", "drednaw", 24), ("kabu", "centiskorch", 27), ("bea", "machamp", 36),
              ("opal", "alcremie", 38), ("gordie", "coalossal", 42), ("piers", "obstagoon", 46), ("raihan", "duraludon", 48)],
    "shield": [("milo", "eldegoss", 20), ("nessa", "drednaw", 24), ("kabu", "centiskorch", 27), ("allister", "gengar", 36),
               ("opal", "alcremie", 38), ("melony", "lapras", 42), ("piers", "obstagoon", 46), ("raihan", "duraludon", 48)],
}
BADGES = {"sword": ["grass", "water", "fire", "fighting", "fairy", "rock", "dark", "dragon"],
          "shield": ["grass", "water", "fire", "ghost", "fairy", "ice", "dark", "dragon"]}
# Hop picks the starter weak to yours.
WEAK_TO = {"grookey": "sobble", "scorbunny": "grookey", "sobble": "scorbunny"}
# Bulbapedia, "Version-exclusive Pokémon": this version's, the other's.
EXCLUSIVE = {
    "sword": ({"farfetchd_galar", "darumaka_galar", "deino", "jangmo_o", "stonjourner", "zacian"},
              {"ponyta_galar", "corsola_galar", "larvitar", "goomy", "eiscue", "zamazenta"}),
    "shield": ({"ponyta_galar", "corsola_galar", "larvitar", "goomy", "eiscue", "zamazenta"},
               {"farfetchd_galar", "darumaka_galar", "deino", "jangmo_o", "stonjourner", "zacian"}),
}
WILD_AREA = {"rolling_fields", "dappled_grove", "west_lake_axewell", "watchtower_ruins", "east_lake_axewell", "axews_eye",
             "south_lake_miloch", "giants_seat", "north_lake_miloch", "motostoke_riverbank", "bridge_field", "stony_wilderness",
             "dusty_bowl", "giants_mirror", "hammerlocke_hills", "giants_cap", "lake_of_outrage"}
NORTH = {"motostoke_riverbank", "bridge_field", "stony_wilderness", "dusty_bowl", "giants_mirror", "hammerlocke_hills", "giants_cap",
         "lake_of_outrage"}


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    g = D["g"]
    fact("Complete, version group sword_shield, Victor and Gloria, Generation VIII, Galar",
         g["status"] == "complete" and g["version_group"] == "sword_shield" and g["generation"] == 8 and g["region"] == "galar"
         and [p["id"] for p in g["players"]] == ["victor", "gloria"])
    fact("Eight badges in gym order, each won from its leader", [b["id"] for b in g["badges"]] == BADGES[game] and all(b["boss"] for b in g["badges"]))
    fact("No HMs: the Rotom Bike's Water Mode crosses water, after Hop's battle in Circhester",
         list(g["field_moves"]) == ["rotom_bike_water"] and g["field_moves"]["rotom_bike_water"]["requires"] == ["boss:hop_circhester"]
         and g["field_moves"]["rotom_bike_water"]["hm"] is None)

    ch = D["types"]["chart"]
    fact("Gen 6+ type chart: 18 types, Fairy beats Dragon", len(ch) == 18 and ch["fairy"]["dragon"] == 2 and ch["dragon"]["fairy"] == 0)
    mv = D["moves"]
    fact("Gen 8 moves: Pyro Ball (Fire, 120), Snipe Shot (Water, 80), Body Press (Fighting, 80)",
         mv["pyro_ball"]["type"] == "fire" and mv["pyro_ball"]["power"] == 120 and mv["snipe_shot"]["type"] == "water"
         and mv["snipe_shot"]["power"] == 80 and mv["body_press"]["type"] == "fighting" and mv["body_press"]["power"] == 80)
    fact("Max Moves and Z-Moves are not moves here (Max Flare, G-Max Wildfire, Breakneck Blitz)",
         not {"max_flare", "g_max_wildfire", "breakneck_blitz"} & set(mv))
    M = D["machines"]
    fact("100 TMs (TM00 Mega Punch to TM99 Breaking Swipe) and 100 TRs (TR00 Swords Dance to TR99 Body Press), no HMs",
         sum(k.startswith("tm") for k in M) == 100 and sum(k.startswith("tr") for k in M) == 100 and not any(k.startswith("hm") for k in M)
         and M["tm00"]["move"] == "mega_punch" and M["tm99"]["move"] == "breaking_swipe"
         and M["tr00"]["move"] == "swords_dance" and M["tr99"]["move"] == "body_press")

    S = D["species"]
    fact("19 Galarian forms, Galarian Zigzagoon Dark/Normal, Galarian Darmanitan Ice, Toxtricity Electric/Poison",
         sum(s["id"].endswith("_galar") for s in S.values()) == 19 and S["zigzagoon_galar"]["types"] == ["dark", "normal"]
         and S["darmanitan_galar"]["types"] == ["ice"] and S["toxtricity"]["types"] == ["electric", "poison"])
    fact("Gen 8 evolutions: Toxel by nature, Galarian Farfetch'd by critical hits, Galarian Yamask at the Dusty Bowl, Milcery once",
         {e["to"]: e.get("condition") for e in S["toxel"]["evolutions"]} == {"toxtricity": "nature_amped", "toxtricity_low_key": "nature_low_key"}
         and S["farfetchd_galar"]["evolutions"][0] == {"to": "sirfetchd", "method": "level", "condition": "critical_hits_3"}
         and S["yamask_galar"]["evolutions"][0]["to"] == "runerigus" and len(S["milcery"]["evolutions"]) == 1)
    mine, theirs = EXCLUSIVE[game]
    fact("Version exclusives: " + ", ".join(sorted(mine)) + " here, not the other version's",
         all(S[s]["version_exclusive"] == game for s in mine) and not any(S[s]["obtainable"] for s in theirs))

    enc = D["enc"]
    tables = [m for e in enc for m in e["methods"]]
    fact("Every table sums to 100", all(sum(s["rate"] for s in m["species"]) == 100 for m in tables))
    kinds = {l["id"]: l["kind"] for l in (D["locs"].values() if isinstance(D["locs"], dict) else D["locs"])}
    fact("The Wild Area is split into its 17 zones, each its own place", {k for k, v in kinds.items() if v == "wild_area"} == WILD_AREA)
    reqs = {l["id"]: l["requires"] for l in (D["locs"].values() if isinstance(D["locs"], dict) else D["locs"])}
    fact("The north of the Wild Area waits for the Fire Badge (Hammerlocke)", all("badge:fire" in reqs[p] for p in NORTH)
         and not any("badge:fire" in reqs[p] for p in WILD_AREA - NORTH))
    fact("Water tables need the Rotom Bike's Water Mode",
         all("field_move:rotom_bike_water" in m["requires"] for m in tables if m["method"] in ("overworld_water", "wanderer_water")))
    fact("Weather tables: no sandstorm or blizzard before Hammerlocke, fog only after the Hall of Fame",
         all("badge:fire" in m["requires"] or "badge:fire" in reqs[e["location"]] for e in enc for m in e["methods"]
             if {"weather:sandstorm", "weather:snowstorm"} & set(m.get("conditions", [])))
         and all("flag:champion" in m["requires"] for m in tables if "weather:fog" in m.get("conditions", [])))
    raids = [m for m in tables if m["method"] == "max_raid"]
    fact("Max Raid dens are their own approximate tables by star rating, 5★ after the Dragon Badge",
         raids and all(m.get("approximate") and len(m["conditions"]) == 1 and m["conditions"][0].startswith("stars:") for m in raids)
         and all("badge:dragon" in m["requires"] for m in raids if m["conditions"] == ["stars:5"]))
    rain = {s["species"] for e in enc if e["location"] == "rolling_fields" for m in e["methods"]
            if m["method"] == "land" and m.get("conditions") == ["weather:raining"] for s in m["species"]}
    fact("Rolling Fields in the rain: " + ("Nuzleaf" if game == "sword" else "Lotad (not PokeAPI's Lombre)") + " and Wingull",
         {"nuzleaf" if game == "sword" else "lotad", "wingull"} <= rain and "lombre" not in rain)
    fact("Giant's Mirror has no surface-water table (PokeAPI's is the Dusty Bowl's)",
         not any(m["method"] == "overworld_water" for e in enc if e["location"] == "giants_mirror" for m in e["methods"]))
    tms = {p["item"] for p in D["placements"] if p["item"].startswith("tm")}
    fact("98 TMs have a place (TM14 Thunder Wave and TM80 Snatch only come from raids and the Watt Traders)", len(tms) == 98)

    sp = {x["id"]: x for x in D["special"]}
    st = sp["starter"]
    fact("Starters Grookey, Scorbunny, Sobble at Lv5 in Postwick",
         st["species_options"] == ["grookey", "scorbunny", "sobble"] and st["level"] == 5 and st["location"] == "postwick")
    cover = "zacian" if game == "sword" else "zamazenta"
    fact(f"{cover.title()} Lv70 after the Hall of Fame", sp[cover]["level"] == 70 and "flag:champion" in sp[cover]["requires"])
    fact("Toxel is the Route 5 Nursery's egg, Lv1", sp["toxel"]["level"] == 1 and sp["toxel"]["location"] == "route_5")

    bosses = {b["id"]: b for b in D["bosses"]}
    T = D["trainers"]

    def party(bid, i=0):
        return [(m["species"], m["level"]) for m in T[bosses[bid]["variants"][i]["trainer"]]["party"]]

    for leader, ace, lv in GYMS[game]:
        fact(f"{leader.title()}'s ace is {ace.title()} Lv{lv}, the cap", party(leader)[-1] == (ace, lv) and bosses[leader]["level_cap"] == lv)
    order = [b["id"] for b in D["bosses"]]
    fact("Gym leaders in badge order on the timeline", [x for x in order if x in {l for l, _, _ in GYMS[game]}] == [l for l, _, _ in GYMS[game]])
    fact("Hop's first team is Wooloo and the starter weak to yours",
         all({m["species"] for m in T[v["trainer"]]["party"]} == {"wooloo", WEAK_TO[v["player_starter"]]} for v in bosses["hop_postwick"]["variants"]))
    fact("Leon is last, Charizard Lv65 whatever your starter",
         order[-1] == "leon" and len(bosses["leon"]["variants"]) == 3 and all(
             T[v["trainer"]]["party"][-1]["species"] == "charizard" and T[v["trainer"]]["party"][-1]["level"] == 65 for v in bosses["leon"]["variants"]))
    fact("The finals and Rose come between the semi-finals and Leon",
         order.index("hop_semifinal") < order.index("raihan_final") < order.index("rose") < order.index("leon"))
    fact("Every boss has a nuzlocke.app id", all(b.get("nzsav") for b in bosses.values()))
    fact("The ruleset hints cover Max Raid dens and the Wild Area's zones",
         any("Max Raid" in h for h in g.get("rule_hints", [])) and any("Wild Area" in h for h in g.get("rule_hints", [])))
    return c
