"""Spot checks of well-known Ruby, Sapphire and Emerald facts, run by validate.py.

Each fact is checked against the generated data, so a regression in the Hoenn readers or
the curated tables fails validation. Sources: the decomps themselves where a fact can be
read there, otherwise Bulbapedia's location and walkthrough pages.
"""

RIVAL_COUNTER = {"treecko": "torchic", "torchic": "mudkip", "mudkip": "treecko"}
EXCLUSIVES = {
    "ruby": {"seedot", "nuzleaf", "shiftry", "mawile", "zangoose", "solrock", "groudon"},
    "sapphire": {"lotad", "lombre", "ludicolo", "sableye", "seviper", "lunatone", "kyogre"},
}


def spot_checks(game, D, check, land_species, all_wild):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    E = game == "emerald"
    special = [x for x in D["special"]]
    by_species = {}
    for x in special:
        if x.get("species"):
            by_species.setdefault(x["species"], []).append(x)
    bosses = {b["id"]: b for b in D["bosses"]}
    caps = {k: b["level_cap"] for k, b in bosses.items()}

    fact("Route 101 has Wurmple, Poochyena and Zigzagoon only", land_species(D, "route101") == {"wurmple", "poochyena", "zigzagoon"})
    st = next(x for x in special if x["type"] == "starter")
    fact("Starters are Treecko, Torchic, Mudkip at Lv5 on Route 101",
         st["species_options"] == ["treecko", "torchic", "mudkip"] and st["level"] == 5 and st["location"] == "route_101")

    feebas = [e for e in D["enc"] if e["variant"] == "feebas_tiles"]
    fact("Feebas: a Route 119 tile variant, every rod 100% Feebas Lv20-25 on 6 tiles at 50%",
         len(feebas) == 1 and feebas[0]["area"] == "route119"
         and feebas[0]["special_tiles"] == {"species": "feebas", "tiles": 6, "chance_percent": 50}
         and sorted(m["method"] for m in feebas[0]["methods"]) == ["good_rod", "old_rod", "super_rod"]
         and all(m["species"] == [{"species": "feebas", "rate": 100, "min_level": 20, "max_level": 25}] for m in feebas[0]["methods"]))
    fact("Feebas is in no default table", "feebas" not in all_wild(D))
    fact("Every Old Rod table is Magikarp and Tentacool/Goldeen only", all(
        {s["species"] for s in m["species"]} <= {"magikarp", "tentacool", "goldeen"}
        for e in D["enc"] if e["variant"] == "default" for m in e["methods"] if m["method"] == "old_rod"))

    fact("Roxanne's level cap is 15, Norman's 31", caps["roxanne"] == 15 and caps["norman"] == 31)
    if E:
        fact("Emerald: Juan is the 8th leader (cap 46), Wallace the Champion (58)",
             caps["juan"] == 46 and bosses["juan"]["badge"] == "rain" and bosses["champion"]["variants"][0]["trainer"] == "wallace"
             and caps["champion"] == 58 and "wallace" not in bosses)
    else:
        fact("Ruby/Sapphire: Wallace is the 8th leader (cap 43), Steven the Champion (58)",
             caps["wallace"] == 43 and bosses["wallace"]["badge"] == "rain" and bosses["champion"]["variants"][0]["trainer"] == "steven"
             and caps["champion"] == 58 and "juan" not in bosses)
    rival = bosses["rival_route_103"]["variants"]
    fact("Route 103 rival: 6 variants (starter x player), May's for Brendan and Brendan's for May, each leading the starter that beats yours",
         len(rival) == 6 and {(v["player_starter"], v["player"]) for v in rival}
         == {(s, p) for s in RIVAL_COUNTER for p in ("brendan", "may")}
         and all(D["trainers"][v["trainer"]]["name"] == {"brendan": "May", "may": "Brendan"}[v["player"]] for v in rival)
         and all(D["trainers"][v["trainer"]]["party"][-1]["species"] == RIVAL_COUNTER[v["player_starter"]] for v in rival))
    fact("Players are Brendan and May", [p["id"] for p in D["g"]["players"]] == ["brendan", "may"])
    fact("Elite Four is Sidney, Phoebe, Glacia, Drake", [b["id"] for b in D["bosses"] if b["kind"] == "elite_four"]
         == ["sidney", "phoebe", "glacia", "drake"])

    ex = {s for s, v in D["species"].items() if v["version_exclusive"] == game}
    if E:
        fact("Emerald has no counterpart and no version exclusives",
             D["g"]["counterpart"] is None and not any(v["version_exclusive"] for v in D["species"].values()))
    else:
        other = "sapphire" if game == "ruby" else "ruby"
        fact(f"Version exclusives are {game.capitalize()}'s", ex == EXCLUSIVES[game] and D["g"]["counterpart"] == other)
        fact(f"{other.capitalize()}'s exclusives are not obtainable here",
             all(not D["species"][s]["obtainable"] for s in EXCLUSIVES[other]))

    legend = {x["species"]: (x["location"], x["level"]) for x in special if x["type"] == "static" and x.get("legendary")}
    if E:
        fact("Emerald: Groudon Lv70 in Terra Cave, Kyogre Lv70 in Marine Cave, Rayquaza Lv70 on Sky Pillar",
             legend.get("groudon") == ("terra_cave", 70) and legend.get("kyogre") == ("marine_cave", 70)
             and legend.get("rayquaza") == ("sky_pillar", 70))
    else:
        mine, theirs = ("groudon", "kyogre") if game == "ruby" else ("kyogre", "groudon")
        fact(f"{mine.capitalize()} Lv45 in the Cave of Origin, no {theirs.capitalize()}; Rayquaza Lv70 post-game",
             legend.get(mine) == ("cave_of_origin", 45) and theirs not in legend
             and legend.get("rayquaza") == ("sky_pillar", 70) and "flag:champion" in by_species["rayquaza"][0]["requires"])
    fact("Regirock, Regice, Registeel Lv40 behind the Sealed Chamber", all(
        legend.get(s, (None, 0))[1] == 40 and "flag:regis_unlocked" in by_species[s][0]["requires"] for s in ("regirock", "regice", "registeel")))
    roam = {x["species"]: x for x in special if x["type"] == "roamer"}
    expect = {"emerald": {"latias", "latios"}, "ruby": {"latios"}, "sapphire": {"latias"}}[game]
    fact("Roaming Lati: " + " or ".join(sorted(expect)) + " at Lv40 after the Hall of Fame",
         set(roam) == expect and all(r["level"] == 40 and r["requires"] == ["flag:champion"] and len(r["roam_areas"]) > 10 for r in roam.values())
         and (not E or {r.get("choice_group") for r in roam.values()} == {"eon_roamer"}))

    trades = {x["species"]: x["requested_species"] for x in special if x["type"] == "trade"}
    if E:
        fact("Emerald trades: Seedot for Ralts, Plusle for Volbeat, Horsea for Bagon, Meowth for Skitty",
             trades == {"seedot": "ralts", "plusle": "volbeat", "horsea": "bagon", "meowth": "skitty"})
    else:
        fact("Ruby/Sapphire trades: Makuhita for Slakoth, Skitty for Pikachu, Corsola for Bellossom",
             trades == {"makuhita": "slakoth", "skitty": "pikachu", "corsola": "bellossom"})
    fact("Wynaut egg in Lavaridge, Castform Lv25 on Route 119, Beldum after the Hall of Fame",
         by_species["wynaut"][0]["type"] == "egg" and by_species["wynaut"][0]["location"] == "lavaridge_town"
         and by_species["castform"][0]["level"] == 25 and by_species["castform"][0]["location"] == "route_119"
         and "flag:champion" in by_species["beldum"][0]["requires"])
    fact("Claw and Root Fossils are one choice", {x["species"] for x in special if x.get("choice_group") == "desert_fossil"} == {"anorith", "lileep"})

    tutors = D["tutors"]
    if E:
        fact("Emerald: 10 one-time tutors and 20 Battle Frontier tutors for BP",
             sum(t["one_time"] for t in tutors) == 10 and sum(1 for t in tutors if t.get("cost", {}).get("bp")) == 20 and len(tutors) == 30)
    else:
        fact("Ruby/Sapphire have no move tutors", tutors == [])
    machines = [f"tm{n:02d}" for n in range(1, 51)] + [f"hm{n:02d}" for n in range(1, 9)]
    fact("Every TM and HM (HM08 Dive included) has a placement", all(any(p["item"] == m for p in D["placements"]) for m in machines))
    fact("Game Corner: TM32 Double Team for 1500 coins", any(
        p["item"] == "tm32" and p["method"] == "game_corner" and p["coins"] == 1500 for p in D["placements"]))

    areas = {a["id"]: a for l in D["locs"] for a in l["areas"]}
    fact("Shoal Cave ice room (Snorunt) needs Strength", "snorunt" in land_species(D, "shoal_cave_low_tide_ice_room")
         and "field_move:strength" in areas["shoal_cave_low_tide_ice_room"]["requires"])
    under = [e for e in D["enc"] if e["location"] == "route_124_underwater"]
    fact("Underwater Route 124: Clamperl and Relicanth, needs Dive", under and all(
        "field_move:dive" in m["requires"] and {"clamperl", "relicanth"} <= {s["species"] for s in m["species"]} for e in under for m in e["methods"]))
    fact("Field moves: Dive needs the Mind Badge, Waterfall the Rain Badge",
         D["g"]["field_moves"]["dive"]["badge"] == "mind" and D["g"]["field_moves"]["waterfall"]["badge"] == "rain"
         and D["g"]["field_moves"]["dive"]["hm"] == "hm08")
    if E:
        fact("Emerald Safari extension (northeast, southeast) opens at the Hall of Fame",
             all("flag:champion" in areas[a]["requires"] for a in ("safari_zone_northeast", "safari_zone_southeast"))
             and {"aipom", "teddiursa", "sunkern"} & land_species(D, "safari_zone_northeast"))
        alt = [e for e in D["enc"] if e["area"] == "altering_cave"]
        fact("Altering Cave: Zubat by default, 8 Mystery Gift variants",
             land_species(D, "altering_cave") == {"zubat"} and sum(e["variant"].startswith("mystery_gift_") for e in alt) == 8
             and all(e["requires"] == ["flag:event"] for e in alt if e["variant"] != "default"))
        fact("Emerald Deoxys has Speed Forme stats", D["species"]["deoxys"]["base_stats"]["spe"] == 180)
    else:
        fact("Ruby/Sapphire Deoxys has Normal Forme stats", D["species"]["deoxys"]["base_stats"]["atk"] == 150)
    fact("Treecko learns Absorb at 6", [6, "absorb"] in D["learn"]["treecko"]["level_up"])
    fact("Game status is complete, region Hoenn", D["g"]["status"] == "complete" and D["g"]["region"] == "hoenn")
    return c
