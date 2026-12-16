"""Spot checks of well-known Red, Blue and Yellow facts, run by validate.py.

Each fact is checked against the generated data, so a regression in the Gen 1 readers or the
curated tables fails validation. Sources: the decomps where a fact can be read there (levels,
rates, parties, prizes), otherwise Bulbapedia's location, gym and version-exclusive pages.
"""

# Version exclusives (Bulbapedia, "List of game-exclusive Pokémon in Red and Blue"), whole families.
EXCLUSIVES = {
    "red": {"ekans", "arbok", "oddish", "gloom", "vileplume", "mankey", "primeape", "growlithe", "arcanine", "scyther", "electabuzz"},
    "blue": {"sandshrew", "sandslash", "vulpix", "ninetales", "meowth", "persian", "bellsprout", "weepinbell", "victreebel", "magmar", "pinsir"},
}
# Yellow has no counterpart; these can't be caught or received in it (Bulbapedia, "Pokémon Yellow Version").
YELLOW_MISSING = {"ekans", "arbok", "meowth", "persian", "koffing", "weezing", "weedle", "kakuna", "beedrill", "jynx", "electabuzz", "magmar", "mew"}
# Game Corner prizes (species, level, coins): data/events/prizes.asm and prize_mon_levels.asm.
PRIZES = {
    "red": [("abra", 9, 180), ("clefairy", 8, 500), ("nidorina", 17, 1200), ("dratini", 18, 2800), ("scyther", 25, 5500), ("porygon", 26, 9999)],
    "blue": [("abra", 6, 120), ("clefairy", 12, 750), ("nidorino", 17, 1200), ("pinsir", 20, 2500), ("dratini", 24, 4600), ("porygon", 18, 6500)],
    "yellow": [("abra", 15, 230), ("vulpix", 18, 1000), ("wigglytuff", 22, 2680), ("scyther", 30, 6500), ("pinsir", 30, 6500), ("porygon", 26, 9999)],
}
# Gym leader and Elite Four level caps (their strongest Pokémon).
CAPS = {
    "rb": {"brock": 14, "misty": 21, "lt_surge": 24, "erika": 29, "koga": 43, "sabrina": 43, "blaine": 47, "giovanni": 50,
           "lorelei": 56, "bruno": 58, "agatha": 60, "lance": 62, "champion": 65},
    "yellow": {"brock": 12, "misty": 21, "lt_surge": 28, "erika": 32, "koga": 50, "sabrina": 50, "blaine": 54, "giovanni": 55,
               "lorelei": 56, "bruno": 58, "agatha": 60, "lance": 62, "champion": 65},
}
# RB: the rival takes the starter strong against yours.
RIVAL_LEAD = {"bulbasaur": "charmander", "charmander": "squirtle", "squirtle": "bulbasaur"}
FINAL = {"bulbasaur": "venusaur", "charmander": "charizard", "squirtle": "blastoise"}


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    Y = game == "yellow"
    g = D["g"]
    special = D["special"]
    by_id = {x["id"]: x for x in special}
    bosses = {b["id"]: b for b in D["bosses"]}
    caps = {k: b["level_cap"] for k, b in bosses.items()}
    T = D["trainers"]

    def methods(area, method):
        return [m for e in D["enc"] if e["area"] == area for m in e["methods"] if m["method"] == method]

    def species(area, method):
        return {s["species"] for m in methods(area, method) for s in m["species"]}

    def party(boss, variant=0):
        return T[bosses[boss]["variants"][variant]["trainer"]]["party"]

    fact("Generation 1, the Gen 1 shared folder, its own version group; no abilities, genders, held items or eggs",
         g["generation"] == 1 and g["shared_data"] == "shared/gen1" and g["version_group"] == ("yellow" if Y else "red_blue")
         and all(not s["abilities"] and s["female_percent"] is None and not s["held_items"] and not s["egg_groups"] for s in D["species"].values()))
    fact("One Special stat: every species' spa equals its spd (Mewtwo 154)",
         all(s["base_stats"]["spa"] == s["base_stats"]["spd"] for s in D["species"].values()) and D["species"]["mewtwo"]["base_stats"]["spa"] == 154)
    ch = D["types"]["chart"]
    fact("Gen 1 type chart: 15 types, Ghost can't touch Psychic, Bug and Poison hit each other hard, Ice is neutral on Fire",
         len(ch) == 15 and "dark" not in ch and "steel" not in ch and ch["ghost"]["psychic"] == 0 and ch["bug"]["poison"] == 2
         and ch["poison"]["bug"] == 2 and ch["ice"]["fire"] == 1)
    fact("Split by type: Bite (Normal) and Gust (Normal) are physical, Fire Punch special",
         D["moves"]["bite"]["type"] == "normal" and D["moves"]["bite"]["category"] == "physical"
         and D["moves"]["gust"]["type"] == "normal" and D["moves"]["fire_punch"]["category"] == "special")
    fact("Grass slots run 20/20/15/10/10/10/5/5/4/1", all(
        [s["rate"] for s in m["slots"]] == [20, 20, 15, 10, 10, 10, 5, 5, 4, 1] for e in D["enc"] for m in e["methods"] if m["method"] in ("land", "safari")))
    fact("Route 1 has Pidgey and Rattata only", species("route_1", "land") == {"pidgey", "rattata"})
    fact("Viridian Forest: " + ("Caterpie, Metapod, Pidgey, Pidgeotto" if Y else "Pikachu 5%"),
         species("viridian_forest", "land") == {"caterpie", "metapod", "pidgey", "pidgeotto"} if Y
         else sum(s["rate"] for m in methods("viridian_forest", "land") for s in m["slots"] if s["species"] == "pikachu") == 5)
    fact("Old Rod: Magikarp Lv5; Good Rod: Goldeen and Poliwag Lv10, 50% each", all(
        [(s["species"], s["min_level"]) for s in m["slots"]] == [("magikarp", 5)] for e in D["enc"] for m in e["methods"] if m["method"] == "old_rod")
        and all([(s["species"], s["min_level"], s["rate"]) for s in m["slots"]] == [("goldeen", 10, 50), ("poliwag", 10, 50)]
                for e in D["enc"] for m in e["methods"] if m["method"] == "good_rod"))
    sr = [(s["species"], s["rate"]) for m in methods("route_12", "super_rod") for s in m["slots"]]
    fact("Route 12 Super Rod: " + ("Horsea and Seadra at 40/30/20/10" if Y else "Tentacool, Krabby, Goldeen, Magikarp, 25% each"),
         sr == [("horsea", 40), ("horsea", 30), ("seadra", 20), ("seadra", 10)] if Y
         else sr == [("tentacool", 25), ("krabby", 25), ("goldeen", 25), ("magikarp", 25)])
    fact("Safari Zone grass is the safari method; Pokémon Tower 3F-7F wild tables need the Silph Scope",
         methods("safari_zone_center", "safari") and not methods("safari_zone_center", "land")
         and all("item:silph_scope" in m["requires"] for f in "34567" for m in methods(f"pokemon_tower_{f}f", "land")))
    st = by_id["starter"]
    fact("Starter: " + ("Pikachu Lv5" if Y else "Bulbasaur, Charmander, Squirtle Lv5 in Oak's Lab"),
         st["level"] == 5 and st["species_options"] == (["pikachu"] if Y else ["bulbasaur", "charmander", "squirtle"]) and g["starters"] == st["species_options"])
    fact("Snorlax Lv30 on Routes 12 and 16, behind the Poké Flute", sorted(
        (x["location"], x["level"]) for x in special if x.get("species") == "snorlax") == [("route_12", 30), ("route_16", 30)]
        and all("item:poke_flute" in x["requires"] for x in special if x.get("species") == "snorlax"))
    birds = {x["species"]: (x["location"], x["level"]) for x in special if x.get("legendary") or x.get("species") in ("articuno", "zapdos", "moltres", "mewtwo")}
    fact("Articuno Lv50 in Seafoam, Zapdos Lv50 in the Power Plant, Moltres Lv50 on Victory Road, Mewtwo Lv70 in Cerulean Cave",
         birds.get("articuno") == ("seafoam_islands", 50) and birds.get("zapdos") == ("power_plant", 50)
         and birds.get("moltres") == ("victory_road", 50) and birds.get("mewtwo") == ("cerulean_cave", 70)
         and "flag:champion" in by_id["mewtwo"]["requires"])
    fact("Power Plant traps: 6 Voltorb Lv40 and 2 Electrode Lv43", sorted(
        (x["species"], x["level"]) for x in special if x["id"].startswith("power_plant_")) == [("electrode", 43)] * 2 + [("voltorb", 40)] * 6)
    fact("Gifts: Magikarp Lv5 for ¥500, Eevee Lv25, Lapras Lv15, Hitmonlee or Hitmonchan Lv30",
         (by_id["magikarp"]["level"], by_id["magikarp"]["cost"]) == (5, {"money": 500}) and by_id["eevee"]["level"] == 25
         and by_id["lapras"]["level"] == 15 and "item:card_key" in by_id["lapras"]["requires"]
         and by_id["fighting_dojo"]["species_options"] == ["hitmonlee", "hitmonchan"] and by_id["fighting_dojo"]["level"] == 30)
    fact("Fossils: Omanyte or Kabuto, and Aerodactyl, Lv30 at Cinnabar Lab",
         by_id["mt_moon_fossil"]["species_options"] == ["omanyte", "kabuto"] and by_id["old_amber"]["species"] == "aerodactyl"
         and by_id["mt_moon_fossil"]["level"] == by_id["old_amber"]["level"] == 30 and by_id["old_amber"]["location"] == "cinnabar_island")
    fact("Marowak's ghost is uncatchable and needs the Silph Scope",
         by_id["marowak_ghost"].get("uncatchable") and "item:silph_scope" in by_id["marowak_ghost"]["requires"])
    gc = sorted((x["species"], x["level"], x["cost"]["coins"]) for x in special if x["type"] == "game_corner")
    fact("Game Corner prizes: " + ", ".join(f"{s} Lv{l} {c}" for s, l, c in PRIZES[game]), gc == sorted(PRIZES[game]))
    trades = {x["species"]: x["requested_species"] for x in special if x["type"] == "trade"}
    fact(f"{len(trades)} in-game trades, " + ("Mr. Mime for Clefairy" if Y else "Mr. Mime for Abra, Jynx for Poliwhirl, Lickitung for Slowbro"),
         (len(trades), trades.get("mr_mime")) == (7, "clefairy") if Y
         else len(trades) == 9 and trades["mr_mime"] == "abra" and trades["jynx"] == "poliwhirl" and trades["lickitung"] == "slowbro")
    want = CAPS["yellow" if Y else "rb"]
    fact("Level caps: " + ", ".join(f"{k} {v}" for k, v in want.items()), all(caps[k] == v for k, v in want.items()))
    fm = g["field_moves"]
    fact("Field moves: Cut needs the Cascade Badge, Fly Thunder, Surf Soul, Strength Rainbow, Flash Boulder",
         {k: v["badge"] for k, v in fm.items()} == {"cut": "cascade", "fly": "thunder", "surf": "soul", "strength": "rainbow", "flash": "boulder"})
    fact("Every TM and HM has a placement; Oak's aide gives HM05 after 10 Pokémon", all(
        any(p["item"] == m for p in D["placements"]) for m in [f"tm{n:02d}" for n in range(1, 51)] + [f"hm{n:02d}" for n in range(1, 6)])
        and any(p["item"] == "hm05" and "10 kinds" in p.get("hint", "") for p in D["placements"]))
    fact("Trainer DVs are 9/8/8/8", all(p["dvs"] == {"atk": 9, "def": 8, "spe": 8, "spc": 8} for t in T.values() for p in t["party"]))
    if Y:
        fact("Yellow gifts the other starters: Bulbasaur and Charmander Lv10, Squirtle Lv10 after the Thunder Badge",
             (by_id["bulbasaur"]["location"], by_id["bulbasaur"]["level"]) == ("cerulean_city", 10)
             and (by_id["charmander"]["location"], by_id["charmander"]["level"]) == ("route_24", 10)
             and by_id["squirtle"]["level"] == 10 and "badge:thunder" in by_id["squirtle"]["requires"])
        fact("No version exclusives; " + ", ".join(sorted(YELLOW_MISSING)) + " can't be obtained",
             not any(s["version_exclusive"] for s in D["species"].values())
             and {k for k, s in D["species"].items() if not s["obtainable"]} == YELLOW_MISSING)
        fact("Jessie & James: four fights (Mt. Moon, Rocket Hideout, Pokémon Tower, Silph Co.)", [
            (b["nzsav"], b["location"]) for b in D["bosses"] if b["id"].startswith("jessie_james")] ==
            [("jj1", "mt_moon"), ("jj2", "rocket_hideout"), ("jj3", "pokemon_tower"), ("jj4", "silph_co")]
            and {p["species"] for p in party("jessie_james_mt_moon")} == {"ekans", "koffing", "meowth"})
        paths = [o["id"] for o in g["rival_paths"]["options"]]
        fact("Rival paths: Jolteon, Flareon, Vaporeon; the lab and Route 22 rival has one team, the Champion one per path, ending in that Eevee evolution",
             paths == ["jolteon", "flareon", "vaporeon"] and len(bosses["rival_oaks_lab"]["variants"]) == 1
             and party("rival_oaks_lab")[0]["species"] == "eevee"
             and [(v["rival_path"], T[v["trainer"]]["party"][-1]["species"]) for v in bosses["champion"]["variants"]]
             == [("jolteon", "jolteon"), ("flareon", "flareon"), ("vaporeon", "vaporeon")])
        fact("Yellow trainer moves: Brock's Onix knows Bide; the Champion's Jolteon has Pin Missile and Thunder",
             "bide" in party("brock")[1]["moves"]
             and {"pin_missile", "thunder"} <= set(party("champion", 0)[-1]["moves"]))
    else:
        fact(f"{game.capitalize()} exclusives: " + ", ".join(sorted(EXCLUSIVES[game])),
             {k for k, s in D["species"].items() if s["version_exclusive"] == game} == EXCLUSIVES[game]
             and not any(D["species"][x]["obtainable"] for x in EXCLUSIVES["blue" if game == "red" else "red"]))
        rival = bosses["champion"]["variants"]
        fact("Rival: three variants per fight, leading with the starter that beats yours (Champion's last is its final form)",
             all(len(b["variants"]) == 3 for b in D["bosses"] if b["kind"] == "rival" or b["id"] == "champion")
             and all(T[v["trainer"]]["party"][-1]["species"] == FINAL[RIVAL_LEAD[v["player_starter"]]] for v in rival)
             and all(party("rival_oaks_lab", i)[0]["species"] == RIVAL_LEAD[v["player_starter"]]
                     for i, v in enumerate(bosses["rival_oaks_lab"]["variants"])))
        fact("RB special moves: Brock's Onix Bide, Lorelei's Lapras Blizzard, the Champion's Pidgeot Sky Attack",
             party("brock")[1]["moves"][2] == "bide" and party("lorelei")[4]["species"] == "lapras" and party("lorelei")[4]["moves"][2] == "blizzard"
             and all(T[v["trainer"]]["party"][0]["moves"][2] == "sky_attack" for v in rival))
    fact("Game status is complete", g["status"] == "complete" and g["counterpart"] == {"red": "blue", "blue": "red", "yellow": None}[game])
    return c
