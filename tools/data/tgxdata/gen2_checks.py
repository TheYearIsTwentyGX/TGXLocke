"""Spot checks of well-known Gold, Silver and Crystal facts, run by validate.py.

Each fact is checked against the generated data, so a regression in the Gen 2 readers or the
curated tables fails validation. Sources: the decomps themselves where a fact can be read
there (levels, rates, parties), otherwise Bulbapedia's location and walkthrough pages.
"""

# Version exclusives (Bulbapedia, "List of game-exclusive Pokémon in Gold and Silver"), checked on whole families.
EXCLUSIVES = {
    "gold": {"mankey", "primeape", "growlithe", "arcanine", "spinarak", "ariados", "gligar", "teddiursa", "ursaring", "mantine"},
    "silver": {"vulpix", "ninetales", "meowth", "persian", "ledyba", "ledian", "delibird", "skarmory", "phanpy", "donphan"},
}
# The rival leads the starter strong against the player's.
RIVAL_LEAD = {"chikorita": "cyndaquil", "cyndaquil": "totodile", "totodile": "chikorita"}


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    CR = game == "crystal"
    g = D["g"]
    special = D["special"]
    by_id = {x["id"]: x for x in special}
    bosses = {b["id"]: b for b in D["bosses"]}
    caps = {k: b["level_cap"] for k, b in bosses.items()}

    def tables(area, method):
        return [m for e in D["enc"] if e["area"] == area for m in e["methods"] if m["method"] == method]

    def table(area, method, *conds):
        return next((m for m in tables(area, method) if sorted(m.get("conditions", [])) == sorted(conds)), None)

    def species(m):
        return {s["species"] for s in m["species"]} if m else set()

    fact("Generation 2, the Gen 2 shared folder, its own version group, no abilities",
         g["generation"] == 2 and g["shared_data"] == "shared/gen2" and g["version_group"] == ("crystal" if CR else "gold_silver")
         and all(not s["abilities"] for s in D["species"].values()))
    day, night = table("route_29", "land", "time:day"), table("route_29", "land", "time:night")
    fact("Route 29: Pidgey and Sentret by day, Hoothoot (and no Pidgey) at night",
         {"pidgey", "sentret"} <= species(day) and "hoothoot" not in species(day)
         and "hoothoot" in species(night) and "pidgey" not in species(night) and table("route_29", "land", "time:morning") is not None)
    st = next(x for x in special if x["type"] == "starter")
    fact("Starters are Chikorita, Cyndaquil and Totodile at Lv5 in Elm's Lab",
         st["species_options"] == ["chikorita", "cyndaquil", "totodile"] and st["level"] == 5 and st["area"] == "elms_lab")
    fact("Level caps: Falkner 9, Whitney 20, Clair 40, Lance 50", (caps["falkner"], caps["whitney"], caps["clair"], caps["lance"]) == (9, 20, 40, 50))
    fact("Red is the optional post-game boss on Mt. Silver, Pikachu Lv81", bosses["red"]["location"] == "silver_cave"
         and bosses["red"].get("optional") and caps["red"] == 81
         and any(p["species"] == "pikachu" and p["level"] == 81 for p in D["trainers"]["red1"]["party"]))
    rival = bosses["rival_cherrygrove"]["variants"]
    fact("Cherrygrove rival: 3 variants, each leading the starter that beats the player's",
         len(rival) == 3 and all(D["trainers"][v["trainer"]]["party"][-1]["species"] == RIVAL_LEAD[v["player_starter"]] for v in rival))
    fact("16 badges with 8 Kanto leaders, all after the Champion", len(g["badges"]) == 16
         and all(bosses[b["boss"]].get("postgame") for b in g["badges"][8:]) and not any(bosses[b["boss"]].get("postgame") for b in g["badges"][:8]))
    fm = g["field_moves"]
    fact("Field moves: Surf needs the Fog Badge, Whirlpool the Glacier, Waterfall the Rising; Rock Smash only TM08",
         fm["surf"]["badge"] == "fog" and fm["whirlpool"]["badge"] == "glacier" and fm["waterfall"]["badge"] == "rising"
         and fm["rock_smash"]["requires"] == ["item:tm08"])
    sudo = by_id["sudowoodo"]
    fact("Sudowoodo: a Lv20 static on Route 36 that needs the SquirtBottle",
         sudo["level"] == 20 and sudo["location"] == "route_36" and "item:squirtbottle" in sudo["requires"])
    fact("Red Gyarados Lv30 at the Lake of Rage; Lapras Lv20 in Union Cave B2F; Snorlax Lv50 needs the EXPN Card",
         by_id["red_gyarados"]["level"] == 30 and by_id["lapras"]["level"] == 20 and by_id["lapras"]["area"] == "union_cave_b2f"
         and by_id["snorlax"]["level"] == 50 and "flag:expn_card" in by_id["snorlax"]["requires"])
    contest = by_id["bug_contest"]
    fact("Bug-Catching Contest: its own special encounter in the National Park, Scyther and Pinsir 5% each",
         contest["type"] == "bug_contest" and contest["location"] == "national_park" and sum(p["rate"] for p in contest["pool"]) == 100
         and {p["species"]: p["rate"] for p in contest["pool"]}.get("scyther") == 5 and {p["species"]: p["rate"] for p in contest["pool"]}.get("pinsir") == 5)
    fact("Swarms: Dunsparce in Dark Cave, Yanma on Route 35, Qwilfish by rod on Route 32",
         "dunsparce" in species(table("dark_cave_violet_entrance", "land", "swarm"))
         and any("yanma" in species(m) and "swarm" in m.get("conditions", []) for m in tables("route_35", "land"))
         and species(table("route_32", "super_rod", "swarm")) == {"qwilfish"})
    fact("Rock Smash in Cianwood: Krabby 90%, Shuckle 10%",
         {s["species"]: s["rate"] for s in table("cianwood_city", "rock_smash")["species"]} == {"krabby": 90, "shuckle": 10})
    fact("Headbutt: Route 29 has a common table and a rare-tree table", table("route_29", "headbutt") and table("route_29", "headbutt", "tree:rare"))
    fact("Gifts: Togepi egg after the Zephyr Badge, Eevee Lv20 from Bill, Shuckle Lv15, Tyrogue Lv10",
         "badge:zephyr" in by_id["togepi_egg"]["requires"] and by_id["eevee"]["level"] == 20 and by_id["shuckle"]["level"] == 15
         and by_id["tyrogue"]["level"] == 10)
    fact("Kenya the Spearow is a mail delivery, not a catch", by_id["kenya"]["species"] == "spearow" and by_id["kenya"].get("uncatchable"))
    kanto = [l for l in D["locs"] if l["region"] == "kanto"]
    fact("Kanto is post-game and needs the Champion", kanto and all(l["postgame"] and "flag:champion" in l["requires"] for l in kanto))
    chart = D["types"]["chart"]
    fact("Gen 2 type chart: Steel resists Ghost and Dark, Psychic can't touch Dark, Bite is special",
         chart["ghost"]["steel"] == 0.5 and chart["dark"]["steel"] == 0.5 and chart["psychic"]["dark"] == 0
         and D["moves"]["bite"]["category"] == "special" and D["moves"]["bite"]["type"] == "dark")
    roam = sorted(x["species"] for x in special if x["type"] == "roamer")
    if CR:
        fact("Crystal: Lugia and Ho-Oh Lv60; Suicune a Lv40 static in Tin Tower; Raikou and Entei roam",
             by_id["lugia"]["level"] == 60 and by_id["ho_oh"]["level"] == 60 and by_id["suicune"]["level"] == 40
             and by_id["suicune"]["location"] == "tin_tower" and roam == ["entei", "raikou"])
        egg = by_id["odd_egg"]
        fact("Crystal: the Odd Egg holds one of the seven babies", sorted(egg["species_options"])
             == sorted(["pichu", "cleffa", "igglybuff", "smoochum", "magby", "elekid", "tyrogue"]))
        fact("Crystal: Dratini gift Lv15 at the Dragon Shrine; Celebi is event-only", by_id["dratini"]["level"] == 15
             and by_id["celebi"].get("event_only"))
        fact("Crystal: the Goldenrod tutor teaches Flamethrower, Thunderbolt and Ice Beam for 4000 coins after the Champion",
             sorted(t["move"] for t in D["tutors"]) == ["flamethrower", "ice_beam", "thunderbolt"]
             and all(t["cost"] == {"coins": 4000} and "flag:champion" in t["requires"] for t in D["tutors"]))
        fact("Crystal: Wobbuffet is a 1500-coin Goldenrod prize; Larvitar Lv40 in Celadon",
             by_id["game_corner_goldenrod_city_wobbuffet"]["cost"] == {"coins": 1500}
             and by_id["game_corner_celadon_city_larvitar"]["level"] == 40)
        fact("Crystal: Chris or Kris, no version exclusives", [p["id"] for p in g["players"]] == ["chris", "kris"]
             and not any(s["version_exclusive"] for s in D["species"].values()))
    else:
        gold = game == "gold"
        fact("Ho-Oh Lv40 and Lugia Lv70 in Gold, the other way round in Silver",
             (by_id["ho_oh"]["level"], by_id["lugia"]["level"]) == ((40, 70) if gold else (70, 40)))
        fact("Raikou, Entei and Suicune all roam at Lv40", roam == ["entei", "raikou", "suicune"]
             and all(x["level"] == 40 for x in special if x["type"] == "roamer"))
        mine, theirs = ("gold", "silver") if gold else ("silver", "gold")
        ex = {s["id"]: s["version_exclusive"] for s in D["species"].values()}
        fact(f"{game.capitalize()} exclusives: {', '.join(sorted(EXCLUSIVES[mine])[:4])}… are {mine}'s, "
             f"{', '.join(sorted(EXCLUSIVES[theirs])[:4])}… {theirs}'s",
             all(ex[s] == mine for s in EXCLUSIVES[mine]) and all(ex[s] == theirs for s in EXCLUSIVES[theirs]))
        fact("Goldenrod prizes: Ekans in Gold, Sandshrew in Silver",
             ("game_corner_goldenrod_city_ekans" in by_id) == gold and ("game_corner_goldenrod_city_sandshrew" in by_id) != gold)
        fact("No move tutors and no player choice", not D["tutors"] and "players" not in g)
    return c
