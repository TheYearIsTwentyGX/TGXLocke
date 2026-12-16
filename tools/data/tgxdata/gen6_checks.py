"""Spot checks of well-known X, Y, Omega Ruby and Alpha Sapphire facts, run by validate.py.

Each fact is read from the generated data, so a regression in build_gen6.py or gen6_curated.py fails
validation. Sources (facts only): Bulbapedia's gym leader, Elite Four, champion, rival, move,
version-exclusive and location pages, and its Generation VI type chart.
"""

GYMS = {
    "x_y": {
        "viola": [("surskit", 10), ("vivillon", 12)],
        "grant": [("amaura", 25), ("tyrunt", 25)],
        "korrina": [("mienfoo", 29), ("machoke", 28), ("hawlucha", 32)],
        "ramos": [("jumpluff", 30), ("weepinbell", 31), ("gogoat", 34)],
        "clemont": [("emolga", 35), ("magneton", 35), ("heliolisk", 37)],
        "valerie": [("mawile", 38), ("mr_mime", 39), ("sylveon", 42)],
        "olympia": [("sigilyph", 44), ("slowking", 45), ("meowstic", 48)],
        "wulfric": [("abomasnow", 56), ("cryogonal", 55), ("avalugg", 59)],
    },
    "omega_ruby_alpha_sapphire": {
        "roxanne": [("geodude", 12), ("nosepass", 14)],
        "brawly": [("machop", 14), ("makuhita", 16)],
        "wattson": [("magnemite", 19), ("voltorb", 19), ("magneton", 21)],
        "flannery": [("slugma", 26), ("numel", 26), ("torkoal", 28)],
        "norman": [("slaking", 28), ("vigoroth", 28), ("slaking", 30)],
        "winona": [("swellow", 33), ("pelipper", 33), ("skarmory", 33), ("altaria", 35)],
        "tate_and_liza": [("lunatone", 45), ("solrock", 45)],
        "wallace": [("luvdisc", 44), ("whiscash", 44), ("sealeo", 44), ("seaking", 44), ("milotic", 46)],
    },
}
# Each Elite Four member's ace and the champion's Mega Evolving ace.
ACES = {
    "x_y": {"malva": ("talonflame", 65), "siebold": ("barbaracle", 65), "wikstrom": ("aegislash", 65), "drasna": ("noivern", 65),
            "diantha": ("gardevoir", 68)},
    "omega_ruby_alpha_sapphire": {"sidney": ("absol", 52), "phoebe": ("dusknoir", 53), "glacia": ("walrein", 54),
                                  "drake": ("salamence", 55), "steven": ("metagross", 59)},
}
CHAMPION_STONE = {"x_y": ("diantha", "gardevoirite"), "omega_ruby_alpha_sapphire": ("steven", "metagrossite")}
# The rival's starter is the one strong against the player's.
BEATS = {"chespin": "fennekin", "fennekin": "froakie", "froakie": "chespin", "treecko": "torchic", "torchic": "mudkip", "mudkip": "treecko"}
# Bulbapedia, "Version-exclusive Pokémon" (wild): this version's, the other's.
EXCLUSIVE = {
    "x": ({"swirlix", "clauncher", "staryu", "pinsir"}, {"spritzee", "skrelp", "shellder", "heracross"}),
    "y": ({"spritzee", "skrelp", "shellder", "heracross"}, {"swirlix", "clauncher", "staryu", "pinsir"}),
    "omega_ruby": ({"zangoose", "groudon", "latios"}, {"seviper", "kyogre", "latias"}),
    "alpha_sapphire": ({"seviper", "kyogre", "latias"}, {"zangoose", "groudon", "latios"}),
}
COVER = {"x": "xerneas", "y": "yveltal", "omega_ruby": "groudon", "alpha_sapphire": "kyogre"}
EON = {"omega_ruby": "latios", "alpha_sapphire": "latias"}


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    xy = game in ("x", "y")
    vg = "x_y" if xy else "omega_ruby_alpha_sapphire"
    g = D["g"]
    players = ["calem", "serena"] if xy else ["brendan", "may"]
    status = "complete" if xy else "preview"
    fact(f"{status.title()}, version group {vg}, {players[0].title()} and {players[1].title()}",
         g["status"] == status and g["version_group"] == vg and [p["id"] for p in g["players"]] == players)
    badges = ["bug", "cliff", "rumble", "plant", "voltage", "fairy", "psychic", "iceberg"] if xy else \
        ["stone", "knuckle", "dynamo", "heat", "balance", "feather", "mind", "rain"]
    fact("Eight badges in order", [b["id"] for b in g["badges"]] == badges)
    fact("An HM needs its Badge to be used outside battle",
         all(f"badge:{f['badge']}" in f["requires"] and f"item:{f['hm']}" in f["requires"] for f in g["field_moves"].values()))

    ch = D["types"]["chart"]
    fact("Gen 6 type chart: 18 types; Fairy beats Dragon, Fighting and Dark, Dragon can't touch it; Steel no longer resists Ghost or Dark",
         g["generation"] == 6 and len(ch) == 18 and ch["fairy"]["dragon"] == 2 and ch["fairy"]["fighting"] == 2 and ch["fairy"]["dark"] == 2
         and ch["dragon"]["fairy"] == 0 and ch["poison"]["fairy"] == 2 and ch["steel"]["fairy"] == 2
         and ch["ghost"]["steel"] == 1 and ch["dark"]["steel"] == 1)

    mv = D["moves"]
    fact("Gen 6 moves: Moonblast (Fairy, 95), Charm and Moonlight Fairy-type, Thunderbolt and Surf 90, Hurricane 110, Knock Off 65",
         mv["moonblast"]["type"] == "fairy" and mv["moonblast"]["power"] == 95 and mv["charm"]["type"] == "fairy"
         and mv["moonlight"]["type"] == "fairy" and mv["thunderbolt"]["power"] == 90 and mv["surf"]["power"] == 90
         and mv["hurricane"]["power"] == 110 and mv["knock_off"]["power"] == 65)
    fact("Every move's power is a number: 0 for status moves, 1 where it varies (Guillotine, Low Kick)",
         all(isinstance(m["power"], int) for m in mv.values()) and mv["growl"]["power"] == 0
         and mv["guillotine"]["power"] == 1 and mv["low_kick"]["power"] == 1)
    M = D["machines"]
    hms = 5 if xy else 7
    fact(f"100 TMs and {hms} HMs: TM99 Dazzling Gleam, " + ("TM94 Rock Smash" if xy else "TM94 Secret Power, HM06 Rock Smash, HM07 Dive"),
         sum(k.startswith("tm") for k in M) == 100 and sum(k.startswith("hm") for k in M) == hms and M["tm99"]["move"] == "dazzling_gleam"
         and (M["tm94"]["move"] == "rock_smash" if xy else M["tm94"]["move"] == "secret_power" and M["hm06"]["move"] == "rock_smash"
              and M["hm07"]["move"] == "dive"))

    S = D["species"]
    fact("721 species; Clefairy is Fairy, Azumarill, Gardevoir and Mawile gain Fairy",
         len(S) == 721 and S["clefairy"]["types"] == ["fairy"] and S["azumarill"]["types"] == ["water", "fairy"]
         and S["gardevoir"]["types"] == ["psychic", "fairy"] and S["mawile"]["types"] == ["steel", "fairy"])
    fact("Gen 6 stat changes: Pikachu Defense 40, Alakazam Special Defense 95, Pidgeot Speed 101",
         S["pikachu"]["base_stats"]["def"] == 40 and S["alakazam"]["base_stats"]["spd"] == 95 and S["pidgeot"]["base_stats"]["spe"] == 101)
    fact("Hidden Abilities: Froakie Protean, Fennekin Magician, Chespin Bulletproof; Sylveon from Eevee with a Fairy move; Goodra in the rain",
         S["froakie"].get("hidden_ability") == "protean" and S["fennekin"].get("hidden_ability") == "magician"
         and S["chespin"].get("hidden_ability") == "bulletproof"
         and any(e["to"] == "sylveon" and e.get("condition") == "knows_type_fairy" for e in S["eevee"]["evolutions"])
         and any(e["to"] == "goodra" and e.get("condition") == "rain" for e in S["sliggoo"]["evolutions"]))
    mine, theirs = EXCLUSIVE[game]
    fact("Version exclusives: " + ", ".join(sorted(mine)) + " here, not the other version's",
         all(S[s]["version_exclusive"] == game for s in mine) and not any(S[s]["obtainable"] for s in theirs))

    enc = D["enc"]
    tables = [m for e in enc for m in e["methods"]]
    methods = {m["method"] for m in tables}
    fact("Hordes are their own tables, and every table sums to 100",
         "horde" in methods and all(sum(s["rate"] for s in m["species"]) == 100 for m in tables))
    if xy:
        fact("X and Y's methods: flowers, rough terrain, ceiling drops, rustling bushes and trash cans",
             {"yellow_flowers", "red_flowers", "purple_flowers", "rough_terrain", "ceiling", "rustling_bush", "trash_can"} <= methods)
        route2 = {s["species"] for e in enc if e["location"] == "route_2" for m in e["methods"] if m["method"] == "land" for s in m["species"]}
        bug = "weedle" if game == "x" else "caterpie"
        fact(f"Route 2's grass: Fletchling, Bunnelby, Scatterbug and {bug.title()}", {"fletchling", "bunnelby", "scatterbug", bug} <= route2)
        fact("Rock Smash needs TM94 (no HM in X and Y)", all(m["requires"] == ["item:tm94"] for m in tables if m["method"] == "rock_smash"))
    else:
        route101 = {s["species"] for e in enc if e["location"] == "route_101" for m in e["methods"] if m["method"] == "land" for s in m["species"]}
        fact("Route 101's grass: Zigzagoon, Wurmple and Poochyena", {"zigzagoon", "wurmple", "poochyena"} <= route101)
        fact("Underwater seaweed needs Dive; Rock Smash needs HM06",
             all(m["requires"] == ["field_move:dive"] for m in tables if m["method"] == "seaweed") and "seaweed" in methods
             and all(m["requires"] == ["field_move:rock_smash"] for m in tables if m["method"] == "rock_smash"))
        fact("DexNav-only Pokémon are noted, not tabled (Route 104: Chatot, Pidove, Sewaddle)",
             all(n in next(l for l in D["locs"] if l["id"] == "route_104").get("notes", "") for n in ("Chatot", "Pidove", "Sewaddle")))
    fact("Fishing needs its rod, surfing needs Surf",
         all(m["requires"] == [f"item:{m['method']}"] for m in tables if m["method"].endswith("_rod"))
         and all(m["requires"] == ["field_move:surf"] for m in tables if m["method"] == "surf"))

    sp = {x["id"]: x for x in D["special"]}
    if xy:
        st = sp["starter"]
        fact("Starters Chespin, Fennekin, Froakie at Lv5 in Aquacorde Town; a Kanto starter at Lv10 in Lumiose City",
             sorted(st["species_options"]) == ["chespin", "fennekin", "froakie"] and st["level"] == 5 and st["location"] == "aquacorde_town"
             and sorted(sp["kanto_starter"]["species_options"]) == ["bulbasaur", "charmander", "squirtle"] and sp["kanto_starter"]["level"] == 10)
        fact("Lucario Lv32 from Korrina, Lapras Lv30 on Route 12, Snorlax Lv15 behind the Poké Flute",
             sp["lucario"]["level"] == 32 and sp["lapras"]["level"] == 30 and sp["snorlax"]["level"] == 15 and "item:poke_flute" in sp["snorlax"]["requires"])
        roam = {x["condition"]["player_starter"]: x["species"] for x in D["special"] if x["type"] == "roamer"}
        fact("The roaming bird follows the starter: Chespin Articuno, Fennekin Zapdos, Froakie Moltres; after the Hall of Fame",
             roam == {"chespin": "articuno", "fennekin": "zapdos", "froakie": "moltres"}
             and all("flag:champion" in x["requires"] for x in D["special"] if x["type"] == "roamer"))
        fact(f"{COVER[game].title()} at Lv50 in the Secret HQ; Zygarde and Mewtwo at Lv70 after the Hall of Fame; the Friend Safari is approximate",
             sp["cover_legendary"]["species"] == COVER[game] and sp["cover_legendary"]["level"] == 50
             and sp["zygarde"]["level"] == 70 and sp["mewtwo"]["level"] == 70 and "flag:champion" in sp["mewtwo"]["requires"]
             and sp["friend_safari"].get("approximate") and "flag:champion" in sp["friend_safari"]["requires"])
    else:
        st = sp["starter"]
        fact("Starters Treecko, Torchic, Mudkip at Lv5 on Route 101", st["species_options"] == ["treecko", "torchic", "mudkip"]
             and st["level"] == 5 and st["location"] == "route_101")
        fact(f"{EON[game].title()} joins at Southern Island (Lv30); {COVER[game].title()} Lv45 in the Cave of Origin; Rayquaza Lv70 after the Delta Episode",
             sp["eon_pokemon"]["species"] == EON[game] and sp["eon_pokemon"]["level"] == 30
             and sp["cover_legendary"]["species"] == COVER[game] and sp["cover_legendary"]["level"] == 45
             and sp["rayquaza"]["level"] == 70 and "flag:delta_episode" in sp["rayquaza"]["requires"])
        fact("Beldum Lv1 after the Hall of Fame; Johto starters after the Hall of Fame",
             sp["beldum"]["level"] == 1 and "flag:champion" in sp["beldum"]["requires"] and "flag:champion" in sp["johto_starter"]["requires"])
        fact("The Mirage spots need the Eon Flute, given once Groudon or Kyogre is dealt with",
             all("item:eon_flute" in l["requires"] for l in D["locs"] if l["id"].startswith("mirage_"))
             and any(p["item"] == "eon_flute" and "boss:leader_seafloor_cavern" in p["requires"] for p in D["placements"]))

    bosses = {b["id"]: b for b in D["bosses"]}
    T = D["trainers"]

    def party(bid, i=0):
        return [(m["species"], m["level"]) for m in T[bosses[bid]["variants"][i]["trainer"]]["party"]]

    for leader, team in GYMS[vg].items():
        fact(f"{leader.replace('_', ' ').title()}'s team: " + ", ".join(f"{s.title()} {lv}" for s, lv in team),
             party(leader) == team and bosses[leader]["level_cap"] == max(lv for _, lv in team))
    for member, (ace, lv) in ACES[vg].items():
        fact(f"{member.title()}'s ace is {ace.title()} Lv{lv}", party(member)[-1] == (ace, lv))
    champ, stone = CHAMPION_STONE[vg]
    fact(f"{champ.title()}'s ace holds its Mega Stone", T[bosses[champ]["variants"][0]["trainer"]]["party"][-1].get("held_item") == stone)
    first = "rival_tower_of_mastery" if xy else "rival_route_103"
    rv = bosses[first]["variants"]
    fact("The rival is keyed by starter and player (six teams), with the starter strong against yours",
         len(rv) == 6 and {v["player"] for v in rv} == set(players)
         and all(BEATS[v["player_starter"]] in {m["species"] for m in T[v["trainer"]]["party"]}
                 or any(m["species"] in EVOS[BEATS[v["player_starter"]]] for m in T[v["trainer"]]["party"]) for v in rv))
    fact("Every boss has a nuzlocke.app id", all(b.get("nzsav") for b in bosses.values()))
    # Level caps follow the timeline, so a gym in a city passed early (Lumiose, Petalburg) must wait its turn.
    gym_order = [b["badge"] for b in D["bosses"] if b.get("badge")]
    fact("Gym leaders come in badge order on the timeline", gym_order == badges)
    league = [b["id"] for b in D["bosses"] if b["kind"] in ("elite_four", "champion")]
    fact("Postgame bosses come after the Champion",
         all(D["bosses"].index(b) > D["bosses"].index(bosses[league[-1]]) for b in D["bosses"] if b.get("postgame")))
    locs = {l["id"]: l for l in D["locs"]}
    fact("Victory Road needs the eighth badge", f"badge:{badges[-1]}" in locs["victory_road"]["requires"])
    fact("The ruleset hints include the Exp. Share", any("Exp. Share" in h for h in g.get("rule_hints", [])))
    return c


EVOS = {"fennekin": {"fennekin", "braixen", "delphox"}, "froakie": {"froakie", "frogadier", "greninja"},
        "chespin": {"chespin", "quilladin", "chesnaught"}, "treecko": {"treecko", "grovyle", "sceptile"},
        "torchic": {"torchic", "combusken", "blaziken"}, "mudkip": {"mudkip", "marshtomp", "swampert"}}
