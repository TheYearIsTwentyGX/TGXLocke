"""Spot checks of well-known Platinum facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_platinum.py or the curated
tables fails validation. Sources: pokeplatinum itself where it states the fact (encounters.json,
trainer files, move data), otherwise Bulbapedia's location and walkthrough pages. The trainer
natures are the Gen 4 personality port (tgxdata/gen4_trainers.py), pinned against hand-worked PIDs.
"""

# Barry picks the starter that beats the player's.
BARRY = {"turtwig": "chimchar", "chimchar": "piplup", "piplup": "turtwig"}


def spot_checks(D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[platinum] spot check failed: {name}")

    g = D["g"]
    fact("Complete, version group platinum, Lucas and Dawn",
         g["status"] == "complete" and g.get("version_group") == "platinum" and [p["id"] for p in g["players"]] == ["lucas", "dawn"])
    fact("Badges in Platinum order (Fantina third)",
         [b["id"] for b in g["badges"]] == ["coal", "forest", "relic", "cobble", "fen", "mine", "icicle", "beacon"])

    r201 = next(e for e in D["enc"] if e["area"] == "route_201")
    land = {tuple(m.get("conditions", [])): {s["species"] for s in m["species"]} for m in r201["methods"] if m["method"] == "land"}
    fact("Route 201: Kricketot in the morning and at night, not by day",
         land[("time:morning",)] == {"starly", "bidoof", "kricketot"} and land[("time:day",)] == {"starly", "bidoof"}
         and land[("time:night",)] == {"starly", "bidoof", "kricketot"})
    fact("Route 201: Doduo swarm (National Dex), Nidoran on the Poké Radar, Growlithe in the FireRed slot",
         "doduo" in land[("swarm",)] and {"nidoran_m", "nidoran_f"} <= land[("radar",)] and "growlithe" in land[("dual_slot:firered",)]
         and all("item:poke_radar" in m["requires"] for m in r201["methods"] if m.get("conditions") == ["radar"])
         and all("flag:national_dex" in m["requires"] for m in r201["methods"] if m.get("conditions") == ["swarm"]))
    fact("Every land table's slots sum to 100 per condition set",
         all(sum(s["rate"] for s in m["slots"]) == 100 for e in D["enc"] for m in e["methods"] if m["method"] == "land"))

    st = next(x for x in D["special"] if x["type"] == "starter")
    fact("Starters are Turtwig, Chimchar, Piplup at Lv5 on Route 201",
         st["species_options"] == ["turtwig", "chimchar", "piplup"] and st["level"] == 5 and st["location"] == "route_201")

    bosses = {b["id"]: b for b in D["bosses"]}
    roark = D["trainers"]["leader_roark"]
    fact("Roark: Geodude 12, Onix 12, Cranidos 14 (cap 14)",
         [(m["species"], m["level"]) for m in roark["party"]] == [("geodude", 12), ("onix", 12), ("cranidos", 14)]
         and bosses["roark"]["level_cap"] == 14)
    fact("Cynthia's cap is 62 (Garchomp)", bosses["cynthia"]["level_cap"] == 62
         and any(m["species"] == "garchomp" and m["level"] == 62 for m in D["trainers"]["champion_cynthia"]["party"]))
    ok = True
    for v in bosses["rival_route_201"]["variants"]:
        ok &= D["trainers"][v["trainer"]]["party"][0]["species"] == BARRY[v["player_starter"]]
    fact("Barry's Route 201 starter beats the player's", ok and len(bosses["rival_route_201"]["variants"]) == 3)

    mv = D["moves"]
    fact("Gen 4 split: Bite, Fire Punch and Crunch physical; Shadow Ball special",
         mv["bite"]["category"] == "physical" and mv["fire_punch"]["category"] == "physical"
         and mv["crunch"]["category"] == "physical" and mv["shadow_ball"]["category"] == "special")
    ch = D["types"]["chart"]
    fact("Type chart (Gen 2-5): no Fairy; Steel resists Ghost and Dark", "fairy" not in ch and ch["ghost"]["steel"] == 0.5 and ch["dark"]["steel"] == 0.5)

    lv = {(x["species"], x["location"]): x["level"] for x in D["special"] if x.get("species")}
    fact("Giratina Lv47 in the Distortion World; Dialga and Palkia Lv70 at Spear Pillar",
         lv.get(("giratina", "distortion_world")) == 47 and lv.get(("dialga", "spear_pillar")) == 70 and lv.get(("palkia", "spear_pillar")) == 70)
    fact("Leafeon evolves near the Moss Rock", any(e["to"] == "leafeon" and e.get("condition") == "moss_rock" for e in D["species"]["eevee"]["evolutions"]))
    fact("HM03 (Surf) is a gift in Celestic Town", any(p["item"] == "hm03" and p["method"] == "gift" and p["location"] == "celestic_town"
                                                          for p in D["placements"]))

    # Trainers: every one, with the Gen 4 personality (TrainerData_BuildParty).
    fact("Roark's natures are Lax, Bold, Jolly; abilities Rock Head, Rock Head, Mold Breaker",
         [(m["nature"], m["ability"]) for m in roark["party"]] == [("lax", "rock_head"), ("bold", "rock_head"), ("jolly", "mold_breaker")])
    sp = D["species"]
    fixed = {0: "male", 254: "female", 255: None}
    fact("Over 500 trainers; every Pokémon has a nature, and a fixed-gender species keeps its gender",
         len(D["trainers"]) > 500 and all(m["nature"] for t in D["trainers"].values() for m in t["party"])
         and all(m["gender"] == fixed[sp[m["species"]]["gender_ratio_byte"]] for t in D["trainers"].values() for m in t["party"]
                 if sp[m["species"]]["gender_ratio_byte"] in fixed))

    # Special tables.
    r205 = next(e for e in D["enc"] if e["area"] == "route_205_south" and e["variant"] == "default")
    honey = {tuple(m.get("conditions", [])): {x["species"]: x["rate"] for x in m["species"]} for m in r205["methods"] if m["method"] == "honey_tree"}
    fact("Honey trees: Combee 36% and Heracross 1% on a normal tree; Munchlax 1% on a Munchlax tree",
         honey[()]["combee"] == 36 and honey[()]["heracross"] == 1 and honey[("munchlax_tree",)]["munchlax"] == 1)
    gm = next(e for e in D["enc"] if e["area"] == "great_marsh_1")
    daily = {tuple(m.get("conditions", [])): {x["species"] for x in m["species"]} for m in gm["methods"]}
    fact("Great Marsh daily Pokémon: Carnivine before the National Dex, Kangaskhan after",
         "carnivine" in daily[("daily:great_marsh",)] and "kangaskhan" in daily[("daily:great_marsh", "story:national_dex")]
         and "kangaskhan" not in daily[("daily:great_marsh",)])
    tg = next(e for e in D["enc"] if e["area"] == "trophy_garden")
    tgd = next(m for m in tg["methods"] if m.get("conditions") == ["daily:trophy_garden"])
    fact("Trophy Garden's 16 daily Pokémon (Eevee among them) need the National Dex",
         len(tgd["species"]) == 16 and any(x["species"] == "eevee" for x in tgd["species"]) and "flag:national_dex" in tgd["requires"])
    fb = next(e for e in D["enc"] if e["variant"] == "feebas_tiles")
    fact("Feebas: 4 tiles of Mt. Coronet B1F, Lv10-20 with any rod",
         fb["area"] == "mt_coronet_b1f" and fb["special_tiles"]["tiles"] == 4
         and {m["method"] for m in fb["methods"]} == {"old_rod", "good_rod", "super_rod"}
         and all(x["min_level"] == 10 and x["max_level"] == 20 for m in fb["methods"] for x in m["slots"]))

    # Specials.
    roam = {x["species"]: x for x in D["special"] if x["type"] == "roamer"}
    fact("Roamers: Mesprit and Cresselia Lv50, the Kanto birds Lv60 after the National Dex",
         roam["mesprit"]["level"] == 50 and roam["cresselia"]["level"] == 50
         and all(roam[b]["level"] == 60 and "flag:national_dex" in roam[b]["requires"] for b in ("articuno", "zapdos", "moltres")))
    trades = {x["species"]: x for x in D["special"] if x["type"] == "trade"}
    fact("Trades: Kazza the Abra for Machop in Oreburgh; Gaspar the Haunter for Medicham in Snowpoint",
         trades["abra"]["requested_species"] == "machop" and trades["abra"]["location"] == "oreburgh_city"
         and trades["haunter"]["requested_species"] == "medicham" and trades["haunter"]["location"] == "snowpoint_city")
    fos = {x["species"]: x for x in D["special"] if x["type"] == "fossil"}
    fact("Fossils revive at Lv20; only Cranidos and Shieldon before the National Dex",
         all(x["level"] == 20 for x in fos.values())
         and {s for s, x in fos.items() if "flag:national_dex" not in x["requires"]} == {"cranidos", "shieldon"})
    fact("Darkrai, Shaymin and Arceus are event-only and not obtainable",
         {x["species"] for x in D["special"] if x.get("event_only")} == {"darkrai", "shaymin", "arceus"}
         and not any(sp[x]["obtainable"] for x in ("darkrai", "shaymin", "arceus")))

    # Items and tutors.
    pl = D["placements"]
    fact("TM76 (Stealth Rock) from Roark", D["machines"]["tm76"]["move"] == "stealth_rock"
         and any(p["item"] == "tm76" and p.get("hint") == "Received TM76 from Roark" for p in pl))
    fact("Veilstone Department Store sells TM17 (Protect) for 2000",
         any(p["item"] == "tm17" and p["method"] == "mart" and p["area"] == "veilstone_store_3f" and p["price"] == 2000 for p in pl))
    fact("Game Corner: TM68 (Giga Impact) for 20000 coins, with the Coin Case",
         any(p["item"] == "tm68" and p["method"] == "game_corner" and p["coins"] == 20000 and "item:coin_case" in p["requires"] for p in pl))
    fact("Over 250 hidden items", sum(p["method"] == "hidden" for p in pl) > 250)
    fact("Route 212 tutor: Thunder Punch for 2 Red and 6 Blue Shards; Draco Meteor for Dragon types",
         any(t["move"] == "thunder_punch" and t["location"] == "route_212" and t["cost"] == {"red_shard": 2, "blue_shard": 6} for t in D["tutors"])
         and "draco_meteor" in D["learn"]["gible"].get("special_tutor", []))

    # Gates.
    locs = {l["id"]: l for l in D["locs"]}
    fact("Eterna Forest waits for Mars at Valley Windworks; Cycling Road for the Bicycle; Spear Pillar for Galactic HQ",
         "boss:mars_valley_windworks" in locs["eterna_forest"]["requires"] and "item:bicycle" in locs["route_206"]["requires"]
         and "boss:cyrus_galactic_hq" in locs["spear_pillar"]["requires"])
    fact("The Battle Zone needs the National Dex", all("flag:national_dex" in l["requires"] for l in D["locs"] if l["region"] == "battle_zone"))
    return c
