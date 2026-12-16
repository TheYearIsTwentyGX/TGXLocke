#!/usr/bin/env python3
"""Validate the generated data in data/.

    python3 tools/data/validate.py [--no-pokemondb] [--overlay-dir app/src/test/resources/fixtures]

Every game under data/games is validated as the app loads it: a ROM hack is resolved over
its base (tgxdata/overlay.py).

1. Referential integrity: every species / move / item / ability / type / nature /
   location / area / trainer / requirement token referenced exists.
2. Encounter slot rates sum to 100 for every (method, conditions) table.
3. Spot checks of well-known facts, per game (SPOT_CHECKS).
4. Cross-check a sample of learnsets against cached pokemondb.net pages
   (fetched by `fetch.py --pokemondb`), for every game, against its own tab
   (FireRed/LeafGreen, Ruby/Sapphire, Emerald); mismatches are reported, not fatal.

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
DATA = HERE.parent.parent / "data"

from tgxdata import hack_checks, hgss_checks, hoenn_checks, platinum_checks, radred_checks, renegade_checks, runbun_checks, unbound_checks  # noqa: E402
from tgxdata import kaizo_checks  # noqa: E402
from tgxdata import dp_checks  # noqa: E402
from tgxdata import gen1_checks  # noqa: E402
from tgxdata import gen2_checks  # noqa: E402
from tgxdata import gen5_checks  # noqa: E402
from tgxdata import sgss_checks  # noqa: E402
from tgxdata import gen6_checks  # noqa: E402
from tgxdata import gen7_checks  # noqa: E402
from tgxdata import bdsp_checks  # noqa: E402
from tgxdata import gen8_checks  # noqa: E402
from tgxdata import gen9_checks  # noqa: E402
from tgxdata import redux_checks  # noqa: E402
from tgxdata.overlay import Resolver  # noqa: E402
from tgxdata.cachedir import CACHE  # noqa: E402

errors = []
notes = []
GAME_ORDER = ["red", "blue", "yellow", "leafgreen", "firered", "ruby", "sapphire", "emerald", "gold", "silver", "crystal"]


def err(msg):
    errors.append(msg)


def check(cond, msg):
    if not cond:
        err(msg)
    return cond


def load(path):
    return json.loads((DATA / path).read_text(encoding="utf-8"))


def story_order_ok(g, locs, bosses):
    """A free-order game's recommended order (the app's StoryOrder) must meet its own gates:
    nothing comes before a boss its gate names (boss:, badge:, badges:n, a field move's gates)."""
    by_loc = {l["id"]: l for l in locs}
    badge_boss = {b["id"]: b["boss"] for b in g["badges"]}
    fms = g["field_moves"]

    def met(t, beaten, depth=0):
        kind, _, val = t.partition(":")
        if kind == "boss":
            return val in beaten
        if kind == "badge":
            return badge_boss.get(val) in beaten
        if kind == "badges":
            return sum(1 for b in badge_boss.values() if b in beaten) >= int(val)
        if kind == "field_move" and depth < 5:
            return all(met(r, beaten, depth + 1) for r in fms.get(val, {}).get("requires", []))
        return True

    entries = sorted([(l["order"], 0, l["id"], l["requires"]) for l in locs] +
                     [(b["order"], 1, b["id"], b.get("requires", []) + by_loc[b["location"]]["requires"])
                      for b in bosses if b.get("before_gym") is None])
    beaten = set()
    for _, is_boss, eid, reqs in entries:
        for t in reqs:
            check(met(t, beaten), f"story order: {eid} comes before what {t!r} needs")
        if is_boss:
            beaten.add(eid)


def validate_game(game, resolver=None):
    """One game as the app loads it: a ROM hack is resolved over its base through tgxdata/overlay.py."""
    R = resolver or Resolver(DATA)
    r = R.resolve(game)
    g = r.game
    shared = g["shared_data"]
    own = DATA / "games" / game / "game.json"
    if r.is_hack and own.is_file():  # the APK bundles a game when its own game.json says complete (app/build.gradle.kts)
        check('"status"' in own.read_text(encoding="utf-8"), f"{game}: a hack's own game.json must state its status, or the app won't bundle it")

    def f(logical, key, default=None):
        doc = R.file(r, logical)
        if doc is None:
            check(default is not None, f"{game}: {logical} missing")
            return default
        return doc[key]

    moves = {m["id"]: m for m in f("moves", "moves")}
    # Abilities, natures and sets are optional (contract v2): Gen 1 and 2 have none.
    abilities = {a["id"] for a in f("abilities", "abilities", [])}
    types_doc = R.file(r, "types")
    types = {t["id"] for t in types_doc["types"]}
    natures = {n["id"] for n in f("natures", "natures", [])}
    machines = {m["item"]: m for m in f("machines", "machines", [])}
    species = {s["id"]: s for s in f("species", "species")}
    learn = f("learnsets", "learnsets")
    locs = f("locations", "locations")
    enc = f("encounters", "encounters")
    special = f("special_encounters", "special_encounters", [])
    items = {i["id"]: i for i in f("items", "items", [])}
    placements = f("item_locations", "item_locations", [])
    trainers = {t["id"]: t for t in f("trainers", "trainers")}
    bosses = f("bosses", "bosses")
    boss_ids = {b["id"] for b in bosses}
    tutors = f("tutors", "tutors", [])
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
                 (kind == "field_move" and val in field_moves) or (kind == "flag" and val in flags) or \
                 (kind == "boss" and val in boss_ids) or \
                 (kind == "badges" and val.isdigit() and 0 < int(val) <= len(badges))  # any n badges (Scarlet and Violet)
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
    n = len(types_doc["chart"])  # 15 (Gen 1), 17 (Gen 2-5), 18 (Gen 6+ or a Fairy hack)
    check(n in (15, 17, 18) and all(len(row) == n for row in types_doc["chart"].values()), f"type chart is not square 15/17/18 ({n})")
    check(set(types_doc["chart"]) <= types, "type chart rows are not all types")
    for fm in g["field_moves"].values():
        req_ok(fm["requires"], "field_moves")

    # ---- species & learnsets
    if not r.is_hack:  # a hack inherits its base's counts but may add species
        check(len(species) == g["counts"]["species"], f"expected {g['counts']['species']} species, got {len(species)}")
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
            if s.get(k):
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
            check(0 <= lvl <= 100, f"{ctx}: level {lvl}")  # 0: learned on evolving into it (Gen 7+ rules)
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
        tables = Counter((m["method"], tuple(sorted(m.get("conditions", [])))) for m in e["methods"])
        check(all(v == 1 for v in tables.values()), f"{ctx}: duplicate (method, conditions) tables")
        for m in e["methods"]:
            req_ok(m["requires"], ctx)
            table = "/".join([m["method"], *m.get("conditions", [])])  # rates sum to 100 per (method, conditions)
            if "slots" in m:  # optional in v2: a hand-written hack table may give only the aggregated species
                total = sum(s["rate"] for s in m["slots"])
                check(total == 100, f"{ctx} {table}: slot rates sum to {total}")
            check(sum(s["rate"] for s in m["species"]) == 100, f"{ctx} {table}: species rates != 100")
            for s in m.get("slots", []) + m["species"]:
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
            # no moves only where the game gives none: level-up moves from an empty learnset (Run & Bun blanks unused species)
            empty = not p.get("moves_custom") and not learn.get(p["species"], {}).get("level_up")
            check(1 <= len(p["moves"]) <= 4 or (empty and not p["moves"]), f"{ctx}: {len(p['moves'])} moves")
            # null where the generator cannot derive them (Gen 4 trainer PIDs) or the game has none
            check(p.get("ability") is None or p["ability"] in abilities, f"{ctx}: ability")
            check(p.get("nature") is None or p["nature"] in natures, f"{ctx}: nature")
            if "held_item" in p:
                it(p["held_item"], ctx)
    for b in bosses:
        ctx = f"boss {b['id']}"
        place(b["location"], b["area"], ctx)
        for v in b["variants"]:
            check(v["trainer"] in trainers, f"{ctx}: trainer {v['trainer']}")
            if v["player_starter"]:
                check(v["player_starter"] in g["starters"], ctx)
            if v.get("player"):
                check(v["player"] in {p["id"] for p in g.get("players", [])}, f"{ctx}: player {v['player']}")
            if v.get("rival_path"):  # Yellow: the rival's team follows the run's rival path
                check(v["rival_path"] in {o["id"] for o in g.get("rival_paths", {}).get("options", [])}, f"{ctx}: rival path {v['rival_path']}")
        check(b["level_cap"] == max(trainers[v["trainer"]]["max_level"] for v in b["variants"]), f"{ctx}: level cap")
        # several variants for one player (same starter, character and rival path) are alternate teams: say how one is chosen
        picks = [(v["player_starter"], v.get("player"), v.get("rival_path")) for v in b["variants"]]
        alt = b.get("alternate_teams")
        check((len(set(picks)) < len(picks)) == (alt is not None), f"{ctx}: alternate_teams iff variants repeat a player")
        if alt is not None:
            check(alt.get("rule") in ("random", "day_of_week", "player_choice", "other"), f"{ctx}: alternate_teams rule {alt.get('rule')}")
        check(b["kind"] in ("gym_leader", "rival", "evil_team", "elite_four", "champion", "mini_boss", "titan"), f"{ctx}: kind {b['kind']}")
        req_ok(b.get("requires", []), ctx)
        if b.get("before_gym") is not None:  # placed before the player's n-th gym: only where the story is free
            check(g.get("free_order") is True and 1 <= b["before_gym"] <= len(badges), f"{ctx}: before_gym {b['before_gym']}")
        check(b.get("enforced_level_cap") is None or b["enforced_level_cap"] >= 1, f"{ctx}: enforced level cap")
    if g.get("free_order"):
        story_order_ok(g, locs, bosses)
    for t in tutors:
        ctx = f"tutor {t['move']}"
        mv(t["move"], ctx)
        place(t["location"], t["area"], ctx)
        req_ok(t["requires"], ctx)
        for s_ in t.get("species", []):
            sp(s_, ctx)
    sets_doc = R.file(r, "sets")
    if sets_doc is not None:
        for sid, sets in sets_doc["species"].items():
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
    elif g.get("generation", 3) == 3 and not r.is_hack:
        err(f"{shared}/sets.json missing")

    return dict(g=g, species=species, learn=learn, enc=enc, special=special, placements=placements,
                trainers=trainers, bosses=bosses, moves=moves, types=types_doc, tutors=tutors, locs=locs, items=items, machines=machines,
                sets=(sets_doc or {}).get("species", {}),
                hack=[i for i, _ in r.layers[:-1]] if r.is_hack else None)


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


def _hoenn(game):
    return lambda D: hoenn_checks.spot_checks(game, D, check, land_species, all_wild)


def _gen2(game):
    return lambda D: gen2_checks.spot_checks(game, D, check)


SPOT_CHECKS = {"leafgreen": spot_checks_leafgreen, "firered": spot_checks_firered,
               **{g: _hoenn(g) for g in ("ruby", "sapphire", "emerald")},
               **{g: _gen2(g) for g in ("gold", "silver", "crystal")},
               **{g: (lambda g: lambda D: gen1_checks.spot_checks(g, D, check))(g) for g in ("red", "blue", "yellow")},
               "platinum": lambda D: platinum_checks.spot_checks(D, check),
               **{g: (lambda g: lambda D: dp_checks.spot_checks(g, D, check))(g) for g in ("diamond", "pearl")},
               **{g: (lambda g: lambda D: hgss_checks.spot_checks(g, D, check))(g) for g in ("heartgold", "soulsilver")},
               **{g: (lambda g: lambda D: hack_checks.spot_checks(g, D, check, land_species, all_wild))(g)
                  for g in ("emerald_imperium", "emerald_imperium_easy", "inclement_emerald", "inclement_emerald_strict")},
               **{g: (lambda g: lambda D: renegade_checks.spot_checks(g, D, check))(g) for g in ("renegade_platinum", "renegade_platinum_classic")},
               **{g: (lambda g: lambda D: sgss_checks.spot_checks(g, D, check))(g)
                  for g in ("sacred_gold", "storm_silver", "sacred_gold_classic", "storm_silver_classic")},
               **{g: (lambda g: lambda D: radred_checks.spot_checks(g, D, check))(g) for g in ("radical_red", "radical_red_hardcore")},
               "run_and_bun": lambda D: runbun_checks.spot_checks("run_and_bun", D, check),
               "emerald_kaizo": lambda D: kaizo_checks.spot_checks("emerald_kaizo", D, check),
               **{g: (lambda g: lambda D: unbound_checks.spot_checks(g, D, check))(g) for g in ("unbound", "unbound_difficult", "unbound_insane")},
               **{g: (lambda g: lambda D: gen5_checks.spot_checks(g, D, check))(g)
                  for g in ("black", "white", "black_2", "white_2", "black_2_challenge", "white_2_challenge")},
               **{g: (lambda g: lambda D: gen6_checks.spot_checks(g, D, check))(g) for g in ("x", "y", "omega_ruby", "alpha_sapphire")},
               **{g: (lambda g: lambda D: gen7_checks.spot_checks(g, D, check))(g) for g in ("sun", "moon", "ultra_sun", "ultra_moon")},
               **{g: (lambda g: lambda D: bdsp_checks.spot_checks(g, D, check))(g) for g in ("brilliant_diamond", "shining_pearl")},
               **{g: (lambda g: lambda D: gen8_checks.spot_checks(g, D, check))(g) for g in ("sword", "shield")},
               **{g: (lambda g: lambda D: gen9_checks.spot_checks(g, D, check))(g) for g in ("scarlet", "violet")},
               **{g: (lambda g: lambda D: redux_checks.spot_checks(g, D, check))(g)
                  for g in ("blaze_black_2_redux", "volt_white_2_redux", "blaze_black_2_redux_challenge", "volt_white_2_redux_challenge")}}


def validate_registry(resolver):
    """data/registry.json is hand-maintained: check its shape, and that every generated game is listed or at least valid."""
    reg = load("registry.json")
    ids = [x["id"] for x in reg["games"]]
    check(len(ids) == len(set(ids)), "registry: duplicate game ids")
    accents = {"leaf", "tide", "ochre", "berry", "gold", "slate"}
    for x in reg["games"]:
        check(x["accent"] in accents, f"registry {x['id']}: unknown accent {x['accent']!r}")
        check(isinstance(x["generation"], int) and x["name"] and x["region"], f"registry {x['id']}: fields")
    for gdir in sorted((DATA / "games").iterdir()):
        g = resolver.resolve(gdir.name).game  # a hack's own game.json is a patch: read it resolved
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


POKEMONDB_TAB = {"leafgreen": "FireRed/LeafGreen", "firered": "FireRed/LeafGreen", "ruby": "Ruby/Sapphire",
                 "sapphire": "Ruby/Sapphire", "emerald": "Emerald", "gold": "Gold/Silver", "silver": "Gold/Silver", "crystal": "Crystal",
                 "platinum": "Platinum", "diamond": "Diamond/Pearl", "pearl": "Diamond/Pearl", "red": "Red/Blue", "blue": "Red/Blue", "yellow": "Yellow",
                 "heartgold": "HeartGold/SoulSilver", "soulsilver": "HeartGold/SoulSilver",
                 "black": "Black/White", "white": "Black/White", "black_2": "Black 2/White 2", "white_2": "Black 2/White 2", "x": "X/Y", "y": "X/Y",
                 "omega_ruby": "Omega Ruby/Alpha Sapphire", "alpha_sapphire": "Omega Ruby/Alpha Sapphire",
                 "brilliant_diamond": "Brilliant Diamond/Shining Pearl", "shining_pearl": "Brilliant Diamond/Shining Pearl",
                 "sword": "Sword/Shield", "shield": "Sword/Shield", "scarlet": "Scarlet/Violet", "violet": "Scarlet/Violet"}

# The Isle of Armor's move tutor (DLC): pokemondb's Sword/Shield tab lists these, the base game's data leaves them out.
SWSH_DLC_TUTOR = {norm(m) for m in ("burning_jealousy", "coaching", "corrosive_gas", "dual_wingbeat", "expanding_force", "flip_turn",
                                    "grassy_glide", "lash_out", "meteor_beam", "misty_explosion", "poltergeist", "rising_voltage",
                                    "scale_shot", "scorching_sands", "skitter_smack", "steel_roller", "terrain_pulse", "triple_axel")}

# TM172 to TM229 came with the Teal Mask and the Indigo Disk: pokemondb's Scarlet/Violet tab lists them, the base game's data
# leaves them out.
SV_BASE_TMS = 171


def parse_pokemondb(path, tab="FireRed/LeafGreen"):
    t = path.read_text(encoding="utf-8")
    tabs = dict((name, tid) for tid, name in re.findall(r'href="#(tab-moves-\d+)"[^>]*>([^<]+)</a>', t))
    tid = tabs.get(tab)
    if not tid:
        return None
    i = t.find(f'id="{tid}"')
    j = t.find('class="sv-tabs-panel', i + 10)
    seg = t[i:j if j > 0 else None]
    out = {"level_up": set(), "tm": set(), "tr": set(), "hm": set(), "tutor": set(), "egg": set()}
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
            elif "by TR" in title:
                out["tr"].add(int(num.group(1)))
            elif "by HM" in title:
                out["hm"].add(int(num.group(1)))
            elif "Tutor" in title:
                out["tutor"].add(move)
            elif "Egg" in title:
                out["egg"].add(move)
    return out


def pokemondb_crosscheck(D, game):
    pdir = CACHE / "pokemondb"
    if not pdir.exists():
        notes.append("pokemondb cross-check skipped (run fetch.py --pokemondb)")
        return []
    results = []
    slug_to_id = {s["pokemondb_url"].rsplit("/", 1)[1]: sid for sid, s in D["species"].items()}
    gen = D["g"]["generation"]
    for f in sorted(pdir.glob(f"*-moves-{gen}.html")):
        slug = f.name[:-len(f"-moves-{gen}.html")]
        sid = slug_to_id.get(slug)
        if not sid and gen >= 8:
            continue  # another Generation 8 game's sample: this game has no such species
        theirs = parse_pokemondb(f, POKEMONDB_TAB[game])
        if not sid or theirs is None:
            results.append((slug, ["could not parse page"]))
            continue
        if not any(theirs.values()):
            results.append((sid, ["pokemondb has no FRLG move rows for this page (forme-split species); not compared"]))
            continue
        if POKEMONDB_TAB[game] == "Sword/Shield":
            theirs["tutor"] -= SWSH_DLC_TUTOR
        if POKEMONDB_TAB[game] == "Scarlet/Violet":
            theirs["tm"] = {n for n in theirs["tm"] if n <= SV_BASE_TMS}
        l = D["learn"][sid]
        mine = {"level_up": {(max(lvl, 1), norm(m)) for lvl, m in l["level_up"]},  # pokemondb lists evolution moves (0) at Lv1
                "tm": {int(x[2:]) for x in l["machines"] if x.startswith("tm")},
                "tr": {int(x[2:]) for x in l["machines"] if x.startswith("tr")},
                "hm": {int(x[2:]) for x in l["machines"] if x.startswith("hm")},
                "tutor": {norm(m) for m in l["tutor"] + l.get("special_tutor", [])},
                "egg": {norm(m) for m in l["egg"]} if not l.get("egg_moves_from") else None}
        diffs = []
        for k in ("level_up", "tm", "tr", "hm", "tutor", "egg"):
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
    ap.add_argument("--overlay-dir", type=Path, help="also validate the games in this data root, resolved over data/ "
                    "(e.g. app/src/test/resources/fixtures for the synthetic ROM hacks)")
    a = ap.parse_args()
    report = {}
    resolver = Resolver(*([a.overlay_dir] if a.overlay_dir else []), DATA)
    games = resolver.games()
    for game in [g for g in GAME_ORDER if g in games] + [g for g in games if g not in GAME_ORDER]:
        D = validate_game(game, resolver)
        facts = SPOT_CHECKS.get(game, lambda D: [])(D)
        report[game] = (D, facts)
        g = D["g"]
        if D["hack"]:
            print(f"== {game}: ROM hack over {' > '.join(D['hack'])}, {len(D['species'])} species")
        else:
            print(f"== {game}: " + ", ".join(f"{k}={v}" for k, v in g.get("counts", {}).items()))
        for name, ok in facts:
            print(f"  [{'ok' if ok else 'FAIL'}] {name}")
    validate_registry(Resolver(DATA))
    if not a.no_pokemondb:
        for game in report:
            if game not in POKEMONDB_TAB:
                continue
            res = pokemondb_crosscheck(report[game][0], game)
            if res:
                bad = [(s, d) for s, d in res if d and not any("not compared" in x for x in d)]
                skipped = [s for s, d in res if d and any("not compared" in x for x in d)]
                print(f"== pokemondb.net {POKEMONDB_TAB[game]} learnset cross-check ({game}): {len(res) - len(bad) - len(skipped)}/{len(res)} species identical"
                      + (f", {len(skipped)} not comparable ({', '.join(skipped)})" if skipped else ""))
                for s, d in bad:
                    for line in d:
                        print(f"  {s}: {line}")
    for n in notes:
        print("note:", n)
    if errors:
        print(f"\n{len(errors)} error(s):")
        for e in errors[:5000]:
            print("  -", e)
        sys.exit(1)
    print("\nall integrity checks passed")


if __name__ == "__main__":
    main()
