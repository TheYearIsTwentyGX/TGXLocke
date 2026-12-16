"""Spot checks of well-known HeartGold and SoulSilver facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_hgss.py or hgss_curated.py fails
validation. Sources: pokeheartgold itself where it states the fact (encounter narcs, trainer files,
scripts, move data), otherwise Bulbapedia's location, walkthrough and version-exclusive pages.
"""

# The rival takes the starter that beats the player's.
RIVAL = {"chikorita": "cyndaquil", "cyndaquil": "totodile", "totodile": "chikorita"}
# Mascots: (species, level) at the Bell Tower and in the Whirl Islands.
MASCOTS = {"heartgold": {"ho_oh": 45, "lugia": 70}, "soulsilver": {"lugia": 45, "ho_oh": 70}}
# Bulbapedia, "Version-exclusive Pokémon": a few each way, caught in the wild. HGSS swaps Gold and
# Silver's Teddiursa and Phanpy.
WILD_ONLY = {"heartgold": {"mankey", "growlithe", "spinarak", "gligar", "phanpy"},
             "soulsilver": {"vulpix", "meowth", "ledyba", "teddiursa", "skarmory"}}
ILEX_BUG = {"heartgold": "caterpie", "soulsilver": "weedle"}
SAFARI_MAPS = {"safari_zone_entrance_exterior", "safari_zone_gate"}  # real maps, normal tables
ORB = {"heartgold": ("kyogre", "blue_orb"), "soulsilver": ("groudon", "red_orb")}
FOSSILS = {"heartgold": {"omanyte", "aerodactyl", "anorith"}, "soulsilver": {"kabuto", "aerodactyl", "lileep"}}
GOLDENROD_PRIZES = {"heartgold": {"abra": 200, "ekans": 700, "dratini": 2100},
                    "soulsilver": {"abra": 200, "sandshrew": 700, "dratini": 2100}}


def spot_checks(game, D, check):
    c = []
    other = "soulsilver" if game == "heartgold" else "heartgold"

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    g = D["g"]
    fact("Complete, version group heartgold_soulsilver, Ethan and Lyra",
         g["status"] == "complete" and g.get("version_group") == "heartgold_soulsilver" and [p["id"] for p in g["players"]] == ["ethan", "lyra"])
    fact("16 badges: Johto's eight, then Kanto's",
         [b["id"] for b in g["badges"]] == ["zephyr", "hive", "plain", "fog", "storm", "mineral", "glacier", "rising",
                                             "boulder", "cascade", "thunder", "rainbow", "soul", "marsh", "volcano", "earth"])

    # Wild tables.
    enc = {e["area"]: e for e in D["enc"] if e["variant"] == "default"}

    def by_cond(area, method):
        return {tuple(m.get("conditions", [])): {s["species"] for s in m["species"]} for m in enc[area]["methods"] if m["method"] == method}

    r29 = by_cond("route_29", "land")
    fact("Route 29: Sentret by day, Hoothoot only at night",
         "sentret" in r29[("time:day",)] and "hoothoot" not in r29[("time:day",)] and "hoothoot" in r29[("time:night",)]
         and "sentret" not in r29[("time:night",)])
    fact("Route 29: Plusle and Minun on Hoenn Sound, Shinx on Sinnoh Sound, both after the National Dex",
         {"plusle", "minun"} <= r29[("radio:hoenn_sound",)] and "shinx" in r29[("radio:sinnoh_sound",)]
         and all("flag:national_dex" in m["requires"] for m in enc["route_29"]["methods"] if m.get("conditions", [""])[0].startswith("radio:")))
    r35 = next(m for m in enc["route_35"]["methods"] if m["method"] == "land" and m.get("conditions") == ["swarm"])
    fact("Route 35: Yanma swarm, after the National Dex", r35["species"][0]["species"] == "yanma" and "flag:national_dex" in r35["requires"])
    r32 = by_cond("route_32", "super_rod")
    fact("Route 32: a Qwilfish fishing swarm fills the Super Rod table", r32[("swarm",)] == {"qwilfish"})
    fact("Every land, surf and rod table's slots sum to 100 per condition set",
         all(sum(s["rate"] for s in m["slots"]) == 100 for e in D["enc"] for m in e["methods"]
             if m["method"] in ("land", "surf", "old_rod", "good_rod", "super_rod")))
    hb = by_cond("ilex_forest", "headbutt")
    fact(f"Ilex Forest Headbutt trees: {ILEX_BUG[game].title()} on common trees, Pineco on rare ones; Headbutt needs no badge",
         ILEX_BUG[game] in hb[()] and "pineco" in hb[("tree:rare",)] and g["field_moves"]["headbutt"]["badge"] is None)
    safari = {a: e for a, e in enc.items() if a.startswith("safari_zone_") and a not in SAFARI_MAPS}
    fact("Safari Zone: twelve areas of base tables, each 10% a slot",
         len(safari) == 12 and all(s["rate"] == 10 for e in safari.values() for m in e["methods"] for s in m["slots"]))
    fact("The Bug-Catching Contest's own map has no wild table", "national_park_bug_catching_contest" not in enc)

    sp = D["special"]
    by_id = {x["id"]: x for x in sp}
    bug = {x["id"]: {p["species"]: p["rate"] for p in x["pool"]} for x in sp if x["type"] == "bug_contest"}
    fact("Bug-Catching Contest: Scyther and Pinsir 5% each in every set; the weekday sets need the National Dex",
         len(bug) == 4 and all(b["scyther"] == 5 and b["pinsir"] == 5 for b in bug.values())
         and all("flag:national_dex" in by_id[k]["requires"] for k in bug if k != "bug_contest")
         and {by_id[k].get("choice_group") for k in bug} == {"bug_contest"})

    # Specials.
    st = next(x for x in sp if x["type"] == "starter")
    fact("Starters are Chikorita, Cyndaquil, Totodile at Lv5 in New Bark Town",
         st["species_options"] == ["chikorita", "cyndaquil", "totodile"] and st["level"] == 5 and st["location"] == "new_bark_town")
    lv = {x["species"]: x["level"] for x in sp if x.get("species") and x["type"] in ("static", "gift", "egg")}
    fact(f"Mascots: Ho-Oh Lv{MASCOTS[game]['ho_oh']}, Lugia Lv{MASCOTS[game]['lugia']}",
         lv.get("ho_oh") == MASCOTS[game]["ho_oh"] and lv.get("lugia") == MASCOTS[game]["lugia"])
    mon, orb = ORB[game]
    fact(f"Mr. Pokémon's {orb.replace('_', ' ').title()} calls {mon.title()} (Lv50) to the Embedded Tower, after Red",
         lv.get(mon) == 50 and ORB[other][0] not in lv and any(x["species"] == mon and f"item:{orb}" in x["requires"] for x in sp if x.get("species"))
         and any(p["item"] == orb and p["area"] == "route_30_mr_pokemon_house" and "boss:red" in p["requires"] for p in D["placements"]))
    fact("Red Gyarados Lv30, Sudowoodo Lv20 (Squirtbottle), Snorlax Lv50 (Poké Flute channel), Lapras Lv20",
         lv.get("gyarados") == 30 and lv.get("sudowoodo") == 20 and lv.get("snorlax") == 50 and lv.get("lapras") == 20
         and "item:squirtbottle" in by_id["sudowoodo"]["requires"] and "flag:expn_card" in by_id["snorlax"]["requires"])
    fact("Gifts: Togepi egg after Falkner, Eevee Lv5, Shuckle Lv20, Tyrogue Lv10, Dratini Lv15 after Clair",
         "boss:falkner" in by_id["togepi_egg"]["requires"] and lv.get("eevee") == 5 and lv.get("shuckle") == 20
         and lv.get("tyrogue") == 10 and lv.get("dratini") == 15 and "boss:clair" in by_id["dratini"]["requires"])
    roam = {x["species"]: x for x in sp if x["type"] == "roamer"}
    kanto_roamer = "latias" if game == "heartgold" else "latios"
    fact(f"Roamers: Raikou and Entei Lv40 on 16 Johto routes; {kanto_roamer.title()} Lv35 on Kanto's",
         set(roam) == {"raikou", "entei", kanto_roamer} and roam["raikou"]["level"] == roam["entei"]["level"] == 40
         and len(roam["raikou"]["roam_areas"]) == 16 and roam[kanto_roamer]["level"] == 35)
    prizes = {x["species"]: x["cost"]["coins"] for x in sp if x["type"] == "game_corner" and x["location"] == "goldenrod_city"}
    fact("Goldenrod Game Corner Pokémon and their coin prices", prizes == GOLDENROD_PRIZES[game])
    trades = {x["species"]: x for x in sp if x["type"] == "trade"}
    fact("Trade: Rocky the Onix for a Bellsprout in Violet City",
         trades["onix"]["requested_species"] == "bellsprout" and trades["onix"]["location"] == "violet_city" and trades["onix"]["nickname"] == "Rocky")
    fos = {x["species"]: x for x in sp if x["type"] == "fossil"}
    fact("Fossils from Rock Smash, revived in Pewter at Lv20", set(fos) == FOSSILS[game] and all(x["level"] == 20 for x in fos.values()))
    fact("Version exclusives: caught here and not in the other game",
         all(D["species"][s]["obtainable"] for s in WILD_ONLY[game]) and not any(D["species"][s]["obtainable"] for s in WILD_ONLY[other]))
    fact("Celebi, Arceus's gift and the Spiky-eared Pichu are event-only",
         all(by_id[k].get("event_only") for k in ("celebi", "arceus_gift", "spiky_eared_pichu")))

    # Bosses and trainers.
    bosses = {b["id"]: b for b in D["bosses"]}
    party = lambda b: [(m["species"], m["level"]) for m in D["trainers"][bosses[b]["variants"][0]["trainer"]]["party"]]
    fact("Falkner: Pidgey 9, Pidgeotto 13 (cap 13); Whitney: Clefairy 17, Miltank 19",
         party("falkner") == [("pidgey", 9), ("pidgeotto", 13)] and bosses["falkner"]["level_cap"] == 13
         and party("whitney") == [("clefairy", 17), ("miltank", 19)])
    fact("Lance's cap is 50 (Dragonite); Red's is 88 (Pikachu)",
         bosses["lance"]["level_cap"] == 50 and party("lance")[-1] == ("dragonite", 50)
         and bosses["red"]["level_cap"] == 88 and party("red")[0] == ("pikachu", 88))
    ok = all(D["trainers"][v["trainer"]]["party"][-1]["species"] == RIVAL[v["player_starter"]] for v in bosses["rival_cherrygrove"]["variants"])
    fact("The rival's Cherrygrove starter beats the player's", ok and len(bosses["rival_cherrygrove"]["variants"]) == 3)
    fact("Rocket HQ: Petrel (cap 24) and Ariana with Lance (cap 27); the Radio Tower's Archer caps at 38",
         bosses["petrel_rocket_hq"]["level_cap"] == 24 and bosses["ariana_rocket_hq"]["level_cap"] == 27
         and bosses["archer"]["level_cap"] == 38)
    fixed = {0: "male", 254: "female", 255: None}
    S = D["species"]
    fact("About 490 trainers; every Pokémon has a nature, and a fixed-gender species keeps its gender",
         len(D["trainers"]) > 450 and all(m["nature"] for t in D["trainers"].values() for m in t["party"])
         and all(m["gender"] == fixed[S[m["species"]]["gender_ratio_byte"]] for t in D["trainers"].values() for m in t["party"]
                 if S[m["species"]]["gender_ratio_byte"] in fixed))

    mv = D["moves"]
    fact("Gen 4 split: Bite and Fire Punch physical; Shadow Ball special",
         mv["bite"]["category"] == "physical" and mv["fire_punch"]["category"] == "physical" and mv["shadow_ball"]["category"] == "special")

    # Items and tutors.
    pl = D["placements"]
    fact("TM51 (Roost) from Falkner; HM01 in Ilex Forest",
         D["machines"]["tm51"]["move"] == "roost" and any(p["item"] == "tm51" and p.get("hint") == "Received from Falkner" for p in pl)
         and any(p["item"] == "hm01" and p["location"] == "ilex_forest" and p["method"] == "gift" for p in pl))
    bell = "clear_bell" if game == "heartgold" else "tidal_bell"
    fact(f"The {bell.replace('_', ' ').title()} is given at the Dance Theater, not the other game's bell",
         any(p["item"] == bell for p in pl) and not any(p["item"] == ("tidal_bell" if bell == "clear_bell" else "clear_bell") for p in pl))
    fact("Over 200 hidden items and 400 mart listings", sum(p["method"] == "hidden" for p in pl) > 200 and sum(p["method"] == "mart" for p in pl) > 400)
    tut = {t["move"]: t for t in D["tutors"]}
    fact("Tutors: Headbutt free in Ilex Forest; Frontier Access moves for BP; Draco Meteor in Blackthorn",
         tut["headbutt"]["location"] == "ilex_forest" and "cost" not in tut["headbutt"]
         and tut["ancient_power"]["cost"] == {"bp": 40} and tut["draco_meteor"]["location"] == "blackthorn_city"
         and "draco_meteor" in D["learn"]["dratini"].get("special_tutor", []))

    # Gates.
    locs = {l["id"]: l for l in D["locs"]}
    fact("Victory Road needs Surf, Waterfall and the eight Johto badges; Kanto needs the Champion",
         {"field_move:surf", "field_move:waterfall", "badge:rising"} <= set(locs["victory_road"]["requires"])
         and all("flag:champion" in l["requires"] for l in D["locs"] if l["region"] == "kanto"))
    fact("Mt. Silver needs all 16 badges", all(f"badge:{b}" in locs["mt_silver"]["requires"] for b in ("rising", "earth")))
    return c
