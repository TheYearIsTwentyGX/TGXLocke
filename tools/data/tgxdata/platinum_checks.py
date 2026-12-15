"""Spot checks of well-known Platinum facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_platinum.py or the curated
tables fails validation. Sources: pokeplatinum itself where it states the fact (encounters.json,
trainer files, move data), otherwise Bulbapedia's location and walkthrough pages.
"""

# Barry picks the starter that beats the player's.
BARRY = {"turtwig": "chimchar", "chimchar": "piplup", "piplup": "turtwig"}


def spot_checks(D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[platinum] spot check failed: {name}")

    g = D["g"]
    fact("Preview status, version group platinum, Lucas and Dawn",
         g["status"] == "preview" and g.get("version_group") == "platinum" and [p["id"] for p in g["players"]] == ["lucas", "dawn"])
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
    return c
