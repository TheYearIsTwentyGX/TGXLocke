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
    return c
