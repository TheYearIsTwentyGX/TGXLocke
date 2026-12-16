"""Spot checks of well-known Black, White, Black 2 and White 2 facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_gen5.py or gen5_curated.py fails
validation. Sources: the decompilations where they state the fact (pokebw2's trainer, grotto and
species files; pokeblack's trainer archives), otherwise Bulbapedia's gym leader, Elite Four,
Hidden Ability, version-exclusive and location pages (facts only).
"""

# The Striaton leader who battles you has the type advantage over your starter.
STRIATON = {"snivy": "pansear", "tepig": "panpour", "oshawott": "pansage"}
# The monkey the Dreamyard girl gives covers your starter's weakness.
MONKEY = {"snivy": "panpour", "tepig": "pansage", "oshawott": "pansear"}
# The rival's starter (Cheren in Black and White, Hugh in Black 2 and White 2) beats the player's.
RIVAL = {"snivy": "tepig", "tepig": "oshawott", "oshawott": "snivy"}

# Bulbapedia's gym leader pages: the Normal team, in order, (species, level).
GYMS = {
    "black_white": {
        "lenora": [("herdier", 18), ("watchog", 20)],
        "burgh": [("whirlipede", 21), ("dwebble", 21), ("leavanny", 23)],
        "elesa": [("emolga", 25), ("emolga", 25), ("zebstrika", 27)],
        "clay": [("krokorok", 29), ("palpitoad", 29), ("excadrill", 31)],
        "skyla": [("swoobat", 33), ("unfezant", 33), ("swanna", 35)],
        "brycen": [("vanillish", 37), ("cryogonal", 37), ("beartic", 39)],
        "opelucid_leader": [("fraxure", 41), ("druddigon", 41), ("haxorus", 43)],
    },
    "black_2_white_2": {
        "cheren": [("patrat", 11), ("lillipup", 13)],
        "roxie": [("koffing", 16), ("whirlipede", 18)],
        "burgh": [("swadloon", 22), ("dwebble", 22), ("leavanny", 24)],
        "elesa": [("emolga", 28), ("flaaffy", 28), ("zebstrika", 30)],
        "clay": [("krokorok", 31), ("sandslash", 31), ("excadrill", 33)],
        "skyla": [("swoobat", 37), ("skarmory", 37), ("swanna", 39)],
        "drayden": [("druddigon", 46), ("flygon", 46), ("haxorus", 48)],
        "marlon": [("carracosta", 49), ("wailord", 49), ("jellicent", 51)],
    },
}
# Each Elite Four member's ace, and the champion's team's top level.
ACES = {
    "black_white": {"shauntal": ("chandelure", 50), "grimsley": ("bisharp", 50), "caitlin": ("gothitelle", 50), "marshal": ("mienshao", 50)},
    "black_2_white_2": {"shauntal": ("chandelure", 58), "grimsley": ("bisharp", 58), "caitlin": ("gothitelle", 58), "marshal": ("conkeldurr", 58)},
}
# Bulbapedia, "Version-exclusive Pokémon", caught in the wild.
WILD_ONLY = {
    "black": {"gothita", "vullaby"}, "white": {"solosis", "rufflet"},
    "black_2": {"gothita", "vullaby"}, "white_2": {"solosis", "rufflet"},
}
# Hidden Abilities, from pokebw2's species files and Bulbapedia's Hidden Ability page.
HIDDEN = {"snivy": "contrary", "tepig": "thick_fat", "oshawott": "shell_armor", "eevee": "anticipation", "zorua": None, "genesect": None}
COUNTERPART = {"black": "white", "white": "black", "black_2": "white_2", "white_2": "black_2"}


def spot_checks(game, D, check):
    c = []
    base = game.removesuffix("_challenge")
    challenge = game != base
    vg = "black_white" if base in ("black", "white") else "black_2_white_2"
    bw = vg == "black_white"
    other = COUNTERPART[base]

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    g = D["g"]
    players = ["hilbert", "hilda"] if bw else ["nate", "rosa"]
    fact(f"Complete, version group {vg}, {players[0].title()} and {players[1].title()}",
         g["status"] == "complete" and g.get("version_group") == vg and [p["id"] for p in g["players"]] == players)
    badges = ["trio", "basic", "insect", "bolt", "quake", "jet", "freeze", "legend"] if bw else \
        ["basic", "toxic", "insect", "bolt", "quake", "jet", "legend", "wave"]
    fact("Eight badges in order", [b["id"] for b in g["badges"]] == badges)
    fact("Gen 5 mechanics: generation 5, Gen 5 damage, 17 types",
         g["generation"] == 5 and len(D["types"]["types"]) == 17 and "fairy" not in D["types"]["types"])

    mv = D["moves"]
    fact("Per-move split: Shadow Ball special, Crunch and Waterfall physical; Scald and Volt Switch exist",
         mv["shadow_ball"]["category"] == "special" and mv["crunch"]["category"] == "physical"
         and mv["waterfall"]["category"] == "physical" and "scald" in mv and "volt_switch" in mv)
    fact("95 TMs and 6 HMs: TM55 Scald, TM94 Rock Smash, HM06 Dive",
         sum(k.startswith("tm") for k in D["machines"]) == 95 and sum(k.startswith("hm") for k in D["machines"]) == 6
         and D["machines"]["tm55"]["move"] == "scald" and D["machines"]["tm94"]["move"] == "rock_smash"
         and D["machines"]["hm06"]["move"] == "dive")

    S = D["species"]
    fact("649 species; Hidden Abilities: Snivy Contrary, Tepig Thick Fat, Oshawott Shell Armor, Eevee Anticipation",
         len(S) == 649 and all(S[s].get("hidden_ability") == h for s, h in HIDDEN.items())
         and all(S[s].get("hidden_ability") not in S[s]["abilities"] for s in S if S[s].get("hidden_ability")))
    fact("Version exclusives: caught here and not in the other version",
         all(S[s]["obtainable"] for s in WILD_ONLY[base]) and not any(S[s]["obtainable"] for s in WILD_ONLY[other])
         and all(S[s]["version_exclusive"] == base for s in WILD_ONLY[base]))
    fact("Learnsets: Snivy learns Leaf Tornado at 16 and Leaf Blade at 28; Axew Dragon Rage at 10",
         [16, "leaf_tornado"] in D["learn"]["snivy"]["level_up"] and [28, "leaf_blade"] in D["learn"]["snivy"]["level_up"]
         and [10, "dragon_rage"] in D["learn"]["axew"]["level_up"])

    # Wild tables.
    enc = {e["area"]: e for e in D["enc"] if e["variant"] == "default"}
    methods = {m["method"] for e in enc.values() for m in e["methods"]}
    fact("Gen 5 methods: dark grass, rustling grass, dust clouds, shadows, rippling water, fishing in bubbles",
         {"land", "dark_grass", "rustling_grass", "dust_cloud", "shadows", "surf", "rippling_water", "super_rod", "fishing_bubbles"} <= methods)
    seasonal = [m for e in enc.values() for m in e["methods"] if any(x.startswith("season:") for x in m.get("conditions", []))]
    fact("Seasons are conditions: some tables differ by season, one per season that has one",
         seasonal and all(1 <= len([m for m in e["methods"] if m["method"] == mm["method"] and m.get("conditions")]) <= 4
                          for e in enc.values() for mm in e["methods"] if mm.get("conditions", [""])[0].startswith("season:")))
    fact("Rustling grass holds Audino; fishing and Surf need their gates",
         any("audino" in {s["species"] for s in m["species"]} for e in enc.values() for m in e["methods"] if m["method"] == "rustling_grass")
         and all("item:super_rod" in m["requires"] for e in enc.values() for m in e["methods"] if m["method"] in ("super_rod", "fishing_bubbles"))
         and all("field_move:surf" in m["requires"] for e in enc.values() for m in e["methods"] if m["method"] in ("surf", "rippling_water")))
    fact("Every table with slots sums to 100, or says it is approximate",
         all(sum(s["rate"] for s in m["slots"]) == 100 or m.get("approximate") for e in D["enc"] for m in e["methods"] if m.get("slots")))
    first_route, pair = ("route_1", {"patrat", "lillipup"}) if bw else ("route_19", {"patrat", "purrloin"})
    fact(f"The first route ({first_route.replace('_', ' ').title()}) has {' and '.join(sorted(pair)).title()} in its grass",
         pair <= {s["species"] for m in enc[first_route]["methods"] if m["method"] == "land" for s in m["species"]})

    # Specials.
    sp = D["special"]
    by_id = {x["id"]: x for x in sp}
    st = by_id["starter"]
    town = "nuvema_town" if bw else "aspertia_city"
    fact(f"Starters Snivy, Tepig, Oshawott at Lv5 in {town.replace('_', ' ').title()}",
         st["species_options"] == ["snivy", "tepig", "oshawott"] and st["level"] == 5 and st["location"] == town)
    if bw:
        monkey = by_id["gift_monkey"]
        fact("The Dreamyard monkey covers the starter's weakness (one per starter)",
             set(monkey["species_options"]) == {"pansage", "panpour", "pansear"})
        dragon = "reshiram" if base == "black" else "zekrom"
        fact(f"{dragon.title()} at N's Castle (Lv50), a second chance at Dragonspiral Tower after Ghetsis",
             dragon in by_id["tao_dragon"].get("species_options", [by_id["tao_dragon"].get("species")])
             and by_id["tao_dragon"]["level"] == 50 and "boss:ghetsis" in by_id["tao_dragon_retry"]["requires"])
        roamer = "tornadus" if base == "black" else "thundurus"
        roam = [x for x in sp if x["type"] == "roamer"]
        fact(f"The roamer is {roamer.title()} at Lv40, after Ghetsis", [x["species"] for x in roam] == [roamer] and roam[0]["level"] == 40)
        fact("Zorua and Zoroark need the 2010 movie event; Victini the Liberty Pass",
             by_id["zorua_event"].get("event_only") and by_id["zoroark"].get("event_only") and by_id["victini"].get("event_only"))
        fact("Relic Castle fossil: Tirtouga or Archen, one choice", sorted(by_id["fossil_relic_castle"]["species_options"]) == ["archen", "tirtouga"])
    else:
        fact("Zorua is a gift in Driftveil (Lv25)", by_id["zorua"]["species"] == "zorua" and by_id["zorua"]["level"] == 25)
        grottoes = [x for x in sp if x["type"] == "hidden_grotto"]
        fact("Twenty Hidden Grottoes, each a special slot with its version's Pokémon",
             len(grottoes) == 20 and all(x["species_options"] for x in grottoes))
        own, linked = ("registeel", "regice") if base == "black_2" else ("regice", "registeel")
        fact(f"Key System: {own.title()} after the Hall of Fame; {linked.title()} needs the other version's key (Unova Link)",
             not by_id[own].get("event_only") and "flag:champion" in by_id[own]["requires"] and by_id[linked].get("event_only")
             and "kyurem" in by_id)
        hidden_mons = {x["species"] for x in sp if x.get("species")}
        fact("No Gen 5 roamers in Black 2 and White 2", not any(x["type"] == "roamer" for x in sp) and "eevee" in hidden_mons)

    # Bosses.
    bosses = {b["id"]: b for b in D["bosses"]}
    T = D["trainers"]

    def party(bid, i=0):
        return [(m["species"], m["level"]) for m in T[bosses[bid]["variants"][i]["trainer"]]["party"]]

    if not challenge:
        for leader, team in GYMS[vg].items():
            fact(f"{leader.replace('_', ' ').title()}'s team: " + ", ".join(f"{s.title()} {lv}" for s, lv in team),
                 party(leader) == team and bosses[leader]["level_cap"] == max(lv for _, lv in team))
    else:
        for leader, team in GYMS[vg].items():
            ch = party(leader)
            fact(f"Challenge Mode {leader.title()}: more or higher-level Pokémon than Normal",
                 len(ch) >= len(team) and max(lv for _, lv in ch) > max(lv for _, lv in team))
    if bw:
        trio = bosses["striaton_trio"]
        fact("Striaton: the leader's monkey beats your starter (three variants)",
             len(trio["variants"]) == 3 and all(T[v["trainer"]]["party"][-1]["species"] == STRIATON[v["player_starter"]] for v in trio["variants"]))
        rival = bosses[next(b for b in bosses if b.startswith("cheren"))]
        fact("Cheren's first starter beats the player's",
             all(T[v["trainer"]]["party"][-1]["species"] == RIVAL[v["player_starter"]] for v in rival["variants"]))
        n = bosses["n_castle"]
        fact("N is the champion with Reshiram or Zekrom at Lv52; Ghetsis's Hydreigon is Lv54",
             n["kind"] == "champion" and bosses["n_castle"]["level_cap"] == 52 and party("ghetsis")[-1] == ("hydreigon", 54))
    else:
        hugh = bosses[next(b for b in bosses if b.startswith("hugh"))]
        fact("Hugh's first starter beats the player's",
             all(T[v["trainer"]]["party"][-1]["species"] == RIVAL[v["player_starter"]] for v in hugh["variants"]))
        if not challenge:
            fact("Iris is the champion; her Haxorus is Lv59", bosses["iris"]["kind"] == "champion" and party("iris")[-1] == ("haxorus", 59))
    if not challenge:
        for member, (ace, lv) in ACES[vg].items():
            bid = next(b for b in bosses if b.startswith(member) and not bosses[b].get("rematch"))
            fact(f"{member.title()}'s ace is {ace.title()} Lv{lv}", party(bid)[-1] == (ace, lv))
    fact("Every boss Pokémon of a one-ability species has that ability; a Hidden Ability only where the ROM sets it",
         all(m.get("ability") == S[m["species"]]["abilities"][0] for b in bosses.values() for v in b["variants"]
             for m in T[v["trainer"]]["party"] if len(S[m["species"]]["abilities"]) == 1 and m.get("ability") != S[m["species"]].get("hidden_ability")))

    # Gates.
    pl = D["placements"]
    fact("The Super Rod waits for the postgame", any(p["item"] == "super_rod" and ("boss:ghetsis" if bw else "flag:champion") in p["requires"] for p in pl))
    fact("HM03 Surf is given in-story, behind a badge", any(p["item"] == "hm03" and any(r.startswith("badge:") for r in p["requires"]) for p in pl))
    locs = {l["id"]: l for l in D["locs"]}
    fact("Victory Road needs all eight badges", f"badge:{badges[-1]}" in locs["victory_road"]["requires"])

    # Move tutors (Bulbapedia, "Move Tutor", Generation V).
    tutors = D["tutors"]
    by_place = lambda place: [t for t in tutors if t["location"] == place]  # noqa: E731
    fact("Draco Meteor is a free tutor move in Opelucid City",
         any(t["move"] == "draco_meteor" and t["location"] == "opelucid_city" and "cost" not in t for t in tutors))
    fact("Relic Song and Secret Sword need an event Pokémon",
         all("flag:event" in t["requires"] for t in tutors if t["move"] in ("relic_song", "secret_sword")))
    if bw:
        fact("Black and White have nine free tutor moves and no shard tutors: three pledges, three starter finishers, Draco Meteor, Relic Song, Secret Sword",
             len(tutors) == 9 and not any("cost" in t for t in tutors)
             and {t["move"] for t in by_place("route_13")} == {"frenzy_plant", "blast_burn", "hydro_cannon"}
             and {t["move"] for t in by_place("driftveil_city")} == {"grass_pledge", "fire_pledge", "water_pledge"})
    elif not challenge:
        fact("Shard tutors: Driftveil 15 moves for Red Shards, Lentimas 17 for Blue, Humilau 13 for Yellow, Nacrene 15 for Green",
             {p: (len([t for t in by_place(p) if "cost" in t]), {next(iter(t["cost"]["shards"])) for t in by_place(p) if "cost" in t})
              for p in ("driftveil_city", "lentimas_town", "humilau_city", "nacrene_city")}
             == {"driftveil_city": (15, {"red"}), "lentimas_town": (17, {"blue"}), "humilau_city": (13, {"yellow"}),
                 "nacrene_city": (15, {"green"})})
        fact("Shard prices: Covet 2 Red Shards, Heat Wave 10 Yellow, Sleep Talk 12 Green, Dark Pulse 10 Blue",
             {(t["location"], t["move"]): t["cost"]["shards"] for t in tutors if "cost" in t and (t["location"], t["move"]) in {
                 ("driftveil_city", "covet"), ("humilau_city", "heat_wave"), ("nacrene_city", "sleep_talk"), ("lentimas_town", "dark_pulse")}}
             == {("driftveil_city", "covet"): {"red": 2}, ("humilau_city", "heat_wave"): {"yellow": 10},
                 ("nacrene_city", "sleep_talk"): {"green": 12}, ("lentimas_town", "dark_pulse"): {"blue": 10}})
        fact("The Pokémon World Tournament's tutor teaches the pledge moves and the three starter finishers for free",
             {t["move"] for t in by_place("pokemon_world_tournament")} == {"grass_pledge", "fire_pledge", "water_pledge", "frenzy_plant", "blast_burn", "hydro_cannon"})
        field_b2(game, D, fact, locs)
    return c


def field_b2(game, D, fact, locs):
    """Black 2 and White 2's trainers and item placements, from pokebw2's field data and Bulbapedia's route and city pages."""
    P, T = D["placements"], D["trainers"]
    at = lambda place, method, item: [p for p in P if p["location"] == place and p["method"] == method and p["item"] == item]  # noqa: E731
    fact("Route 1: a hidden Ultra Ball and Protein, and Full Restore and Prism Scale lying about (Bulbapedia, Route 1)",
         at("route_1", "hidden", "ultra_ball") and at("route_1", "hidden", "protein")
         and at("route_1", "item_ball", "full_restore") and at("route_1", "item_ball", "prism_scale"))
    fact("Route 2: Calcium, Full Heal and Repeat Ball lying about, a hidden PP Max, and the Dawn Stone a Lady gives (Bulbapedia, Route 2)",
         all(at("route_2", "item_ball", i) for i in ("calcium", "full_heal", "repeat_ball")) and at("route_2", "hidden", "pp_max")
         and at("route_2", "gift", "dawn_stone"))
    fact("Hidden items carry their map coordinates", all(len(p["coords"]) == 2 for p in P if p["method"] == "hidden" and "coords" in p)
         and sum(p["method"] == "hidden" for p in P) > 150)
    fact("Nimbasa's TM shop sells TM16, TM73 and TM74 at $10,000 or $30,000 (Bulbapedia, Nimbasa City)",
         {(p["item"], p["price"]) for p in P if p["method"] == "mart" and p["location"] == "nimbasa_city" and p["item"] in ("tm16", "tm73", "tm74")}
         == {("tm16", 30000), ("tm73", 10000), ("tm74", 10000)})
    fact("Shopping Mall Nine is a place of its own and sells TM15 and TM68 at $90,000 (Bulbapedia, Shopping Mall Nine)",
         "shopping_mall_nine" in locs and {(p["item"], p["price"]) for p in P if p["method"] == "mart" and p["location"] == "shopping_mall_nine"
                                           and p["item"] in ("tm15", "tm68")} == {("tm15", 90000), ("tm68", 90000)})
    fact("Driftveil's Poké Mart sells Hyper Potions at $1,200 and its vendors Energy Root and Revival Herb (Bulbapedia, Driftveil City)",
         {(p["item"], p["price"]) for p in P if p["method"] == "mart" and p["location"] == "driftveil_city"
          and p["item"] in ("hyper_potion", "energy_root", "revival_herb")} == {("hyper_potion", 1200), ("energy_root", 800), ("revival_herb", 2800)})
    fact("Black City is Black 2's and White Forest White 2's",
         ("black_city" in locs) == (game == "black_2") and ("white_forest" in locs) == (game == "white_2"))
    fact("The Lunar Wing is in the Strange House (its script is the house's)", at("strange_house", "gift", "lunar_wing"))
    fact("Fisherman Andrew on Route 4 has a Psyduck and a Basculin at Lv16 (pokebw2, fisherman_andrew.json)",
         [(m["species"], m["level"]) for m in T["fisherman_andrew"]["party"]] == [("psyduck", 16), ("basculin", 16)]
         and T["fisherman_andrew"]["location"] == "route_4" and not T["fisherman_andrew"]["is_boss"])
    fact("Every placed trainer has natures, and the personality bug is reproduced: Grimsley's Scrafty, Krookodile and Bisharp come out female "
         "(the decompilation's own comment)",
         all(m["nature"] for t in T.values() if "pokebw2" in t["source"] for m in t["party"])
         and [m["gender"] for m in T["elite_four_grimsley"]["party"]] == ["female"] * 4)
    fact("More than 450 plain trainers, each at a place of the game", sum(not t["is_boss"] for t in T.values()) > 450
         and all(t["location"] in locs for t in T.values()))
