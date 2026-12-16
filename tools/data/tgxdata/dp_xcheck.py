"""Diamond and Pearl wild tables: PokeAPI's encounters against Bulbapedia's catch tables.

The wild tables are built from PokeAPI. Bulbapedia's per-place "catch" tables are an independent
source for the same facts, so every build compares the *species* each place offers (per game, per
method, and for the swarm and Poké Radar sets apart) in both. A difference that is not in EXPLAINED
fails the build: either one source is wrong, or the pair is a known difference of labelling.

Rates and levels are not compared (PokeAPI's slot model and the wiki's per-condition percentages
are different shapes); the species set is what a Nuzlocke route depends on.
"""
from collections import defaultdict

from . import dp_curated as C
from . import dp_wiki as W

PLAIN = ("land", "surf", "old_rod", "good_rod", "super_rod")

# (place, game or "*", method) -> why the two sources are not compared there
EXPLAINED = {
    ("*", "*", "honey_tree"): "honey trees are read from Bulbapedia's Honey tree page; the wiki place pages do not list them",
    ("mt_coronet", "*", "old_rod"): "Feebas is the feebas_tiles variant here, not a base-table species",
    ("mt_coronet", "*", "good_rod"): "Feebas is the feebas_tiles variant here, not a base-table species",
    ("mt_coronet", "*", "super_rod"): "Feebas is the feebas_tiles variant here, not a base-table species",
}


def _kind(conds):
    for c in conds:
        if c in ("swarm", "radar"):
            return c
    return "plain"          # base, time, daily-pool and GBA-slot tables: the wiki's "Any" rows span them


def _wiki_kind(row):
    raw = row["raw_method"]
    if raw == "Swarm":
        return "swarm"
    if raw.startswith("Pok"):
        return "radar"
    return "plain"


def _explained(place, game, method):
    for key in ((place, game, method), (place, "*", method), ("*", game, method), ("*", "*", method)):
        if key in EXPLAINED:
            return EXPLAINED[key]
    return None


def cross_check(enc, bulbapedia, norm):
    """enc: {game: {area: record}} as built. Returns (compared, unexplained, explained) lists."""
    api = defaultdict(set)
    for game in ("diamond", "pearl"):
        for rec in enc[game].values():
            plain = {(m["method"], norm(s["species"])) for m in rec["methods"]
                     if _kind(m.get("conditions", [])) == "plain" for s in m["species"]}
            for m in rec["methods"]:
                kind = _kind(m.get("conditions", []))
                for s in m["species"]:
                    # a swarm or radar table is the whole table with the extras in it; the wiki lists the extras
                    if kind == "plain" or (m["method"], norm(s["species"])) not in plain:
                        api[(rec["location"], game, m["method"], kind)].add(norm(s["species"]))
    wiki = defaultdict(set)
    for place, pages in C.PLACE_PAGES.items():
        for page in pages:
            for r in W.catch_rows(bulbapedia.text(page)):
                if r["method"] not in PLAIN:
                    continue
                for game, f in (("diamond", "d"), ("pearl", "p")):
                    if r["versions"][f]:
                        wiki[(place, game, r["method"], _wiki_kind(r))].add(norm(r["species"]))
    bad, why = [], []
    keys = sorted(set(api) | set(wiki))
    for key in keys:
        a, w = api.get(key, set()), wiki.get(key, set())
        if a == w:
            continue
        reason = _explained(*key[:3])
        (why if reason else bad).append((key, sorted(a - w), sorted(w - a), reason))
    return len(keys), bad, why
