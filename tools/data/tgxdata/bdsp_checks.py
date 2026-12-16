"""Spot checks of well-known Brilliant Diamond and Shining Pearl facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_bdsp.py or bdsp_curated.py fails
validation. Sources (facts only): Bulbapedia's route, Grand Underground, Ramanas Park, gym and trainer
pages (pinned in bdsp_bulbapedia.lock.json), PKHeX's tables of the games (``Encounters8b.cs``, the
FieldEncountTable dumps) and PokeAPI's move data.
"""

# Barry picks the starter that beats the player's.
BARRY = {"turtwig": "chimchar", "chimchar": "piplup", "piplup": "turtwig"}
GYM_ORDER = ["roark", "gardenia", "maylene", "wake", "fantina", "byron", "candice", "volkner"]
CAPS = {"roark": 14, "gardenia": 22, "maylene": 30, "wake": 30, "fantina": 36, "byron": 39, "candice": 42, "volkner": 49,
        "aaron": 57, "bertha": 59, "flint": 61, "lucian": 63, "cynthia": 66}
# The eight field moves are TMs 93-100 here; Diamond and Pearl had them as HMs.
FIELD_TMS = {"cut": 93, "fly": 94, "surf": 95, "strength": 96, "defog": 97, "rock_smash": 98, "waterfall": 99, "rock_climb": 100}
VERSION = {"brilliant_diamond": ("dialga", "palkia", "silcoon", "cascoon"),
           "shining_pearl": ("palkia", "dialga", "cascoon", "silcoon")}


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    other = {"brilliant_diamond": "shining_pearl", "shining_pearl": "brilliant_diamond"}[game]
    legend, not_legend, cocoon, not_cocoon = VERSION[game]
    g = D["g"]
    fact("Complete, Generation 8, version group brilliant_diamond_shining_pearl, paired with the other game, Lucas and Dawn",
         g["status"] == "complete" and g["generation"] == 8 and g.get("version_group") == "brilliant_diamond_shining_pearl"
         and g["counterpart"] == other and [p["id"] for p in g["players"]] == ["lucas", "dawn"])
    fact("Badges in Diamond and Pearl order: Fantina fifth",
         [b["id"] for b in g["badges"]] == ["coal", "forest", "cobble", "fen", "relic", "mine", "icicle", "beacon"]
         and [b["leader"] for b in g["badges"]][4] == "fantina")
    fm = g["field_moves"]
    fact("Field moves are TMs 93-100, each with its badge; there are no HMs",
         all(fm[k]["hm"] is None and f"item:tm{n}" in fm[k]["requires"] for k, n in FIELD_TMS.items())
         and not any(m["kind"] == "hm" for m in D["machines"].values()) and len(D["machines"]) == 100)

    bosses = {b["id"]: b for b in D["bosses"]}
    gyms = sorted((b for b in D["bosses"] if b["kind"] == "gym_leader"), key=lambda b: b["order"])
    fact("Gym leaders fall in the story order Roark, Gardenia, Maylene, Wake, Fantina, Byron, Candice, Volkner",
         [b["id"] for b in gyms] == GYM_ORDER)
    fact("Level caps: gyms 14, 22, 30, 30, 36, 39, 42, 49; Elite Four 57, 59, 61, 63; Cynthia 66",
         all(bosses[k]["level_cap"] == v for k, v in CAPS.items()))
    pos = {b["id"]: b["order"] for b in D["bosses"]}
    fact("Cyrus at Spear Pillar comes after Candice and before Volkner; the League comes last",
         pos["candice"] < pos["cyrus_spear_pillar"] < pos["volkner"] < pos["aaron"] < pos["cynthia"])

    r201 = next(e for e in D["enc"] if e["area"] == "route_201")
    land = {tuple(m.get("conditions", [])): {s["species"]: s["rate"] for s in m["species"]} for m in r201["methods"] if m["method"] == "land"}
    fact("Route 201: Starly and Bidoof 50/50 by day, Bidoof 60% at night; Doduo swarm, Nidoran on the Poké Radar",
         land[("time:day",)] == {"starly": 50, "bidoof": 50} and land[("time:night",)] == {"bidoof": 60, "starly": 40}
         and "doduo" in land[("time:day", "swarm")] and {"nidoran_m", "nidoran_f"} <= set(land[("time:day", "radar")]))
    fact("No dual-slot tables: the games have no GBA slot",
         not any(x.startswith("dual_slot:") for e in D["enc"] for m in e["methods"] for x in m.get("conditions", [])))
    fact("Every table's species rates sum to 100 per condition set",
         all(sum(s["rate"] for s in m["species"]) == 100 for e in D["enc"] for m in e["methods"]))

    gu = [e for e in D["enc"] if e["location"] == "grand_underground"]
    hide = [m for e in gu for m in e["methods"]]
    fact("Grand Underground: 18 Hideaways, every table a hideaway one that needs the Explorer Kit",
         len(gu) == 18 and hide and all(m["method"] == "hideaway" and "item:explorer_kit" in m["requires"] for m in hide))
    fact("Hideaways add Pokémon with Strength, Defog, the Icicle Badge, Waterfall and the National Pokédex",
         {c for m in hide for c in m.get("conditions", [])} ==
         {"story:strength", "story:defog", "story:icicle_badge", "story:waterfall", "story:national_dex", "rare"})
    fact("Hideaway levels run 16-63 (one badge to the Elite Four beaten)",
         min(s["min_level"] for m in hide for s in m["species"]) == 16 and max(s["max_level"] for m in hide for s in m["species"]) == 63)
    fact("Gible can be found in a Hideaway, not only in Wayward Cave",
         "gible" in {s["species"] for m in hide for s in m["species"]})

    honey = [e for e in D["enc"] if any(m["method"] == "honey_tree" for m in e["methods"])]
    tree = next(m for e in honey for m in e["methods"] if m["method"] == "honey_tree" and not m.get("conditions"))
    munch = next(m for e in honey for m in e["methods"] if m["method"] == "honey_tree" and m.get("conditions"))
    fact(f"Honey trees: 21 of them; {cocoon} here, not {not_cocoon}; Munchlax only in the Munchlax trees",
         len(honey) == 21 and cocoon in {s["species"] for s in tree["species"]} and not_cocoon not in {s["species"] for s in tree["species"]}
         and "munchlax" not in {s["species"] for s in tree["species"]} and "munchlax" in {s["species"] for s in munch["species"]})

    st = next(x for x in D["special"] if x["type"] == "starter")
    fact("Starters are Turtwig, Chimchar, Piplup at Lv5 at Lake Verity",
         st["species_options"] == ["turtwig", "chimchar", "piplup"] and st["level"] == 5 and st["location"] == "lake_verity")
    statics = {x["species"]: x for x in D["special"] if x["type"] == "static"}
    fact(f"{legend.capitalize()} is Lv47 at Spear Pillar; {not_legend.capitalize()} is not a static here",
         statics[legend]["level"] == 47 and statics[legend]["location"] == "spear_pillar" and not_legend not in statics)
    fact("Giratina is Lv70 at Turnback Cave after the Champion; Heatran and Regigigas Lv70 after the National Dex",
         statics["giratina"]["level"] == 70 and "flag:champion" in statics["giratina"]["requires"]
         and all(statics[k]["level"] == 70 and "flag:national_dex" in statics[k]["requires"] for k in ("heatran", "regigigas")))
    ramanas = [x for x in D["special"] if x.get("location") == "ramanas_park"]
    fact("Ramanas Park: legendaries at Lv70, each after the National Dex",
         len(ramanas) >= 10 and all(x["level"] == 70 and "flag:national_dex" in x["requires"] for x in ramanas))
    fossils = {x["species"]: x for x in D["special"] if x["type"] == "fossil"}
    fact("Fossils: Cranidos and Shieldon in both versions; the other regions' after Dialga or Palkia",
         {"cranidos", "shieldon"} <= set(fossils) and all("boss:cyrus_spear_pillar" not in fossils[k]["requires"] for k in ("cranidos", "shieldon"))
         and all("boss:cyrus_spear_pillar" in fossils[k]["requires"] for k in ("omanyte", "kabuto", "aerodactyl", "lileep", "anorith")))

    t = D["trainers"]
    fact("Roark: Geodude 12, Onix 12, Cranidos 14",
         [(m["species"], m["level"]) for m in t["roark"]["party"]] == [("geodude", 12), ("onix", 12), ("cranidos", 14)])
    fact("Cynthia: Spiritomb 61, Roserade 60, Gastrodon 60, Lucario 63, Milotic 63, Garchomp 66",
         [(m["species"], m["level"]) for m in t["cynthia"]["party"]] ==
         [("spiritomb", 61), ("roserade", 60), ("gastrodon", 60), ("lucario", 63), ("milotic", 63), ("garchomp", 66)])
    line = {"chimchar": {"chimchar", "monferno", "infernape"}, "piplup": {"piplup", "prinplup", "empoleon"},
            "turtwig": {"turtwig", "grotle", "torterra"}}
    ok = True
    for rid in ("rival_route_203", "rival_hearthome_city", "rival_pastoria_city", "rival_canalave_city", "rival_pokemon_league"):
        vs = bosses[rid]["variants"]
        ok &= len(vs) == 3
        for v in vs:
            ok &= bool(line[BARRY[v["player_starter"]]] & {m["species"] for m in t[v["trainer"]]["party"]})
    fact("Barry has three teams at each of his five battles, leading with the starter that beats the player's", ok)

    mv = D["moves"]
    fact("Generation 8 moves: Dig 80, Fly 90, Leaf Blade 90; Moonblast and Dazzling Gleam are Fairy; Return and Pursuit are gone",
         mv["dig"]["power"] == 80 and mv["fly"]["power"] == 90 and mv["leaf_blade"]["power"] == 90
         and mv["moonblast"]["type"] == "fairy" and mv["dazzling_gleam"]["type"] == "fairy"
         and "return" not in mv and "pursuit" not in mv)
    ch = D["types"]["chart"]
    fact("Type chart (Gen 6+): Fairy, which Dragon can't touch; Steel no longer resists Ghost or Dark",
         ch["dragon"]["fairy"] == 0 and ch["ghost"]["steel"] == 1 and ch["dark"]["steel"] == 1)
    return c
