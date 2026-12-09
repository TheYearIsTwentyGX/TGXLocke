"""Smogon's ADV (Gen 3) sets, from the pkmn/smogon repo (data/sets/gen3.json), mapped onto our ids.

The raw file is `{Species Name: {format: {set name: {moves, item, ability, nature, evs, ivs}}}}`. Values
that allow a choice are lists; a move slot that is a list is one slot with options.
"""

import re

# Smogon spells a few Gen 3 names the modern way.
MOVE_ALIASES = {"feintattack": "faint_attack", "highjumpkick": "hi_jump_kick"}

# Smogon formats, most relevant first: the order sets are written in.
FORMAT_ORDER = ["ubers", "ou", "uu", "ru", "nu", "pu", "zu", "doublesou", "lc"]

STATS = ["hp", "atk", "def", "spa", "spd", "spe"]


def norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower().replace("♀", "f").replace("♂", "m"))


def as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def role(evs, natures, nature_table):
    """physical, special, mixed or defensive, from where the set puts its attacking EVs (then its nature)."""
    atk, spa = evs.get("atk", 0), evs.get("spa", 0)
    if atk >= 100 and spa >= 100:
        return "mixed"
    if atk >= 100:
        return "physical"
    if spa >= 100:
        return "special"
    raised = {nature_table[n]["increased"] for n in natures}
    if raised == {"atk"}:
        return "physical"
    if raised == {"spa"}:
        return "special"
    return "defensive"


def build_sets(raw, species, moves, abilities, items, natures):
    """`species` etc. are the built records; returns {species id: [set, ...]} in dex order, and warnings."""
    species_by_name = {norm(s["name"]): s for s in species}
    move_by_name = {norm(m["name"]): m["id"] for m in moves}
    ability_by_name = {norm(a["name"]): a["id"] for a in abilities}
    item_by_name = {norm(i["name"]): i["id"] for i in items}
    nature_by_name = {norm(n["name"]): n["id"] for n in natures}
    nature_table = {n["id"]: n for n in natures}
    type_ids = {"bug", "dark", "dragon", "electric", "fighting", "fire", "flying", "ghost", "grass", "ground", "ice",
                "poison", "psychic", "rock", "steel", "water"}
    warnings = []

    def move(name):
        n = norm(name)
        if n.startswith("hiddenpower") and n != "hiddenpower":
            t = n.removeprefix("hiddenpower")
            if t not in type_ids:
                raise SystemExit(f"smogon: unknown Hidden Power type in {name!r}")
            return f"hidden_power_{t}"
        mid = MOVE_ALIASES.get(n) or move_by_name.get(n)
        if mid is None:
            raise SystemExit(f"smogon: unknown move {name!r}")
        return mid

    def lookup(table, name, kind):
        v = table.get(norm(name))
        if v is None:
            raise SystemExit(f"smogon: unknown {kind} {name!r}")
        return v

    out = {}
    for name, formats in raw.items():
        sp = species_by_name.get(norm(name))
        if sp is None:
            # Deoxys's Attack, Defense and Speed formes have no species of their own here.
            warnings.append(f"smogon: skipped {name} (no matching species)")
            continue
        sets = []
        for fmt in sorted(formats, key=lambda f: FORMAT_ORDER.index(f) if f in FORMAT_ORDER else len(FORMAT_ORDER)):
            for set_name, s in formats[fmt].items():
                natures = [lookup(nature_by_name, n, "nature") for n in as_list(s.get("nature"))]
                spreads = [{k: e[k] for k in STATS if e.get(k)} for e in as_list(s.get("evs"))] or [{}]
                rec = {
                    "format": fmt,
                    "name": set_name,
                    "role": role(spreads[0], natures, nature_table),
                    "moves": [[move(m) for m in as_list(slot)] for slot in s["moves"]],
                    "items": [lookup(item_by_name, i, "item") for i in as_list(s.get("item")) if i != "No Item"],
                    "abilities": [lookup(ability_by_name, a, "ability") for a in as_list(s.get("ability"))],
                    "natures": natures,
                    "evs": spreads,
                }
                ivs = [{k: e[k] for k in STATS if k in e} for e in as_list(s.get("ivs"))]
                if any(ivs):
                    rec["ivs"] = ivs
                sets.append(rec)
        out[sp["id"]] = sets
    dex = {s["id"]: s["dex"] for s in species}
    return dict(sorted(out.items(), key=lambda kv: dex[kv[0]])), warnings
