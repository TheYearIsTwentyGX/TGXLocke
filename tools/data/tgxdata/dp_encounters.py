"""Diamond and Pearl wild tables from PokeAPI's location areas.

PokeAPI lists one record per slot per version (``chance`` is the slot's share) with at most one
condition each. A record with no condition is in every table; a record with a condition is in the
tables where that condition holds. So a table is the sum of the records that agree with one *state*:
a time of day, swarm or not, Poké Radar or not, and the GBA cartridge in the DS's second slot. Every
state of every area sums to 100 (``tables`` raises otherwise).

The tables follow Platinum's shape (``build_platinum.py``): the base table (one table when the three
times agree, else ``time:morning``, ``time:day``, ``time:night``) plus a ``swarm`` table, a ``radar``
table and a ``dual_slot:<game>`` table wherever the state changes the species. PokeAPI has no slot
numbers, so a table has ``species[]`` (rates summed, levels the range) and no ``slots[]``.

The Great Marsh's and the Trophy Garden's daily Pokémon (``daily-slot-N-of-32``, ``backlot-mentioned``)
are pools: each pool is one table of equal shares, like Platinum's.
"""

import re
from collections import OrderedDict, defaultdict

TIMES = ("morning", "day", "night")
SLOT2 = ("ruby", "sapphire", "emerald", "firered", "leafgreen")
METHODS = {"walk": "land", "surf": "surf", "old-rod": "old_rod", "good-rod": "good_rod", "super-rod": "super_rod"}
BASE = {"time": None, "swarm": "no", "radar": "off", "slot2": "none", "daily": "none", "backlot": "no", "nd": None}
DAILY_NOTE = ("One species a day takes the place of two slots (10% of the grass), drawn from this pool. "
              "Each species is given an equal share of the pool, so the rate is approximate.")


def parse(name):
    """A PokeAPI condition value name -> (group, value)."""
    for g in ("time", "swarm", "radar", "slot2"):
        if name.startswith(g + "-"):
            return g, name[len(g) + 1:]
    m = re.fullmatch(r"great-marsh-daily-slot-(none|\d+-of-32)", name)
    if m:
        return "daily", m.group(1)
    if name == "story-progress-national-dex":
        return "nd", "after"
    if name == "story-progress-before-national-dex":
        return "nd", "before"
    if name in ("backlot-mentioned", "backlot-not-mentioned"):
        return "backlot", "no" if name.endswith("not-mentioned") else "yes"
    m = re.fullmatch(r"honey-tree-group-([abc])", name)
    if m:
        return "honey", m.group(1)
    raise SystemExit(f"unknown PokeAPI encounter condition {name!r}")


def records(api_area, version):
    """The area's encounter records for one version: [{species, method, chance, min, max, conds{}}]."""
    out = []
    for pe in api_area["pokemon_encounters"]:
        for vd in pe["version_details"]:
            if vd["version"]["name"] != version:
                continue
            for e in vd["encounter_details"]:
                if e["method"]["name"] not in METHODS:
                    continue
                conds = dict(parse(c["name"]) for c in e["condition_values"])
                out.append({"species": pe["pokemon"]["name"], "method": e["method"]["name"], "chance": e["chance"],
                            "min": e["min_level"], "max": e["max_level"], "conds": conds})
    return out


def rates(api_area, version):
    """Encounter rate per PokeAPI method (the share of steps or casts that meet a Pokémon)."""
    out = {}
    for r in api_area["encounter_method_rates"]:
        for vd in r["version_details"]:
            if vd["version"]["name"] == version:
                out[r["encounter_method"]["name"]] = vd["rate"]
    return out


def table(recs, state):
    """The aggregate (species -> [rate, min, max]) of the records that agree with a state."""
    agg = OrderedDict()
    for r in recs:
        if all(state.get(g) == v for g, v in r["conds"].items()):
            a = agg.setdefault(r["species"], [0, r["min"], r["max"]])
            a[0] += r["chance"]
            a[1] = min(a[1], r["min"])
            a[2] = max(a[2], r["max"])
    return agg


def aggregate(recs, state, what):
    t = table(recs, state)
    total = sum(a[0] for a in t.values())
    if total != 100:
        raise SystemExit(f"{what}: the records of state {state} sum to {total}, not 100")
    return t


def method_record(key, conditions, rate, agg, approximate_note=None):
    rec = OrderedDict(method=key)
    if conditions:
        rec["conditions"] = conditions
    rec.update(requires=[], encounter_rate=rate,
               species=[OrderedDict(species=sp, rate=a[0], min_level=a[1], max_level=a[2])
                        for sp, a in sorted(agg.items(), key=lambda kv: -kv[1][0])])
    if approximate_note:
        rec["approximate"] = True
        rec["notes"] = approximate_note
    return rec


def tables(recs, rate_of, what, daily_pools=True):
    """Methods of one area and version.

    Returns [(method record, kind)] where kind is 'base', 'swarm', 'radar', 'dual_slot:<g>' or
    'daily:<pool>' so the caller can add the right ``requires``."""
    out = []
    by_method = defaultdict(list)
    for r in recs:
        if r["method"] in METHODS:
            by_method[r["method"]].append(r)
    for pm, rs in by_method.items():
        key = METHODS[pm]
        rate = rate_of.get(pm)
        base = {t: aggregate(rs, dict(BASE, time=t), f"{what} {pm}") for t in TIMES}
        if pm != "walk":
            out.append((method_record(key, [], rate, base["day"]), "base"))
            continue
        if all(base[t] == base["day"] for t in TIMES):
            out.append((method_record(key, [], rate, base["day"]), "base"))
        else:
            for t in TIMES:
                out.append((method_record(key, [f"time:{t}"], rate, base[t]), "base"))
        variants = [("swarm", "swarm", "yes"), ("radar", "radar", "on")] + [(f"dual_slot:{g}", "slot2", g) for g in SLOT2]
        for kind, group, value in variants:
            if not any(r["conds"].get(group) == value for r in rs):
                continue
            v = {t: aggregate(rs, dict(BASE, time=t, **{group: value}), f"{what} walk {kind}") for t in TIMES}
            # A table that only reshuffles the base species (PokeAPI lists Ruby's dual-slot slots as copies of
            # the base's) adds nothing a player could look for.
            if all(set(v[t]) <= set(base[t]) for t in TIMES):
                continue
            cond = [kind]
            if all(v[t] == v["day"] for t in TIMES):
                out.append((method_record(key, cond, rate, v["day"]), kind))
            else:
                for t in TIMES:
                    out.append((method_record(key, [f"time:{t}"] + cond, rate, v[t]), kind))
        if daily_pools:
            out += daily(rs, rate, key)
    return out


def daily(rs, rate, key):
    """Great Marsh and Trophy Garden pools: [(method record, 'daily:<pool>')]."""
    out = []

    def pool(sel, cond, kind):
        share = OrderedDict()
        for r in rs:
            if sel(r["conds"]):
                a = share.setdefault(r["species"], [0, r["min"], r["max"]])
                a[0] = 1
                a[1] = min(a[1], r["min"])
                a[2] = max(a[2], r["max"])
        if not share:
            return
        agg = apportion(share)
        out.append((method_record(key, cond, rate, agg, DAILY_NOTE), kind))

    if any(r["conds"].get("daily") not in (None, "none") for r in rs):
        daily_slot = lambda c: c.get("daily") not in (None, "none")  # noqa: E731
        pool(lambda c: daily_slot(c) and c.get("nd") in (None, "before"), ["daily:great_marsh"], "daily:great_marsh")
        pool(lambda c: daily_slot(c) and c.get("nd") in (None, "after"), ["daily:great_marsh", "story:national_dex"],
             "daily:great_marsh:nd")
    if any(r["conds"].get("backlot") == "yes" for r in rs):
        pool(lambda c: c.get("backlot") == "yes", ["daily:trophy_garden"], "daily:trophy_garden")
    return out


def apportion(share, total=100):
    """Equal weights -> integer percentages summing to ``total`` (largest remainder, ties by order)."""
    names = list(share)
    w = [share[n][0] for n in names]
    s = sum(w)
    raw = [total * x / s for x in w]
    base = [int(x) for x in raw]
    for i in sorted(range(len(names)), key=lambda i: (-(raw[i] - base[i]), i))[: total - sum(base)]:
        base[i] += 1
    return OrderedDict((n, [b, share[n][1], share[n][2]]) for n, b in zip(names, base))


def honey_areas(recs_by_area):
    return [a for a, rs in recs_by_area.items() if any(r["method"] == "honey-tree" for r in rs)]
