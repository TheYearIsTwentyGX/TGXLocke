"""Spot checks for Pokémon Unbound (Expert) and its Difficult and Insane variants, run by validate.py.

The data is built by unbound_build.py. Each check names the source that states the fact, pinned in
sources.lock.json (``unbound``):

- "LEVEL CAPS": the 2.1.1.1 Trainers Documentation, LEVEL CAPS tab.
- "<Difficulty> sheet": that difficulty's boss documentation (Gym Leaders, Rival, Pokemon League tabs).
- "Guide": the Location Guide v2.1.1.1 (Grass & Cave, Gift & Static, In-game trades & Game Corner, TM & HM).
- "CFRU" / "DPE": Skeli789's engine and species repositories at the pinned commits.
- "nuzlocke.app": domtronn/nuzlocke.data's ``leagues/unbound.txt``.

unbound_xcheck.py compares the sources wholesale at build time; these pin facts so a regression in
the builder fails validation.
"""

CAPS = {"mirskle": 20, "vega": 26, "alice": 32, "mel": 36, "maxima": 40, "galavan": 45, "big_mo": 52, "tessy": 57,
        "benjamin": 61, "jax": 75}


def _land(D, location, cond=None):
    out = {}
    for e in D["enc"]:
        if e["location"] == location:
            for m in e["methods"]:
                if m["method"] == "land" and m.get("conditions", []) == (cond or []):
                    for s in m["species"]:
                        out[s["species"]] = out.get(s["species"], 0) + s["rate"]
    return out


def _party(D, boss_id, starter=None):
    b = next(b for b in D["bosses"] if b["id"] == boss_id)
    v = next((v for v in b["variants"] if v.get("player_starter") == starter), b["variants"][0])
    return [(m["species"], m["level"]) for m in D["trainers"][v["trainer"]]["party"]]


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    sp, mv, g = D["species"], D["moves"], D["g"]
    bosses = {b["id"]: b for b in D["bosses"]}
    ch = D["types"]["chart"]
    diff = {"unbound": "expert", "unbound_difficult": "difficult", "unbound_insane": "insane"}[game]

    fact("A preview hack over FireRed in Borrius: per-move split, Gen 6 chart, 1.5x crits, 252 EVs",
         g["status"] == "preview" and D["hack"][0] == "firered" and g["region"] == "borrius"
         and {k: g["mechanics"].get(k) for k in ("category_split", "type_chart", "crit_multiplier", "max_ev")}
         == {"category_split": "per_move", "type_chart": "gen6_plus", "crit_multiplier": 1.5, "max_ev": 252})
    fact("Level caps (LEVEL CAPS, Difficult/Expert/Insane column): Mirskle 20, Vega 26, Alice 32, Mel 36, Maxima 40, "
         "Galavan 45, Big Mo 52, Tessy 57, Benjamin 61, Elite Four 75",
         all(bosses[b]["enforced_level_cap"] == cap for b, cap in CAPS.items())
         and all(bosses[b]["enforced_level_cap"] == 75 for b in ("moleman", "elias", "arabella", "penny")))
    fact("Eight gyms in order Mirskle, Vega, Alice, Mel, Galavan, Big Mo, Tessy, Benjamin",
         [b["id"] for b in g["badges"]] == ["mirskle", "vega", "alice", "mel", "galavan", "big_mo", "tessy", "benjamin"]
         and all(bosses[b["id"]]["badge"] == b["id"] for b in g["badges"]))
    if diff == "expert":
        fact("Expert Mirskle (Expert sheet, Gym Leaders :5-6): Floette 19, Gloom 21, Weedle 17, Comfey 18, a double battle",
             _party(D, "mirskle") == [("floette", 19), ("gloom", 21), ("weedle", 17), ("comfey", 18)]
             and D["trainers"]["mirskle"]["double_battle"])
        fact("Expert rival at Frozen Heights (Expert sheet, Rival :1-6): Larvitar 17 if you chose Gible, Gible if Beldum, "
             "Beldum if Larvitar",
             _party(D, "rival_frozen_heights", "gible") == [("larvitar", 17)]
             and _party(D, "rival_frozen_heights", "beldum") == [("gible", 17)]
             and _party(D, "rival_frozen_heights", "larvitar") == [("beldum", 17)])
        fact("Expert boss ids carry nuzlocke.app's _exp suffix (nuzlocke.app: --1_exp, --c_exp, --mb1_exp)",
             bosses["mirskle"]["nzsav"] == "1_exp" and bosses["jax"]["nzsav"] == "c_exp" and bosses["maxima"]["nzsav"] == "mb1_exp")
        fact("Expert Champion Jax (Expert sheet, Pokemon League): six Pokémon at level 76 or below",
             len(_party(D, "jax")) == 6 and max(lv for _, lv in _party(D, "jax")) == 76)
    if diff == "difficult":
        fact("Difficult rival at Frozen Heights (Difficult sheet, Rival; nuzlocke.app --r1): Larvitar 10 if you chose Gible",
             _party(D, "rival_frozen_heights", "gible") == [("larvitar", 10)])
        fact("Difficult boss ids are nuzlocke.app's plain ones (--1, --c, --sh1)",
             bosses["mirskle"]["nzsav"] == "1" and bosses["jax"]["nzsav"] == "c" and bosses["marlon_cinder_volcano"]["nzsav"] == "sh1")
        fact("Difficult Mirskle (Difficult sheet, Gym Leaders): three Pokémon, Floette, Gloom and Weedle",
             [s for s, _ in _party(D, "mirskle")] == ["floette", "gloom", "weedle"])
    if diff == "insane":
        fact("Insane has no nuzlocke.app ids (nuzlocke.app knows Difficult and Expert only)", all("nzsav" not in b for b in D["bosses"]))
        fact("Insane Champion Jax (Insane sheet, Pokemon League): Rayquaza, Kartana and Magnezone among six",
             {"rayquaza", "kartana", "magnezone"} <= {s for s, _ in _party(D, "jax")} and len(_party(D, "jax")) == 6)
        fact("Insane rival at Frozen Heights (Insane sheet, Rival): level 18", _party(D, "rival_frozen_heights", "gible")[0][1] == 18)
    if diff != "expert":
        return c

    special = {x["id"]: x for x in D["special"]}
    locs = {l["id"]: l for l in D["locs"]}
    fact("Starters Larvitar, Gible and Beldum, from Professor Log in Frozen Heights (Guide; DPE)",
         g["starters"] == ["larvitar", "gible", "beldum"] and special["starter"]["location"] == "frozen_heights")
    fact("Route 1 (Guide, Grass & Cave): Snorunt, Vanillite, Delibird and Minior", set(_land(D, "route_1")) == {"snorunt", "vanillite", "delibird", "minior"})
    fact("Route 2 by day has Pikipek and Patrat, by night Hoothoot and Rattata (Guide; the ROM's tables)",
         {"pikipek", "patrat"} <= set(_land(D, "route_2", ["time:day"])) and {"hoothoot", "rattata"} <= set(_land(D, "route_2", ["time:night"])))
    fact("Route 6 has a morning table with Kricketot (CFRU wild_encounter_tables.c, sRoute6_LandMonsMorning)",
         "kricketot" in _land(D, "route_6", ["time:morning"]) and "sunkern" not in _land(D, "route_6", ["time:morning"]))
    fact("Poochyena swarms on Route 2, half the grass encounters (CFRU gSwarmTable; SWARM_CHANCE 50)",
         _land(D, "route_2", ["swarm:poochyena"]).get("poochyena") == 50)
    fact("Thundercap Mt. has two swarms, Joltik and Ferroseed (CFRU gSwarmTable)",
         all(_land(D, "thundercap_mountain", [f"swarm:{s}"]) for s in ("joltik", "ferroseed")))
    fact("Route 3 raid dens include Pelipper (CFRU raid_encounters.h, sRoute3Raids3Star)",
         any(m["method"] == "raid" and any(s["species"] == "pelipper" for s in m["species"])
             for e in D["enc"] if e["location"] == "route_3" for m in e["methods"]))
    fact("Route 17's seabed needs Dive (Guide, Surfing: Underwater)",
         all("field_move:dive" in m["requires"] for e in D["enc"] if e["area"] == "underwater_route_17" for m in e["methods"]))
    fact("Leech Fang, Unbound's own move: Bug, 80 power, physical (CFRU battle_moves.c)",
         (mv["leech_fang"]["type"], mv["leech_fang"]["power"], mv["leech_fang"]["category"]) == ("bug", 80, "physical"))
    fact("Unbound's move changes: Fly 100, Snore 80, Smog 100% accurate (CFRU battle_moves.c, #ifdef UNBOUND)",
         mv["fly"]["power"] == 100 and mv["snore"]["power"] == 80 and mv["smog"]["accuracy"] == 100)
    fact("Fairy: Steel resists it, it hits Dragon for double (CFRU type_tables.h)", ch["fairy"]["steel"] == 0.5 and ch["fairy"]["dragon"] == 2.0)
    fact("Per-species ability names: Rayquaza's Air Lock, Medicham's Pure Power, Persian's Nine Lives (CFRU ability_util.c)",
         "air_lock" in sp["rayquaza"]["abilities"] and "pure_power" in sp["medicham"]["abilities"] and "nine_lives" in sp["persian"]["abilities"])
    fact("120 TMs and 8 HMs; HM05 is Dive and HM08 Rock Climb (DPE TM_Tutor_Tables.c)",
         sum(1 for m in D["machines"].values() if m["kind"] == "tm") == 120 and
         {m["number"]: m["move"] for m in D["machines"].values() if m["kind"] == "hm"}.get(5) == "dive"
         and {m["number"]: m["move"] for m in D["machines"].values() if m["kind"] == "hm"}.get(8) == "rock_climb")
    tm = {m["item"]: m["move"] for m in D["machines"].values()}
    fact("Garchomp learns Earthquake by TM and Outrage from a tutor; Magikarp learns no TM (DPE tm_compatibility, tutor_compatibility)",
         "earthquake" in {tm[i] for i in D["learn"]["garchomp"]["machines"]} and "outrage" in D["learn"]["garchomp"]["tutor"]
         and not D["learn"]["magikarp"]["machines"])
    fact("Sylveon: friendship while knowing a Fairy move; Magnezone: level up in Thundercap Mt. (DPE Evolution Table.c)",
         any(e["to"] == "sylveon" and e.get("condition") == "knows_type_fairy" for e in sp["eevee"]["evolutions"])
         and any(e["to"] == "magnezone" and e.get("condition") == "at_thundercap_mountain" for e in sp["magneton"]["evolutions"]))
    fact("Unbound's own forms: Alolan Exeggcute evolves into Alolan Exeggutor (DPE)",
         "exeggcute_alola" in sp and any(e["to"] == "exeggutor_alola" for e in sp["exeggcute_alola"]["evolutions"]))
    fact("Dresco Town trade: send Alolan Sandshrew, get Ducklett (Guide, In-game trades)",
         any(x["type"] == "trade" and x["species"] == "ducklett" and x["requested_species"] == "sandshrew_alola" and x["location"] == "dresco_town"
             for x in D["special"]))
    fact("Dehara Game Corner: Porygon for 9,999 coins (Guide, Game Corner)",
         any(x["type"] == "game_corner" and x["species"] == "porygon" and x["cost"]["coins"] == 9999 for x in D["special"]))
    fact("Unova starters on Route 5 (Guide, Gift & Static)", special["unova_starter"]["species_options"] == ["snivy", "tepig", "oshawott"]
         and special["unova_starter"]["location"] == "route_5")
    fact("HM03 Surf on Route 12 after Maxima (Guide, TM & HM)",
         any(p["item"] == "hm03" and p["location"] == "route_12" and "boss:maxima" in p["requires"] for p in D["placements"]))
    fact("TM04 Calm Mind is sold in Fallshore City for 10,000 (Guide, TM & HM)",
         any(p["item"] == "tm04" and p["location"] == "fallshore_city" and p["method"] == "mart" and p.get("price") == 10000 for p in D["placements"]))
    fact("Route 13 is at sea: it needs Surf", "field_move:surf" in locs["route_13"]["requires"])
    fact("The post-game opens with the Hall of Fame: Tomb of Borrius needs the Champion", "flag:champion" in locs["tomb_of_borrius"]["requires"])
    return c
