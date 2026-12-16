"""Spot checks for Radical Red (Normal) and its Hardcore mode, run by validate.py.

The data is built from the Radical Red Pokédex (JwowSquared/Radical-Red-Pokedex, data.js) by
radred_build.py. Each check here cites the official v4.1 documents instead, the Google Sheets
pinned (and hashed, as CSV) under ``radical_red.sheets`` in sources.lock.json, so a fact holds in
two sources. References read ``<tab>:<line>`` of the cached CSV export:

- Locations: "Pokémon Locations & Raid Dens v4.1" (Grass & Caves, Statics & Special Pokemon,
  Gifts, Trades).
- Items: "TMs & HMs".
- Bosses: the Normal and Hardcore trainer documents (Trainer Order, Kanto Leaders, Rivals).

radred_xcheck.py compares the two sources wholesale at build time (wild tables, boss teams, ROM
stats and caps); these checks pin a few facts so a regression in the builder fails validation.
"""

STARTERS = [
    "bulbasaur", "chikorita", "treecko", "turtwig", "snivy", "chespin", "rowlet", "grookey", "sprigatito",
    "charmander", "cyndaquil", "torchic", "chimchar", "tepig", "fennekin", "litten", "scorbunny", "fuecoco",
    "squirtle", "totodile", "mudkip", "piplup", "oshawott", "froakie", "popplio", "sobble", "quaxly",
]

# Trainer Order (Normal doc :28-339, Hardcore doc :31-411), column LEVEL CAPS.
CAPS = {
    "normal": {"brock": 15, "misty": 27, "lt_surge": 34, "erika": 44, "sabrina": 59, "koga": 68, "blaine": 76, "clair": 81, "lorelei": 85},
    "hardcore": {"brock": 16, "misty": 28, "lt_surge": 36, "erika": 44, "sabrina": 59, "koga": 68, "blaine": 76, "clair": 81, "lorelei": 85},
}


def _land(D, location, cond):
    out = {}
    for e in D["enc"]:
        if e["location"] == location:
            for m in e["methods"]:
                if m["method"] == "land" and m.get("conditions", []) == cond:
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

    hardcore = game == "radical_red_hardcore"
    mode = "hardcore" if hardcore else "normal"
    sp, mv, g = D["species"], D["moves"], D["g"]
    bosses = {b["id"]: b for b in D["bosses"]}
    special = {x["id"]: x for x in D["special"]}
    ch = D["types"]["chart"]

    fact("A complete hack over FireRed with the per-move split, the Gen 6 chart and 252 EVs",
         g["status"] == "complete" and D["hack"][0] == "firered"
         and {k: g["mechanics"].get(k) for k in ("category_split", "type_chart", "max_ev")}
         == {"category_split": "per_move", "type_chart": "gen6_plus", "max_ev": 252})
    fact("27 starters, nine of each type, from Oak's lab", g["starters"] == STARTERS)
    fact(f"{len(sp)} species with Gen 9's, Paldea's and Hisui's forms (Terapagos, Ursaluna-Bloodmoon, Sneasel-Hisui)",
         len(sp) == 1188 and all(s in sp for s in ("terapagos", "ursaluna_bloodmoon", "sneasel_hisui", "meowscarada")))

    # Bosses: Trainer Order and the leader tabs, per mode.
    fact(f"{mode} caps from the official Trainer Order (Brock {CAPS[mode]['brock']}, Misty {CAPS[mode]['misty']}, "
         f"Lt. Surge {CAPS[mode]['lt_surge']} … Lorelei 85)",
         all(bosses[b]["enforced_level_cap"] == cap for b, cap in CAPS[mode].items()))
    if hardcore:
        fact("Hardcore Brock (Kanto Leaders, Hardcore doc :6-16): six Pokémon, Hippopotas 13 … Lileep 16, Varoom with Filter",
             _party(D, "brock") == [("hippopotas", 13), ("cacnea", 15), ("lunatone", 14), ("lileep", 16), ("archen", 14), ("varoom", 15)]
             and D["trainers"][bosses["brock"]["variants"][0]["trainer"]]["party"][5]["ability"] == "filter")
        fact("Hardcore boss ids carry nuzlocke.app's _hard suffix", bosses["brock"]["nzsav"] == "1_hard" and bosses["champion"]["nzsav"] == "ec_hard")
        return c
    fact("Brock (Kanto Leaders :5-6): Geodude-Alola 13, Varoom 13, Onix 14, Archen 12",
         _party(D, "brock") == [("geodude_alola", 13), ("varoom", 13), ("onix", 14), ("archen", 12)])
    fact("Rival on Route 22 takes the starter that beats yours: Squirtle against a Fire starter, with Starly (Rivals :3-8)",
         {s for s, _ in _party(D, "rival_route_22_early", "charmander")} >= {"squirtle", "starly"})
    fact("Every rival battle has a team for each of the 27 starters",
         all(sorted(v["player_starter"] for v in b["variants"]) == sorted(STARTERS) for b in D["bosses"] if b["kind"] == "rival" and b["id"].startswith("rival_")))
    fact("The Earth Badge is Clair's (Trainer Order :339)", next(b for b in g["badges"] if b["id"] == "earth")["boss"] == "clair")
    order = [b["id"] for b in sorted(D["bosses"], key=lambda b: b["order"])] if all("order" in b for b in D["bosses"]) else [t for t in g.get("timeline", []) if t in bosses]
    fact("Bosses follow the Trainer Order: Sabrina (:167) before Koga (:283), Blaine (:318), Clair (:339), Lorelei (:389)",
         order.index("sabrina") < order.index("koga") < order.index("blaine") < order.index("clair") < order.index("lorelei") < order.index("champion"))

    # Wild: Grass & Caves (:3-17 day, :18-30 night), column ROUTE 1.
    fact("Route 1 by day (Grass & Caves :6-17): Bidoof 20, Zigzagoon 20, Mienfoo 10, Yungoos 10, Pidgey 10, Smoliv 8, Pansear 2",
         _land(D, "route_1", ["time:day"]) == {"bidoof": 20, "zigzagoon": 20, "rattata": 10, "mienfoo": 10, "meowth": 10,
                                               "yungoos": 10, "pidgey": 10, "smoliv": 8, "pansear": 2})
    fact("Route 1 by night (Grass & Caves :20-30): Poochyena, Zigzagoon-Galar, Rattata-Alola, Scraggy, Meowth-Galar, Hoothoot",
         _land(D, "route_1", ["time:night"]) == {"poochyena": 20, "zigzagoon_galar": 20, "rattata_alola": 10, "scraggy": 10,
                                                 "meowth_galar": 10, "hoothoot": 10, "pidgey": 10, "seedot": 8, "pansear": 2})
    fact("Route 1 levels 2-4, Pidgey 3-5 (Grass & Caves :6-17)",
         all((s["min_level"], s["max_level"]) == ((3, 5) if s["species"] == "pidgey" else (2, 4))
             for e in D["enc"] if e["location"] == "route_1" for m in e["methods"] if m["method"] == "land" for s in m["species"]))
    fact("Raid dens are marked approximate", all(m.get("approximate") for e in D["enc"] for m in e["methods"] if m["method"] == "raid"))

    # Statics & Special Pokemon, Gifts, Trades.
    fact("Snorlax Lv45 on Routes 12 and 16, woken by the Poké Flute (Statics :5)",
         all(special[i]["level"] == 45 and "item:poke_flute" in special[i]["requires"] for i in ("snorlax_route_12", "snorlax_route_16")))
    fact("Articuno, Zapdos, Moltres Lv70 with their Galarian forms a day later (Statics :6-11)",
         all(special[b]["level"] == 70 and f"{b}_galar" in special[b]["species_options"] for b in ("articuno", "zapdos", "moltres"))
         and special["articuno"]["location"] == "seafoam_islands" and special["zapdos"]["location"] == "power_plant"
         and special["moltres"]["location"] == "safari_zone")
    fact("Mewtwo Lv70 in Cerulean Cave B1F after the Champion (Statics :12)",
         special["mewtwo"]["level"] == 70 and special["mewtwo"]["area"] == "cerulean_cave_b1f" and "flag:champion" in special["mewtwo"]["requires"])
    fact("Lapras Lv25 in Silph Co. after the rival (Gifts :29)",
         special["lapras_silph"]["level"] == 25 and "boss:rival_silph" in special["lapras_silph"]["requires"])
    fact("Kubfu Lv30 in Cerulean Cave (Gifts :37)", special["kubfu"]["species"] == "kubfu" and special["kubfu"]["level"] == 30)
    fact("Eevee Lv25 on the Celadon Mansion roof (Gifts :20)", special["eevee_celadon"]["level"] == 25 and special["eevee_celadon"]["location"] == "celadon_city")
    fact("Trades: Snom for Carnivine in Cerulean, Murkrow for Chatot in Celadon, Carbink for Eiscue (Trades :5, :10)",
         (special["trade_carnivine"]["requested_species"], special["trade_chatot"]["requested_species"], special["trade_eiscue"]["requested_species"])
         == ("snom", "murkrow", "carbink"))

    # TMs & HMs.
    fact("TM001 is Close Combat, in Cerulean Cave 2F (TMs & HMs :2)",
         D["machines"]["tm01"]["move"] == "close_combat"
         and any(p["item"] == "tm01" and p.get("area") == "cerulean_cave_2f" for p in D["placements"]))
    fact("TM003 Flip Turn from Misty's gym; HM03 Surf in the Safari Zone (TMs & HMs :4)",
         D["machines"]["tm03"]["move"] == "flip_turn" and D["machines"]["hm03"]["move"] == "surf"
         and any(p["item"] == "tm03" and p["location"] == "cerulean_city" for p in D["placements"])
         and any(p["item"] == "hm03" and p["location"] == "safari_zone" for p in D["placements"]))
    fact("TM001-120 and HM01-07, less TM107 Terrain Pulse and TM118 Steel Roller, which 'CANNOT BE FOUND' (TMs & HMs :111, :123)",
         all(f"tm{n:02d}" in D["machines"] for n in range(1, 100)) and all(f"hm{n:02d}" in D["machines"] for n in range(1, 8))
         and {f"tm{n}" for n in range(100, 121)} - set(D["machines"]) == {"tm107", "tm118"})
    fact("Abilities keep the hack's per-species names: Varoom's Filter, Cinderace's Libero (Kanto Leaders, Hardcore doc :11)",
         sp["varoom"]["abilities"] == ["overcoat", "filter"] and sp["cinderace"]["abilities"] == ["blaze", "libero"])

    # Types, moves, evolutions.
    fact("Gen 6 chart with Fairy: Dragon can't touch it, Steel no longer resists Ghost or Dark",
         ch["dragon"]["fairy"] == 0 and ch["fairy"]["dragon"] == 2 and ch["ghost"]["steel"] == 1 and ch["dark"]["steel"] == 1)
    fact("Clefairy is Fairy; Moonblast special, Play Rough physical, Shadow Ball special, Fire Punch physical",
         sp["clefairy"]["types"] == ["fairy"] and mv["moonblast"]["category"] == "special" and mv["play_rough"]["category"] == "physical"
         and mv["shadow_ball"]["category"] == "special" and mv["fire_punch"]["category"] == "physical")
    evo = {e["to"]: e for e in sp["pancham"]["evolutions"]}
    fact("Pancham evolves at 32 with a Dark type in the party; Toxel at 30 by nature",
         evo["pangoro"].get("condition") == "dark_type_in_party" and evo["pangoro"].get("level") == 32
         and {e.get("condition") for e in sp["toxel"]["evolutions"]} == {"nature_amped", "nature_low_key"})
    fact("nuzlocke.app's radred ids: Brock 1, Clair 8, Champion ec, rivals r1-r5",
         bosses["brock"]["nzsav"] == "1" and bosses["clair"]["nzsav"] == "8" and bosses["champion"]["nzsav"] == "ec"
         and [bosses[b]["nzsav"] for b in ("rival_oaks_lab", "rival_route_22_early", "rival_cerulean", "rival_silph", "rival_route_22_late")]
         == ["r1", "r2", "r3", "r4", "r5"])
    return c
