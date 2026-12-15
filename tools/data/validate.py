#!/usr/bin/env python3
"""Validate the generated data in data/.

    python3 tools/data/validate.py [--game leafgreen] [--no-pokemondb]

1. Referential integrity: every species / move / item / ability / type / nature /
   location / area / trainer / requirement token referenced exists.
2. Encounter slot rates sum to 100 for every method.
3. Spot checks of well-known FRLG facts.
4. Cross-check a sample of FRLG learnsets against cached pokemondb.net pages
   (fetched by `fetch.py --pokemondb`), for both FireRed and LeafGreen;
   mismatches are reported, not fatal.

Exit status is non-zero if any check in 1–3 fails.
"""

import argparse
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tgxdata import hoenn_checks  # noqa: E402
DATA = HERE.parent.parent / "data"
CACHE = HERE / ".cache"

errors = []
notes = []
GAME_ORDER = ["leafgreen", "firered", "ruby", "sapphire", "emerald"]


def err(msg):
    errors.append(msg)


def check(cond, msg):
    if not cond:
        err(msg)
    return cond


def load(path):
    return json.loads((DATA / path).read_text(encoding="utf-8"))


def validate_game(game):
    g = load(f"games/{game}/game.json")
    shared = g["shared_data"]
    moves = {m["id"]: m for m in load(f"{shared}/moves.json")["moves"]}
    abilities = {a["id"] for a in load(f"{shared}/abilities.json")["abilities"]}
    types_doc = load(f"{shared}/types.json")
    types = {t["id"] for t in types_doc["types"]}
    natures = {n["id"] for n in load(f"{shared}/natures.json")["natures"]}
    machines = {m["item"]: m for m in load(f"{shared}/machines.json")["machines"]}
    species = {s["id"]: s for s in load(f"games/{game}/species.json")["species"]}
    learn = load(f"games/{game}/learnsets.json")["learnsets"]
    locs = load(f"games/{game}/locations.json")["locations"]
    enc = load(f"games/{game}/encounters.json")["encounters"]
    special = load(f"games/{game}/special_encounters.json")["special_encounters"]
    items = {i["id"]: i for i in load(f"games/{game}/items.json")["items"]}
    placements = load(f"games/{game}/item_locations.json")["item_locations"]
    trainers = {t["id"]: t for t in load(f"games/{game}/trainers.json")["trainers"]}
    bosses = load(f"games/{game}/bosses.json")["bosses"]
    tutors = load(f"games/{game}/tutors.json")["tutors"]
    loc_ids = {l["id"] for l in locs}
    area_ids = {a["id"] for l in locs for a in l["areas"]}
    area_loc = {a["id"]: l["id"] for l in locs for a in l["areas"]}
    badges = {b["id"] for b in g["badges"]}
    flags = {f["id"] for f in g["story_flags"]}
    field_moves = set(g["field_moves"])

    def req_ok(tokens, ctx):
        for t in tokens:
            kind, _, val = t.partition(":")
            ok = (kind == "badge" and val in badges) or (kind == "item" and val in items) or \
                 (kind == "field_move" and val in field_moves) or (kind == "flag" and val in flags)
            check(ok, f"{ctx}: bad requirement token {t!r}")

    def sp(x, ctx):
        check(x in species, f"{ctx}: unknown species {x!r}")

    def mv(x, ctx):
        check(x in moves, f"{ctx}: unknown move {x!r}")

    def it(x, ctx):
        check(x in items, f"{ctx}: unknown item {x!r}")

    def place(loc, area, ctx):
        check(loc in loc_ids, f"{ctx}: unknown location {loc!r}")
        if area is not None:
            check(area in area_ids, f"{ctx}: unknown area {area!r}")
            check(area_loc.get(area) == loc, f"{ctx}: area {area} is not in location {loc}")

    # ---- shared
    for m in machines.values():
        mv(m["move"], f"machine {m['item']}")
        it(m["item"], f"machine {m['item']}")
    for m in moves.values():
        check(m["type"] in types, f"move {m['id']}: type")
    check(len(types_doc["chart"]) == 17 and all(len(r) == 17 for r in types_doc["chart"].values()), "type chart is not 17x17")
    for fm in g["field_moves"].values():
        req_ok(fm["requires"], "field_moves")

    # ---- species & learnsets
    check(len(species) == 386, f"expected 386 species, got {len(species)}")
    for s in species.values():
        ctx = f"species {s['id']}"
        for t in s["types"]:
            check(t in types, f"{ctx}: type {t}")
        for a in s["abilities"]:
            check(a in abilities, f"{ctx}: ability {a}")
        for e in s["evolutions"]:
            sp(e["to"], ctx)
            if "item" in e:
                it(e["item"], ctx)
        for k in ("evolves_from", "family"):
            if s[k]:
                sp(s[k], ctx)
        for h in s["held_items"].values():
            it(h, ctx)
        for f in s["sprites"].values():
            check((DATA / f).exists(), f"{ctx}: missing sprite {f}")
    check(set(learn) == set(species), "learnsets keys != species")
    for sid, l in learn.items():
        ctx = f"learnset {sid}"
        for lvl, m in l["level_up"]:
            mv(m, ctx)
            check(1 <= lvl <= 100, f"{ctx}: level {lvl}")
        for x in l["machines"]:
            check(x in machines, f"{ctx}: machine {x}")
        for m in l["tutor"] + l["egg"] + l.get("special_tutor", []):
            mv(m, ctx)

    # ---- locations & timeline
    for l in locs:
        req_ok(l["requires"], f"location {l['id']}")
        for a in l["areas"]:
            req_ok(a.get("requires", []), f"area {a['id']}")
    orders = [t["order"] for t in g["timeline"]]
    check(orders == sorted(orders) and len(set(orders)) == len(orders), "timeline orders not strictly increasing")
    for t in g["timeline"]:
        check(t["id"] in (loc_ids if t["type"] == "location" else {b["id"] for b in bosses}), f"timeline: unknown {t}")

    # ---- encounters
    for e in enc:
        ctx = f"encounters {e['area']}/{e['variant']}"
        place(e["location"], e["area"], ctx)
        req_ok(e["requires"], ctx)
        for m in e["methods"]:
            req_ok(m["requires"], ctx)
            total = sum(s["rate"] for s in m["slots"])
            check(total == 100, f"{ctx} {m['method']}: slot rates sum to {total}")
            check(sum(s["rate"] for s in m["species"]) == 100, f"{ctx} {m['method']}: species rates != 100")
            for s in m["slots"]:
                sp(s["species"], ctx)
                check(s["min_level"] <= s["max_level"], f"{ctx}: level range")

    # ---- special encounters
    ids = Counter(x["id"] for x in special)
    check(all(v == 1 for v in ids.values()), f"duplicate special ids: {[k for k, v in ids.items() if v > 1]}")
    for x in special:
        ctx = f"special {x['id']}"
        if x["location"] is not None:
            place(x["location"], x.get("area"), ctx)
        else:
            check(x["type"] == "roamer", f"{ctx}: no location")
            for l in x["roam_locations"]:
                check(l in loc_ids, f"{ctx}: roam location {l}")
            for a in x["roam_areas"]:
                check(a in area_ids, f"{ctx}: roam area {a}")
        for s_ in ([x["species"]] if x.get("species") else x.get("species_options", [])):
            sp(s_, ctx)
        if x.get("requested_species"):
            sp(x["requested_species"], ctx)
        if x.get("held_item"):
            it(x["held_item"], ctx)
        if x.get("ability"):
            check(x["ability"] in abilities, ctx)
        if x.get("nature"):
            check(x["nature"] in natures, ctx)
        req_ok(x["requires"], ctx)

    # ---- items
    for p in placements:
        ctx = f"item_location {p['item']}@{p['area']}"
        it(p["item"], ctx)
        if p["method"] == "pickup":
            check(p["location"] is None and 0 < p["chance_percent"] <= 100, ctx)
        else:
            place(p["location"], p["area"], ctx)
        req_ok(p["requires"], ctx)
    for i in items.values():
        if "machine" in i:
            mv(i["machine"]["move"], f"item {i['id']}")

    # ---- trainers & bosses
    for t in trainers.values():
        ctx = f"trainer {t['id']}"
        place(t["location"], t["area"], ctx)
        for a in t.get("other_areas", []):
            check(a in area_ids, f"{ctx}: other area {a}")
        for x in t["items"]:
            it(x, ctx)
        for p in t["party"]:
            sp(p["species"], ctx)
            for m in p["moves"]:
                mv(m, ctx)
            check(1 <= len(p["moves"]) <= 4, f"{ctx}: {len(p['moves'])} moves")
            check(p["ability"] in abilities and p["nature"] in natures, f"{ctx}: ability/nature")
            if "held_item" in p:
                it(p["held_item"], ctx)
    for b in bosses:
        ctx = f"boss {b['id']}"
        place(b["location"], b["area"], ctx)
        for v in b["variants"]:
            check(v["trainer"] in trainers, f"{ctx}: trainer {v['trainer']}")
            if v["player_starter"]:
                check(v["player_starter"] in g["starters"], ctx)
        check(b["level_cap"] == max(trainers[v["trainer"]]["max_level"] for v in b["variants"]), f"{ctx}: level cap")
    for t in tutors:
        ctx = f"tutor {t['move']}"
        mv(t["move"], ctx)
        place(t["location"], t["area"], ctx)
        req_ok(t["requires"], ctx)
        for s_ in t.get("species", []):
            sp(s_, ctx)
    sets_path = DATA / shared / "sets.json"
    if sets_path.exists():
        for sid, sets in load(f"{shared}/sets.json")["species"].items():
            sp(sid, f"sets {sid}")
            for s_ in sets:
                ctx = f"sets {sid} {s_['format']} {s_['name']}"
                check(s_["role"] in ("physical", "special", "mixed", "defensive"), f"{ctx}: role")
                check(len(s_["moves"]) in range(1, 5) and all(s_["moves"]), f"{ctx}: move slots")
                for m in (m for slot in s_["moves"] for m in slot):
                    if m.startswith("hidden_power_"):
                        check(m.removeprefix("hidden_power_") in types, f"{ctx}: {m}")
                    else:
                        mv(m, ctx)
                for i in s_["items"]:
                    it(i, ctx)
                check(all(a in abilities for a in s_["abilities"]), f"{ctx}: abilities")
                check(all(n in natures for n in s_["natures"]), f"{ctx}: natures")
    else:
        err(f"{shared}/sets.json missing")

    return dict(g=g, species=species, learn=learn, enc=enc, special=special, placements=placements,
                trainers=trainers, bosses=bosses, moves=moves, types=types_doc, tutors=tutors, locs=locs)


# ------------------------------------------------------------------ spot checks

def land_species(D, area):
    out = set()
    for e in D["enc"]:
        if e["area"] == area and e["variant"] == "default":
            for m in e["methods"]:
                if m["method"] == "land":
                    out |= {s["species"] for s in m["species"]}
    return out


def all_wild(D):
    return {s["species"] for e in D["enc"] if e["variant"] == "default" for m in e["methods"] for s in m["species"]}


def spot_checks_leafgreen(D):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"spot check failed: {name}")

    fact("Route 1 (LG) has Pidgey and Rattata", {"pidgey", "rattata"} <= land_species(D, "route1"))
    fact("Viridian Forest (LG) has Caterpie, Weedle, Pikachu", {"caterpie", "weedle", "pikachu"} <= land_species(D, "viridian_forest"))
    wild = all_wild(D)
    fact("Ekans/Arbok (FR exclusives) never appear in LG wild tables", not ({"ekans", "arbok"} & wild))
    fact("Sandshrew and Vulpix appear in LG wild tables", {"sandshrew", "vulpix"} <= wild)
    fact("Every Old Rod table is 100% Magikarp", all(
        [s["species"] for s in m["species"]] == ["magikarp"] for e in D["enc"] for m in e["methods"] if m["method"] == "old_rod"))
    fact("TM28 (Dig) is a gift in Cerulean City (Rocket grunt)", any(
        p["item"] == "tm28" and p["method"] == "gift" and p["location"] == "cerulean_city" for p in D["placements"]))
    snor = {x["location"]: x["level"] for x in D["special"] if x["type"] == "static" and x["species"] == "snorlax"}
    fact("Snorlax statics on Routes 12 and 16 at Lv30", snor == {"route_12": 30, "route_16": 30})
    fact("Snorlax requires the Poké Flute", all("item:poke_flute" in x["requires"] for x in D["special"] if x.get("species") == "snorlax"))
    caps = {b["id"]: b["level_cap"] for b in D["bosses"]}
    fact("Brock level cap 14, Misty 21", caps["brock"] == 14 and caps["misty"] == 21)
    fact("Champion has 3 starter variants", len(next(b for b in D["bosses"] if b["id"] == "champion")["variants"]) == 3)
    fact("Pokémon Tower 3F land needs the Silph Scope", any(
        e["area"] == "pokemon_tower_3f" and "item:silph_scope" in e["methods"][0]["requires"] for e in D["enc"]))
    roam = {x["condition"]["player_starter"]: x["species"] for x in D["special"] if x["type"] == "roamer"}
    fact("Roamer: Bulbasaur->Entei, Charmander->Suicune, Squirtle->Raikou", roam == {"bulbasaur": "entei", "charmander": "suicune", "squirtle": "raikou"})
    gc = {x["species"]: (x["level"], x["cost"]["coins"]) for x in D["special"] if x["type"] == "game_corner"}
    fact("LG Game Corner has Pinsir (not Scyther), Abra Lv7 for 120 coins", "pinsir" in gc and "scyther" not in gc and gc["abra"] == (7, 120))
    fact("LG Deoxys has Defense Forme stats", D["species"]["deoxys"]["base_stats"]["def"] == 160)
    fact("Gen 3 split: Crunch is special, Earthquake physical", D["moves"]["crunch"]["category"] == "special" and D["moves"]["earthquake"]["category"] == "physical")
    ch = D["types"]["chart"]
    fact("Type chart: Normal->Ghost 0, Electric->Ground 0, Water->Fire 2", ch["normal"]["ghost"] == 0 and ch["electric"]["ground"] == 0 and ch["water"]["fire"] == 2)
    lick = next(x for x in D["special"] if x["type"] == "trade" and x["species"] == "lickitung")
    fact("LG Lickitung trade wants Slowbro", lick["requested_species"] == "slowbro")
    fact("Monean Chamber Unown: A + ?", next(s for e in D["enc"] if e["area"] == "seven_island_tanoby_ruins_monean_chamber" for m in e["methods"] for s in m["species"])["forms"] == ["A", "?"])
    fact("Altering Cave default table is Zubat only", land_species(D, "six_island_altering_cave") == {"zubat"})
    fact("Version exclusives: Sandshrew LG, Ekans FR", D["species"]["sandshrew"]["version_exclusive"] == "leafgreen" and D["species"]["ekans"]["version_exclusive"] == "firered")
    fact("Steelix/Crobat evolutions need the National Dex", all(
        e.get("requires_national_dex") for s in ("onix", "golbat") for e in D["species"][s]["evolutions"]))
    fact("Espeon/Umbreon marked impossible in FRLG", all(
        e.get("possible") is False for e in D["species"]["eevee"]["evolutions"] if e["to"] in ("espeon", "umbreon")))
    fact("15 one-time tutors + 3 Cape Brink moves", sum(t["one_time"] for t in D["tutors"]) == 15 and len(D["tutors"]) == 18)
    fact("Bulbasaur learns Vine Whip at 10 (FRLG)", [10, "vine_whip"] in D["learn"]["bulbasaur"]["level_up"])
    fact("Lapras gift Lv25 in Silph Co.", any(x["species"] == "lapras" and x["level"] == 25 and x["location"] == "silph_co" for x in D["special"] if x.get("species")))
    fact("Mewtwo Lv70 in Cerulean Cave", any(x["species"] == "mewtwo" and x["level"] == 70 and x["location"] == "cerulean_cave" for x in D["special"] if x.get("species")))
    fact("Every TM and HM has at least one placement (TM10 via Pickup, 5%)", all(
        any(p["item"] == m for p in D["placements"]) for m in [f"tm{n:02d}" for n in range(1, 51)] + [f"hm{n:02d}" for n in range(1, 8)])
        and any(p["item"] == "tm10" and p["method"] == "pickup" and p["chance_percent"] == 5 for p in D["placements"]))
    return c


def spot_checks_firered(D):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[firered] spot check failed: {name}")

    wild = all_wild(D)
    fact("Route 1 (FR) has Pidgey and Rattata", {"pidgey", "rattata"} <= land_species(D, "route1"))
    fact("Viridian Forest (FR) has Caterpie, Weedle, Pikachu", {"caterpie", "weedle", "pikachu"} <= land_species(D, "viridian_forest"))
    fact("FR wild tables have Ekans, Arbok, Oddish, Growlithe, Psyduck, Shellder, Electabuzz",
         {"ekans", "arbok", "oddish", "growlithe", "psyduck", "shellder", "electabuzz"} <= wild)
    fact("FR wild tables never have Sandshrew, Vulpix, Bellsprout, Slowpoke, Staryu, Magmar, Pinsir",
         not ({"sandshrew", "sandslash", "vulpix", "ninetales", "bellsprout", "weepinbell", "slowpoke", "slowbro", "staryu", "starmie", "magmar", "pinsir"} & wild))
    fact("Version exclusives are the FRLG lists", {s_ for s_, v in D["species"].items() if v["version_exclusive"] == "firered"} == {
        "ekans", "arbok", "oddish", "gloom", "vileplume", "bellossom", "psyduck", "golduck", "growlithe", "arcanine", "shellder", "cloyster",
        "scyther", "scizor", "electabuzz", "elekid", "wooper", "quagsire", "murkrow", "qwilfish", "delibird", "skarmory"})
    fact("Ekans is FR's, Sandshrew needs a trade", D["species"]["ekans"]["version_exclusive"] == "firered" and D["species"]["ekans"]["obtainable"]
         and D["species"]["sandshrew"]["version_exclusive"] == "leafgreen" and not D["species"]["sandshrew"]["obtainable"])
    fact("Electabuzz in the Power Plant, Scyther in the Safari Zone", "electabuzz" in land_species(D, "power_plant")
         and "scyther" in land_species(D, "safari_zone_center"))
    fact("Route 4 Super Rod is Horsea and Psyduck, not Krabby and Slowpoke", all(
        {"horsea", "psyduck"} <= {s_["species"] for s_ in m["species"]} and not ({"krabby", "slowpoke"} & {s_["species"] for s_ in m["species"]})
        for e in D["enc"] if e["area"] == "route4" and e["variant"] == "default" for m in e["methods"] if m["method"] == "super_rod"))
    fact("Magmar is nowhere in FR; Mt. Ember has no Magmar", "magmar" not in wild)
    gc = {x["species"]: (x["level"], x["cost"]["coins"]) for x in D["special"] if x["type"] == "game_corner"}
    fact("FR Game Corner prizes: Abra Lv9 180, Clefairy Lv8 500, Dratini Lv18 2800, Scyther Lv25 5500, Porygon Lv26 9999",
         gc == {"abra": (9, 180), "clefairy": (8, 500), "dratini": (18, 2800), "scyther": (25, 5500), "porygon": (26, 9999)})
    trades = {x["id"]: (x["species"], x["requested_species"]) for x in D["special"] if x["type"] == "trade"}
    fact("FR trades: Mr. Mime for Abra, Jynx for Poliwhirl, Farfetch'd for Spearow, Seel for Ponyta, Electrode for Raichu, Tangela for Venonat",
         all(trades[k] == v for k, v in {
             "trade_mr_mime": ("mr_mime", "abra"), "trade_jynx": ("jynx", "poliwhirl"), "trade_farfetchd": ("farfetchd", "spearow"),
             "trade_seel": ("seel", "ponyta"), "trade_electrode": ("electrode", "raichu"), "trade_tangela": ("tangela", "venonat")}.items()))
    fact("FR trades are the mirrored ones: Ms. Nido (Nidoran F) for Nidoran M, Nina (Nidorina) for Nidorino, Lickitung for Golduck",
         trades["trade_nidoran"] == ("nidoran_f", "nidoran_m") and trades["trade_nidorinoa"] == ("nidorina", "nidorino")
         and trades["trade_lickitung"] == ("lickitung", "golduck"))
    fact("FR has exactly 9 trades", len(trades) == 9)
    roam = {x["condition"]["player_starter"]: x["species"] for x in D["special"] if x["type"] == "roamer"}
    fact("Roamer: Bulbasaur->Entei, Charmander->Suicune, Squirtle->Raikou", roam == {"bulbasaur": "entei", "charmander": "suicune", "squirtle": "raikou"})
    fact("Starter options and Magikarp salesman", next(x for x in D["special"] if x["type"] == "starter")["species_options"] == ["bulbasaur", "charmander", "squirtle"]
         and any(x["species"] == "magikarp" and x["level"] == 5 for x in D["special"] if x.get("species")))
    fact("FR Deoxys has Attack Forme stats", D["species"]["deoxys"]["base_stats"]["atk"] == 180)
    fact("Deoxys's FR level-up moves are the Attack Forme's", [30, "superpower"] in D["learn"]["deoxys"]["level_up"])
    caps = {b["id"]: b["level_cap"] for b in D["bosses"]}
    fact("Brock level cap 14, Misty 21, Giovanni (gym) 50", caps["brock"] == 14 and caps["misty"] == 21 and caps["giovanni_viridian_gym"] == 50)
    fact("Champion has 3 starter variants", len(next(b for b in D["bosses"] if b["id"] == "champion")["variants"]) == 3)
    fact("Snorlax statics on Routes 12 and 16 at Lv30", {x["location"]: x["level"] for x in D["special"] if x["type"] == "static" and x["species"] == "snorlax"} == {"route_12": 30, "route_16": 30})
    fact("Lapras gift Lv25 in Silph Co., Mewtwo Lv70 in Cerulean Cave", any(x["species"] == "lapras" and x["level"] == 25 and x["location"] == "silph_co" for x in D["special"] if x.get("species"))
         and any(x["species"] == "mewtwo" and x["level"] == 70 and x["location"] == "cerulean_cave" for x in D["special"] if x.get("species")))
    fact("TM28 (Dig) is a gift in Cerulean City (Rocket grunt)", any(
        p["item"] == "tm28" and p["method"] == "gift" and p["location"] == "cerulean_city" for p in D["placements"]))
    fact("Every TM and HM has at least one placement (TM10 via Pickup, 5%)", all(
        any(p["item"] == m for p in D["placements"]) for m in [f"tm{n:02d}" for n in range(1, 51)] + [f"hm{n:02d}" for n in range(1, 8)])
        and any(p["item"] == "tm10" and p["method"] == "pickup" and p["chance_percent"] == 5 for p in D["placements"]))
    fact("15 one-time tutors + 3 Cape Brink moves", sum(t["one_time"] for t in D["tutors"]) == 15 and len(D["tutors"]) == 18)
    fact("Bulbasaur learns Vine Whip at 10", [10, "vine_whip"] in D["learn"]["bulbasaur"]["level_up"])
    fact("Game status is complete", D["g"]["status"] == "complete" and D["g"]["counterpart"] == "leafgreen")
    return c


def validate_registry():
    """data/registry.json is hand-maintained: check its shape, and that every generated game is listed or at least valid."""
    reg = load("registry.json")
    ids = [x["id"] for x in reg["games"]]
    check(len(ids) == len(set(ids)), "registry: duplicate game ids")
    accents = {"leaf", "tide", "ochre", "berry", "gold", "slate"}
    for x in reg["games"]:
        check(x["accent"] in accents, f"registry {x['id']}: unknown accent {x['accent']!r}")
        check(isinstance(x["generation"], int) and x["name"] and x["region"], f"registry {x['id']}: fields")
    for gdir in sorted((DATA / "games").iterdir()):
        g = json.loads((gdir / "game.json").read_text(encoding="utf-8"))
        check(g["id"] == gdir.name, f"{gdir.name}: game.json id {g['id']!r}")
        if g["id"] not in ids:
            notes.append(f"{g['id']} is not in data/registry.json; it will still appear in the picker, under generation {g['generation']}")
        else:
            entry = next(x for x in reg["games"] if x["id"] == g["id"])
            check(entry["generation"] == g["generation"] and entry["region"] == g["region"], f"registry {g['id']}: generation/region disagree with game.json")
    return reg


# ------------------------------------------------------------------ pokemondb

MOVE_ALIASES = {"feint_attack": "faint_attack", "high_jump_kick": "hi_jump_kick", "smelling_salts": "smelling_salt",
                "vise_grip": "vice_grip", "solar_beam": "solar_beam"}


def norm(slug):
    s = slug.replace("-", "_")
    s = MOVE_ALIASES.get(s, s)
    return re.sub(r"[^a-z0-9]", "", s)


def parse_pokemondb(path):
    t = path.read_text(encoding="utf-8")
    tabs = dict((name, tid) for tid, name in re.findall(r'href="#(tab-moves-\d+)"[^>]*>([^<]+)</a>', t))
    tid = tabs.get("FireRed/LeafGreen")
    if not tid:
        return None
    i = t.find(f'id="{tid}"')
    j = t.find('class="sv-tabs-panel', i + 10)
    seg = t[i:j if j > 0 else None]
    out = {"level_up": set(), "tm": set(), "hm": set(), "tutor": set(), "egg": set()}
    for part in re.split(r"<h3>", seg)[1:]:
        title = part[:part.index("</h3>")]
        rows = re.findall(r"<tr>(.*?)</tr>", part, re.S)
        for r in rows:
            mvm = re.search(r'href="/move/([a-z0-9-]+)"', r)
            if not mvm:
                continue
            move = norm(mvm.group(1))
            num = re.search(r'<td class="cell-num"[^>]*>(?:<[^>]+>)*\s*(\d+)', r)
            if "level up" in title:
                out["level_up"].add((int(num.group(1)), move))
            elif "by TM" in title:
                out["tm"].add(int(num.group(1)))
            elif "by HM" in title:
                out["hm"].add(int(num.group(1)))
            elif "Tutor" in title:
                out["tutor"].add(move)
            elif "Egg" in title:
                out["egg"].add(move)
    return out


def pokemondb_crosscheck(D):
    pdir = CACHE / "pokemondb"
    if not pdir.exists():
        notes.append("pokemondb cross-check skipped (run fetch.py --pokemondb)")
        return []
    results = []
    slug_to_id = {s["pokemondb_url"].rsplit("/", 1)[1]: sid for sid, s in D["species"].items()}
    for f in sorted(pdir.glob("*-moves-3.html")):
        slug = f.name[:-len("-moves-3.html")]
        sid = slug_to_id.get(slug)
        theirs = parse_pokemondb(f)
        if not sid or theirs is None:
            results.append((slug, ["could not parse page"]))
            continue
        if not any(theirs.values()):
            results.append((sid, ["pokemondb has no FRLG move rows for this page (forme-split species); not compared"]))
            continue
        l = D["learn"][sid]
        mine = {"level_up": {(lvl, norm(m)) for lvl, m in l["level_up"]},
                "tm": {int(x[2:]) for x in l["machines"] if x.startswith("tm")},
                "hm": {int(x[2:]) for x in l["machines"] if x.startswith("hm")},
                "tutor": {norm(m) for m in l["tutor"] + l.get("special_tutor", [])},
                "egg": {norm(m) for m in l["egg"]} if not l.get("egg_moves_from") else None}
        diffs = []
        for k in ("level_up", "tm", "hm", "tutor", "egg"):
            if mine[k] is None:
                continue
            a, b = mine[k], theirs[k]
            if a != b:
                diffs.append(f"{k}: only decomp={sorted(a - b)} only pokemondb={sorted(b - a)}")
        results.append((sid, diffs))
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-pokemondb", action="store_true")
    a = ap.parse_args()
    report = {}
    spot = {"leafgreen": spot_checks_leafgreen, "firered": spot_checks_firered}
    for game in GAME_ORDER + sorted(p.name for p in (DATA / "games").iterdir() if p.name not in GAME_ORDER):
        if not (DATA / "games" / game / "game.json").exists():
            continue
        D = validate_game(game)
        if game in spot:
            facts = spot[game](D)
        else:
            facts = hoenn_checks.spot_checks(game, D, check, land_species, all_wild)
        report[game] = (D, facts)
        g = D["g"]
        print(f"== {game}: " + ", ".join(f"{k}={v}" for k, v in g["counts"].items()))
        for name, ok in facts:
            print(f"  [{'ok' if ok else 'FAIL'}] {name}")
    validate_registry()
    if not a.no_pokemondb:
        for game in ("leafgreen", "firered"):
            if game not in report:
                continue
            res = pokemondb_crosscheck(report[game][0])
            if res:
                bad = [(s, d) for s, d in res if d and not any("not compared" in x for x in d)]
                skipped = [s for s, d in res if d and any("not compared" in x for x in d)]
                print(f"== pokemondb.net FRLG learnset cross-check ({game}): {len(res) - len(bad) - len(skipped)}/{len(res)} species identical"
                      + (f", {len(skipped)} not comparable ({', '.join(skipped)})" if skipped else ""))
                for s, d in bad:
                    for line in d:
                        print(f"  {s}: {line}")
    for n in notes:
        print("note:", n)
    if errors:
        print(f"\n{len(errors)} error(s):")
        for e in errors[:200]:
            print("  -", e)
        sys.exit(1)
    print("\nall integrity checks passed")


if __name__ == "__main__":
    main()
