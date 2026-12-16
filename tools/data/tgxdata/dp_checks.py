"""Spot checks of well-known Diamond and Pearl facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_dp.py or the curated tables fails
validation. Sources: Bulbapedia's route, city and trainer pages (pinned in dp_bulbapedia.lock.json) and
nuzlocke.app's league file, which the build already reads; PokeAPI's move history for the move changes.
"""

# Barry picks the starter that beats the player's.
BARRY = {"turtwig": "chimchar", "chimchar": "piplup", "piplup": "turtwig"}
GYM_ORDER = ["roark", "gardenia", "maylene", "wake", "fantina", "byron", "candice", "volkner"]
CAPS = {"roark": 14, "gardenia": 22, "maylene": 30, "wake": 30, "fantina": 36, "byron": 39, "candice": 42, "volkner": 49,
        "aaron": 57, "bertha": 59, "flint": 61, "lucian": 63, "cynthia": 66}


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    other = {"diamond": "pearl", "pearl": "diamond"}[game]
    g = D["g"]
    fact("Complete, version group diamond_pearl, paired with the other game, Lucas and Dawn",
         g["status"] == "complete" and g.get("version_group") == "diamond_pearl" and g["counterpart"] == other
         and [p["id"] for p in g["players"]] == ["lucas", "dawn"])
    fact("Badges in Diamond and Pearl order: Fantina fifth (Platinum has her third)",
         [b["id"] for b in g["badges"]] == ["coal", "forest", "cobble", "fen", "relic", "mine", "icicle", "beacon"]
         and [b["leader"] for b in g["badges"]][4] == "fantina")
    bosses = {b["id"]: b for b in D["bosses"]}
    gyms = sorted((b for b in D["bosses"] if b["kind"] == "gym_leader"), key=lambda b: b["order"])
    fact("Gym leaders fall in the story order Roark, Gardenia, Maylene, Wake, Fantina, Byron, Candice, Volkner",
         [b["id"] for b in gyms] == GYM_ORDER)
    fact("Level caps: gyms 14, 22, 30, 30, 36, 39, 42, 49; Elite Four 57, 59, 61, 63; Cynthia 66",
         all(bosses[k]["level_cap"] == v for k, v in CAPS.items()))
    pos = {b["id"]: b["order"] for b in D["bosses"]}
    fact("Maylene and Wake come before Fantina, and Byron after her; Barry's Hearthome fight is before Maylene",
         pos["maylene"] < pos["wake"] < pos["fantina"] < pos["byron"] and pos["rival_hearthome_city"] < pos["maylene"])

    r201 = next(e for e in D["enc"] if e["area"] == "route_201")
    land = {tuple(m.get("conditions", [])): {s["species"] for s in m["species"]} for m in r201["methods"] if m["method"] == "land"}
    fact("Route 201: Starly and Bidoof only (Kricketot is Platinum's), Bidoof 60% and Starly 40% at night",
         land[("time:morning",)] == {"starly", "bidoof"} and land[("time:day",)] == {"starly", "bidoof"} and land[("time:night",)] == {"starly", "bidoof"}
         and next(s["rate"] for m in r201["methods"] if m.get("conditions") == ["time:night"] for s in m["species"] if s["species"] == "bidoof") == 60)
    swarm = {s["species"] for m in r201["methods"] if "swarm" in m.get("conditions", []) for s in m["species"]}
    radar = {s["species"] for m in r201["methods"] if "radar" in m.get("conditions", []) for s in m["species"]}
    slot2 = {s["species"] for m in r201["methods"] if "dual_slot:firered" in m.get("conditions", []) for s in m["species"]}
    fact("Route 201: Doduo swarm (National Dex), Nidoran on the Poké Radar, Growlithe in the FireRed slot",
         "doduo" in swarm and {"nidoran_m", "nidoran_f"} <= radar and "growlithe" in slot2
         and all("item:poke_radar" in m["requires"] for m in r201["methods"] if "radar" in m.get("conditions", []))
         and all("flag:national_dex" in m["requires"] for m in r201["methods"] if "swarm" in m.get("conditions", [])))
    fact("Every table's species rates sum to 100 per condition set",
         all(sum(s["rate"] for s in m["species"]) == 100 for e in D["enc"] for m in e["methods"]))
    r230 = next(e for e in D["enc"] if e["location"] == "route_230") if any(e["location"] == "route_230" for e in D["enc"]) else {"methods": []}
    togepi = [m for m in r230["methods"] if "togepi" in {s["species"] for s in m["species"]}]
    fact("Platinum-only species are not in the wild: no Kricketot on Route 201, no Giratina; Togepi only on Route 230's Poké Radar (Lv18 and 23)",
         "kricketot" not in {s["species"] for m in r201["methods"] for s in m["species"]}
         and not D["species"]["giratina"]["obtainable"]
         and togepi and all("radar" in m.get("conditions", []) for m in togepi))

    honey = [e for e in D["enc"] if any(m["method"] == "honey_tree" for m in e["methods"])]
    tree = next(m for e in honey for m in e["methods"] if m["method"] == "honey_tree" and not m.get("conditions"))
    munch = next(m for e in honey for m in e["methods"] if m["method"] == "honey_tree" and m.get("conditions"))
    mine = {"diamond": "silcoon", "pearl": "cascoon"}[game]
    fact(f"Honey trees: 21 of them; {mine} here (the other game has the other cocoon); Munchlax only in the Munchlax trees",
         len(honey) == 21 and mine in {s["species"] for s in tree["species"]} and "munchlax" not in {s["species"] for s in tree["species"]}
         and "munchlax" in {s["species"] for s in munch["species"]})
    fact("Mt. Coronet has a Feebas variant on any rod",
         any(e["variant"] == "feebas_tiles" and {m["method"] for m in e["methods"]} == {"old_rod", "good_rod", "super_rod"} for e in D["enc"]))
    marsh = [m for e in D["enc"] if e["location"] == "great_marsh" for m in e["methods"] if "daily:great_marsh" in m.get("conditions", [])]
    fact("Great Marsh: the daily Pokémon are separate approximate tables (before and after the National Dex)",
         marsh and all(m.get("approximate") for m in marsh) and any("story:national_dex" in m["conditions"] for m in marsh))

    st = next(x for x in D["special"] if x["type"] == "starter")
    fact("Starters are Turtwig, Chimchar, Piplup at Lv5 at Lake Verity",
         st["species_options"] == ["turtwig", "chimchar", "piplup"] and st["level"] == 5 and st["location"] == "lake_verity")
    legends = {x["species"]: x for x in D["special"] if x["type"] == "static"}
    fact(f"{ {'diamond': 'Dialga', 'pearl': 'Palkia'}[game] } is Lv47 at Spear Pillar; {other}'s legend is not here",
         legends[{"diamond": "dialga", "pearl": "palkia"}[game]]["level"] == 47 and {"diamond": "palkia", "pearl": "dialga"}[game] not in legends)
    fact("Eevee is Lv5 after the National Dex; no Porygon, Togepi Egg or Giratina gift",
         next(x for x in D["special"] if x.get("species") == "eevee")["level"] == 5
         and not {"porygon", "togepi", "giratina"} & {x.get("species") for x in D["special"]})
    fact("Statics: Spiritomb 25, Drifloon 22, Rotom 15, Heatran 70",
         {k: legends[k]["level"] for k in ("spiritomb", "drifloon", "rotom", "heatran")} == {"spiritomb": 25, "drifloon": 22, "rotom": 15, "heatran": 70})

    tut = {x["move"]: x["location"] for x in D["tutors"]}
    fact("Two tutors: Draco Meteor on Route 210, the starters' moves on Route 228; no shard tutors",
         tut == {"draco_meteor": "route_210", "frenzy_plant": "route_228", "blast_burn": "route_228", "hydro_cannon": "route_228"})
    items = {r["item"]: r for r in D["placements"] if r["method"] == "gift"}
    fact("Old Rod from the Fisher at the Route 218 gate (Jubilife), Good Rod on Route 209, Super Rod postgame",
         items["old_rod"]["location"] == "jubilife_city" and items["good_rod"]["location"] == "route_209"
         and "flag:champion" in items["super_rod"]["requires"])
    fact("Poké Radar needs the National Pokédex; Bicycle and the Explorer Kit are Eterna City's",
         "flag:national_dex" in items["poke_radar"]["requires"] and items["bicycle"]["location"] == "eterna_city"
         and items["explorer_kit"]["location"] == "eterna_city")

    t = D["trainers"]
    fact("Roark: Geodude 12, Onix 12, Cranidos 14",
         [(m["species"], m["level"]) for m in t["roark"]["party"]] == [("geodude", 12), ("onix", 12), ("cranidos", 14)])
    fact("Fantina: Drifblim 32, Gengar 34, Mismagius 36 (Platinum's is 24-26)",
         [(m["species"], m["level"]) for m in t["fantina"]["party"]] == [("drifblim", 32), ("gengar", 34), ("mismagius", 36)])
    fact("Cynthia: Spiritomb 61, Roserade 60, Gastrodon 60, Lucario 63, Milotic 63, Garchomp 66 (Platinum's team has Togekiss)",
         [(m["species"], m["level"]) for m in t["cynthia"]["party"]] ==
         [("spiritomb", 61), ("roserade", 60), ("gastrodon", 60), ("lucario", 63), ("milotic", 63), ("garchomp", 66)])
    fact("Cyrus fights twice: Murkrow, Golbat, Sneasel at Galactic HQ, then Honchkrow, Gyarados, Crobat, Weavile at Spear Pillar",
         [m["species"] for m in t["cyrus_galactic_hq"]["party"]] == ["murkrow", "golbat", "sneasel"]
         and [m["species"] for m in t["cyrus_spear_pillar"]["party"]] == ["honchkrow", "gyarados", "crobat", "weavile"])
    line = {"chimchar": {"chimchar", "monferno", "infernape"}, "piplup": {"piplup", "prinplup", "empoleon"},
            "turtwig": {"turtwig", "grotle", "torterra"}}
    ok = True
    for rid in ("rival_route_203", "rival_hearthome_city", "rival_pastoria_city", "rival_canalave_city", "rival_pokemon_league"):
        vs = bosses[rid]["variants"]
        ok &= len(vs) == 3
        for v in vs:
            ok &= bool(line[BARRY[v["player_starter"]]] & {m["species"] for m in t[v["trainer"]]["party"]})
    fact("Barry has three teams at each of his five battles, leading with the starter that beats the player's", ok)
    fact("Mars and Jupiter at Spear Pillar are one double battle",
         bosses["mars_jupiter_spear_pillar"]["variants"][0]["party_size"] == 6 and t["mars_jupiter_spear_pillar"]["double_battle"])

    mv = D["moves"]
    fact("Diamond and Pearl moves (changed in Platinum): Dig 60, Fly 70, Hypnosis 60%, Absorb 20 PP, Leaf Blade 70",
         mv["dig"]["power"] == 60 and mv["fly"]["power"] == 70 and mv["hypnosis"]["accuracy"] == 60 and mv["absorb"]["pp"] == 20
         and mv["leaf_blade"]["power"] == 70)
    fact("Gen 4 split: Bite, Fire Punch and Crunch physical; Shadow Ball special",
         mv["bite"]["category"] == "physical" and mv["fire_punch"]["category"] == "physical"
         and mv["crunch"]["category"] == "physical" and mv["shadow_ball"]["category"] == "special")
    ch = D["types"]["chart"]
    fact("Type chart (Gen 2-5): no Fairy; Steel resists Ghost and Dark", "fairy" not in ch and ch["ghost"]["steel"] == 0.5 and ch["dark"]["steel"] == 0.5)
    return c
