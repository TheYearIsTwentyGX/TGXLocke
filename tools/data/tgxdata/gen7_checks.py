"""Spot checks of well-known Sun, Moon, Ultra Sun and Ultra Moon facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_gen7.py or gen7_curated.py fails
validation. Sources (facts only): Bulbapedia's island challenge, kahuna, Elite Four, Champion, rival,
move, version-exclusive and location pages, and PKHeX's tables of the games.
"""

# Each kahuna's grand trial, in order.
KAHUNAS = {
    "sun_moon": {"hala": [("mankey", 14), ("makuhita", 14), ("crabrawler", 15)],
                 "olivia": [("nosepass", 26), ("boldore", 26), ("lycanroc_midnight", 27)],
                 "nanu": [("sableye", 38), ("krokorok", 38), ("persian_alola", 39)],
                 "hapu": [("dugtrio_alola", 47), ("gastrodon", 47), ("flygon", 47), ("mudsdale", 48)]},
    "ultra_sun_ultra_moon": {"hala": [("machop", 15), ("makuhita", 15), ("crabrawler", 16)],
                             "olivia": [("anorith", 27), ("lileep", 27), ("lycanroc_midnight", 28)],
                             "nanu": [("sableye", 43), ("krokorok", 43), ("persian_alola", 44)],
                             "hapu": [("golurk", 53), ("gastrodon", 53), ("flygon", 53), ("mudsdale", 54)]},
}
# The Totem of each trial and its level.
TOTEMS = {
    "sun": {"ilima_trial": ("gumshoos", 12), "lana_trial": ("wishiwashi", 20), "kiawe_trial": ("salazzle", 22),
            "mallow_trial": ("lurantis", 24), "sophocles_trial": ("vikavolt", 29), "acerola_trial": ("mimikyu", 33),
            "kommo_o_trial": ("kommo_o", 45)},
    "moon": {"ilima_trial": ("raticate_alola", 12), "lana_trial": ("wishiwashi", 20), "kiawe_trial": ("salazzle", 22),
             "mallow_trial": ("lurantis", 24), "sophocles_trial": ("vikavolt", 29), "acerola_trial": ("mimikyu", 33),
             "kommo_o_trial": ("kommo_o", 45)},
    "ultra_sun": {"ilima_trial": ("gumshoos", 12), "lana_trial": ("araquanid", 20), "kiawe_trial": ("marowak_alola", 22),
                  "mallow_trial": ("lurantis", 24), "sophocles_trial": ("togedemaru", 33), "acerola_trial": ("mimikyu", 35),
                  "kommo_o_trial": ("kommo_o", 49), "mina_trial": ("ribombee", 55)},
    "ultra_moon": {"ilima_trial": ("raticate_alola", 12), "lana_trial": ("araquanid", 20), "kiawe_trial": ("marowak_alola", 22),
                   "mallow_trial": ("lurantis", 24), "sophocles_trial": ("togedemaru", 33), "acerola_trial": ("mimikyu", 35),
                   "kommo_o_trial": ("kommo_o", 49), "mina_trial": ("ribombee", 55)},
}
# Each Elite Four member's ace.
ACES = {"sun_moon": {"hala_e4": ("crabominable", 55), "olivia_e4": ("lycanroc_midnight", 55), "acerola_e4": ("palossand", 55),
                     "kahili": ("toucannon", 55)},
        "ultra_sun_ultra_moon": {"molayne_e4": ("dugtrio_alola", 57), "olivia_e4": ("lycanroc_midnight", 57), "acerola_e4": ("palossand", 57),
                                 "kahili": ("toucannon", 57)}}
# Hau picks the starter that is weak to yours; the Champion's is the strong one in Sun and Moon (Kukui), the weak one in the Ultra games (Hau).
WEAK_TO = {"rowlet": "popplio", "litten": "rowlet", "popplio": "litten"}
FINAL = {"rowlet": "decidueye", "litten": "incineroar", "popplio": "primarina"}
# Bulbapedia, "Version-exclusive Pokémon" (wild): this version's, the other's.
EXCLUSIVE = {
    "sun": ({"passimian", "turtonator", "cottonee", "rufflet", "vulpix_alola", "solgaleo", "buzzwole", "kartana"},
            {"oranguru", "drampa", "petilil", "vullaby", "sandshrew_alola", "lunala", "pheromosa", "celesteela"}),
    "moon": ({"oranguru", "drampa", "petilil", "vullaby", "sandshrew_alola", "lunala", "pheromosa", "celesteela"},
             {"passimian", "turtonator", "cottonee", "rufflet", "vulpix_alola", "solgaleo", "buzzwole", "kartana"}),
    "ultra_sun": ({"passimian", "turtonator", "houndour", "golett", "clauncher", "solgaleo", "blacephalon", "ho_oh", "groudon"},
                  {"oranguru", "drampa", "electrike", "baltoy", "skrelp", "lunala", "stakataka", "lugia", "kyogre"}),
    "ultra_moon": ({"oranguru", "drampa", "electrike", "baltoy", "skrelp", "lunala", "stakataka", "lugia", "kyogre"},
                   {"passimian", "turtonator", "houndour", "golett", "clauncher", "solgaleo", "blacephalon", "ho_oh", "groudon"}),
}
COVER = {"sun": "solgaleo", "moon": "lunala", "ultra_sun": "solgaleo", "ultra_moon": "lunala"}


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    ultra = game.startswith("ultra_")
    vg = "ultra_sun_ultra_moon" if ultra else "sun_moon"
    g = D["g"]
    fact(f"Complete, version group {vg}, Elio and Selene, Generation VII",
         g["status"] == "complete" and g["version_group"] == vg and g["generation"] == 7
         and [p["id"] for p in g["players"]] == ["elio", "selene"])
    crystals = ["normalium", "fightinium", "waterium", "firium", "grassium", "rockium", "electrium", "ghostium", "darkinium"] + (
        ["dragonium", "fairium", "groundium"] if ultra else ["groundium", "dragonium"])
    fact(f"{len(crystals)} Z-Crystals stand in for badges, in story order, each won from a trial or a grand trial",
         [b["id"] for b in g["badges"]] == crystals and all(b["boss"] for b in g["badges"]))
    fact("No HMs: the seven Poké Rides open the way, each from its island's challenge",
         len(g["field_moves"]) == 7 and all(f["hm"] is None for f in g["field_moves"].values())
         and g["field_moves"]["lapras_paddle"]["requires"] == ["badge:waterium"])

    ch = D["types"]["chart"]
    fact("Gen 6+ type chart: 18 types, Fairy beats Dragon, Steel doesn't resist Ghost or Dark",
         len(ch) == 18 and ch["fairy"]["dragon"] == 2 and ch["dragon"]["fairy"] == 0 and ch["ghost"]["steel"] == 1 and ch["dark"]["steel"] == 1)
    mv = D["moves"]
    fact("Gen 7 moves: Sparkling Aria (Water, 90), Darkest Lariat (Dark, 85), Spirit Shackle (Ghost, 80); Leech Life 80",
         mv["sparkling_aria"]["type"] == "water" and mv["sparkling_aria"]["power"] == 90 and mv["darkest_lariat"]["power"] == 85
         and mv["spirit_shackle"]["type"] == "ghost" and mv["leech_life"]["power"] == 80)
    fact("Key items say what they open, as text (the Fishing Rod, the Ride Pager)",
         all(isinstance(i.get("unlocks", ""), str) for i in D["items"].values())
         and all(i.get("unlocks") for i in D["items"].values() if i["id"] in ("fishing_rod", "ride_pager", "z_ring")))
    olivia = D["trainers"][next(v["trainer"] for b in D["bosses"] if b["id"] == "olivia" for v in b["variants"])]
    fact("Olivia's Lycanroc is the Midnight Form", olivia["party"][-1]["species"] == "lycanroc_midnight")
    fact("Every move's power is a number: 0 for status moves, 1 where it varies (Guillotine, Low Kick)",
         all(isinstance(m["power"], int) for m in mv.values()) and mv["growl"]["power"] == 0
         and mv["guillotine"]["power"] == 1 and mv["low_kick"]["power"] == 1)
    fact("Z-Moves are not moves here (Breakneck Blitz, Catastropika)", "breakneck_blitz" not in mv and "catastropika" not in mv)
    fact("Photon Geyser only from Ultra Sun and Ultra Moon's learnsets",
         ("photon_geyser" in {m for lv, m in D["learn"]["necrozma"]["level_up"]}) == ultra)
    M = D["machines"]
    fact("100 TMs and no HMs: TM01 Work Up, TM94 Surf, TM76 Fly, TM98 Waterfall, TM100 Confide",
         sum(k.startswith("tm") for k in M) == 100 and not any(k.startswith("hm") for k in M) and M["tm01"]["move"] == "work_up"
         and M["tm94"]["move"] == "surf" and M["tm76"]["move"] == "fly" and M["tm98"]["move"] == "waterfall" and M["tm100"]["move"] == "confide")

    S = D["species"]
    n = 807 if ultra else 802
    fact(f"{n} species, with the 18 Alolan forms",
         max(s["dex"] for s in S.values()) == n and sum(s["id"].endswith("_alola") for s in S.values()) == 18)
    fact("Types read from the games: Alolan Rattata Dark/Normal, Decidueye Grass/Ghost, Incineroar Fire/Dark, Alolan Raichu Electric/Psychic",
         S["rattata_alola"]["types"] == ["dark", "normal"] and S["decidueye"]["types"] == ["grass", "ghost"]
         and S["incineroar"]["types"] == ["fire", "dark"] and S["raichu_alola"]["types"] == ["electric", "psychic"])
    fact("Gen 7 changes: Gengar's Cursed Body, Pelipper's Drizzle, Arbok's Attack 95",
         S["gengar"]["abilities"] == ["cursed_body"] and "drizzle" in S["pelipper"]["abilities"] and S["arbok"]["base_stats"]["atk"] == 95)
    rr = {e["to"]: e for e in S["rockruff"]["evolutions"]}
    fact("Rockruff: Midday by day, Midnight by night; Cubone becomes Alolan Marowak at night",
         rr["lycanroc"].get("condition") == "day" and rr["lycanroc_midnight"].get("condition") == "night"
         and any(e["to"] == "marowak_alola" and e.get("condition") == "night" for e in S["cubone"]["evolutions"]))
    fact(f"Cosmoem evolves into {COVER[game].title()} only", [e["to"] for e in S["cosmoem"]["evolutions"]] == [COVER[game]])
    mine, theirs = EXCLUSIVE[game]
    fact("Version exclusives: " + ", ".join(sorted(mine)) + " here, not the other version's",
         all(S[s]["version_exclusive"] == game for s in mine) and not any(S[s]["obtainable"] for s in theirs))

    enc = D["enc"]
    tables = [m for e in enc for m in e["methods"]]
    methods = {m["method"] for m in tables}
    fact("Every table sums to 100; SOS and Island Scan are their own approximate or daily tables",
         all(sum(s["rate"] for s in m["species"]) == 100 for m in tables) and {"sos", "island_scan"} <= methods
         and all(m.get("approximate") for m in tables if m["method"] == "sos")
         and all(len(m["conditions"]) == 1 and m["conditions"][0].startswith("daily:") for m in tables if m["method"] == "island_scan"))
    fact("Day and night tables: Route 1 has Alolan Rattata at night, Yungoos by day",
         any("time:night" in m.get("conditions", []) and "rattata_alola" in {s["species"] for s in m["species"]}
             for e in enc if e["location"] == "route_1" for m in e["methods"] if m["method"] == "land")
         and any("time:day" in m.get("conditions", []) and "yungoos" in {s["species"] for s in m["species"]}
                 for e in enc if e["location"] == "route_1" for m in e["methods"] if m["method"] == "land"))
    fact("Fishing needs the Fishing Rod, surfing needs Lapras Paddle",
         all(m["requires"] == ["item:fishing_rod"] for m in tables if m["method"] in ("fishing_rod", "fishing_bubbles"))
         and all(m["requires"] == ["field_move:lapras_paddle"] for m in tables if m["method"] == "surf"))
    fact("The Fishing Rod comes from Lana, after her trial",
         any(p["item"] == "fishing_rod" and "badge:waterium" in p["requires"] for p in D["placements"]))
    tms = {p["item"] for p in D["placements"] if p["item"].startswith("tm")}
    fact("Every TM has a place to find or buy it", len(tms) == 100)

    sp = {x["id"]: x for x in D["special"]}
    st = sp["starter"]
    fact("Starters Rowlet, Litten, Popplio at Lv5 from Kukui, " + ("on Route 1" if ultra else "in Iki Town"),
         st["species_options"] == ["rowlet", "litten", "popplio"] and st["level"] == 5 and st["location"] == ("route_1" if ultra else "iki_town"))
    fact("The Tapu and the Ultra Beasts wait for the Hall of Fame",
         all("flag:champion" in sp[t]["requires"] for t in ("tapu_koko", "tapu_bulu", "tapu_fini", "tapu_lele", "ultra_beasts")))
    fact("Type: Null from Gladion after the Hall of Fame, Lv" + ("60" if ultra else "40"),
         sp["type_null"]["level"] == (60 if ultra else 40) and "flag:champion" in sp["type_null"]["requires"])

    bosses = {b["id"]: b for b in D["bosses"]}
    T = D["trainers"]

    def party(bid, i=0):
        return [(m["species"], m["level"]) for m in T[bosses[bid]["variants"][i]["trainer"]]["party"]]

    for kahuna, team in KAHUNAS[vg].items():
        fact(f"{kahuna.title()}'s grand trial: " + ", ".join(f"{s.replace('_alola', ' (Alolan)').replace('_midnight', ' (Midnight)').title()} {lv}" for s, lv in team),
             party(kahuna) == team and bosses[kahuna]["level_cap"] == max(lv for _, lv in team))
    for trial, (totem, lv) in TOTEMS[game].items():
        b = bosses[trial]
        fact(f"{trial.replace('_', ' ').title()}: Totem {totem.replace('_alola', ' (Alolan)').title()} Lv{lv}, with its aura in the notes",
             party(trial)[0] == (totem, lv) and "aura" in b.get("notes", ""))
    for member, (ace, lv) in ACES[vg].items():
        fact(f"{member.removesuffix('_e4').title()}'s ace is {ace.replace('_alola', ' (Alolan)').replace('_midnight', ' (Midnight)').title()} Lv{lv}", party(member)[-1] == (ace, lv))
    champ = bosses["hau_champion" if ultra else "kukui"]
    fact("The Champion battle is keyed by starter, ending in " + ("the starter yours is strong against (Hau)" if ultra else "the starter strong against yours (Kukui)"),
         len(champ["variants"]) == 3 and all(
             T[v["trainer"]]["party"][-1]["species"] == FINAL[WEAK_TO[v["player_starter"]] if ultra else
                                                            next(k for k, w in WEAK_TO.items() if w == v["player_starter"])]
             for v in champ["variants"]))
    first = bosses["hau_route_1" if ultra else "hau_iki_town"]
    fact("Hau's first team is the starter weak to yours",
         all([m["species"] for m in T[v["trainer"]]["party"]] == [WEAK_TO[v["player_starter"]]] for v in first["variants"]))
    fact("Every boss has a nuzlocke.app id but Hau at Diglett's Tunnel, which nuzlocke.app leaves out",
         all(bool(b.get("nzsav")) == (bid != "hau_diglett_tunnel") for bid, b in bosses.items()))
    order = [b["badge"] for b in D["bosses"] if b.get("badge")]
    fact("Trials and grand trials come in Z-Crystal order on the timeline", order == crystals)
    if ultra:
        nec = [b["id"] for b in D["bosses"]].index("ultra_necrozma")
        fact("Mina's trial and her captains come after Ultra Necrozma",
             all([b["id"] for b in D["bosses"]].index(x) > nec for x in bosses if x.endswith("_captain") or x == "mina_trial"))
    fact("The ruleset hints cover the Exp. Share and SOS calls",
         any("Exp. Share" in h for h in g.get("rule_hints", [])) and any("SOS" in h for h in g.get("rule_hints", [])))
    return c
