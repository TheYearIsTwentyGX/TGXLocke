"""Readers for the Bulbapedia wikitext build_gen9.py uses: a place's ``{{Catch/entry9}}`` rows under their
biome dividers (``{{Catch/div/9|P}}``), its fixed and Terastallized spawns (``{{Catch/entry9/special}}``),
the biome names ``Template:Catch/div/9`` gives its codes, and the ``{{Tmlist/loc9}}`` rows of the TM list.
The rest (sections, templates, ``{{Party}}`` and ``{{Pokémon}}`` cards) is gen7_wiki's.

Bulbapedia (CC BY-NC-SA) is read for facts only, at the revisions ``gen9.bulbapedia()`` pins.
Standard library only.
"""

import re

from .gen7_wiki import clean, levels, sections, templates

TIMES = ("morning", "day", "evening", "night")
# {{Catch/entry9}}'s terrain columns.
LAND, WATER = ("land", "overland", "sky"), ("watersurface", "underwater")


def biome_names(template_text):
    """``Template:Catch/div/9``'s codes → biome names: ``{"P": "Prairie", "Fo": "Forest", …}``."""
    out = {}
    for code, name in re.findall(r"^\|(\w+)=style.*?\{\{color2\|[0-9A-Fa-f]+\|Biome\|([^}]+)\}\}", template_text, re.M):
        out[code] = name.strip()
    return out


def _yes(v):
    return clean(v).lower() == "yes"


def _weight(v):
    """A spawn weight; ``?`` (Bulbapedia doesn't know it, a rare spawn) is None."""
    v = clean(v)
    return None if v == "?" else int(v or 0)


def wild_rows(text):
    """A place's spawns: ``{sub-area or None: {"wild": [row], "fixed": [row], "tera": [row]}}``, sub-areas in page order.

    A wild row is ``{dex, name, form, scarlet, violet, terrain: {land, overland, sky, watersurface, underwater},
    levels: (lo, hi), weights: {morning, day, evening, night}, biome}``; a time weighted 0 is a time the species
    doesn't spawn. A fixed or Tera row is ``{dex, name, form, scarlet, violet, where, levels, tera_type}``."""
    out = {}
    for path, lines in sections(text):
        if not path or path[0] not in ("Pokémon", "Fixed encounters", "Terastallized encounters"):
            continue
        kind = {"Pokémon": "wild", "Fixed encounters": "fixed", "Terastallized encounters": "tera"}[path[0]]
        sub = path[1] if len(path) > 1 and path[1] not in ("Fixed encounters", "Wild encounters") else None
        if len(path) > 1 and path[1] == "Fixed encounters":
            kind = "fixed"
        body = "\n".join(lines)
        biome = None
        for name, pos, named, _ in templates(body, r"Catch/div/9|Catch/entry9/special|Catch/entry9"):
            bucket = out.setdefault(sub, {"wild": [], "fixed": [], "tera": []})
            if name == "Catch/div/9":
                biome = pos[0] if pos else None
                continue
            if name == "Catch/entry9/special":
                lv = levels(pos[5]) if len(pos) > 5 else None
                bucket["tera" if kind == "tera" or pos[4] == "Tera" else "fixed"].append(
                    {"dex": pos[0], "name": clean(pos[1]), "form": clean(named.get("form", "")) or None, "scarlet": _yes(pos[2]),
                     "violet": _yes(pos[3]), "where": clean(pos[4]), "levels": lv, "tera_type": clean(named.get("teratype", "")) or None,
                     "respawns": clean(pos[6]) if len(pos) > 6 else "", "tradenum": clean(named.get("tradenum", "")) or None,
                     "tradename": clean(named.get("tradename", "")) or None})
                continue
            if kind != "wild":
                raise SystemExit(f"a {{{{Catch/entry9}}}} row outside the Pokémon section: {path}")
            weight = pos[5] if len(pos) > 5 else "100"
            if named.get("all"):
                weights = {t: _weight(named["all"]) for t in TIMES}
            else:
                weights = {t: _weight(named.get(t, weight)) for t in TIMES}
            bucket["wild"].append({"dex": pos[0], "name": clean(pos[1]), "form": clean(named.get("form", "")) or None,
                                   "scarlet": _yes(pos[2]), "violet": _yes(pos[3]),
                                   "terrain": {k: _yes(named.get(k, "no")) for k in LAND + WATER},
                                   "levels": levels(pos[4]), "weights": weights, "biome": biome})
    return out


def tm_rows(text):
    """The TM list: ``[(number, move name, [base-game place names], [bosses whose defeat gives the recipe])]``.

    Places marked ``{{sup/9|TM}}`` or ``{{sup/9|ID}}`` are in the Teal Mask or the Indigo Disk and are left out."""
    out = []
    for _n, pos, _named, _ in templates(text, r"Tmlist/loc9"):
        num, move, where = int(pos[0]), clean(pos[1]), pos[7] if len(pos) > 7 else ""
        places, recipes = [], []
        for part in re.split(r"<br\s*/?>", where):
            if "(recipe)" in part:
                recipes += [clean(m.split("|")[-1]) for m in re.findall(r"\[\[([^\]]+)\]\]", part) if "Team Star" not in m]
                continue
            part = re.sub(r"\([^()]*\[\[[^()]*\)", "", part)  # "([[Artazon Gym|Gym]] reward)", "([[Mela|Boss]] reward)": not places
            for m in re.finditer(r"\[\[([^\]]+)\]\](\{\{sup/9\|[^}]*\}\})?", part):
                if m.group(2):
                    continue
                places.append(clean(m.group(1).split("|")[0]))
        out.append((num, move, places, recipes))
    return out
