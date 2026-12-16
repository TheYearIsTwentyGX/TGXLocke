"""Readers for the Bulbapedia pages Diamond and Pearl's builder pins (``dp.Bulbapedia``): item lists, Generation IV
catch tables and Diamond and Pearl boss parties.

Every ``{{Itemlist}}`` and ``{{catch/entry4}}`` row carries one flag per version (``D=``, ``P=``, ``Pt=``;
``yes|yes|no`` in the catch rows), so a row is Diamond's, Pearl's or Platinum's alone, or shared. Bulbapedia
is CC BY-NC-SA: only facts are read, and the pages are cited in ``game.json`` ``sources``.

Standard library only.
"""

import re
from collections import OrderedDict

from .wikitext import named, parties, plain, sections, heading_path, templates

# ---------------------------------------------------------------- items

# Words after an item's name in ``{{Itemlist}}``'s first argument that pick a sprite, not an item.
NAME_SUFFIX = re.compile(r"\s+(?:BDSP|III|IV|V|VI|VII|VIII|\d+)$")
# A description that starts like this is someone handing the item over, not a ball on the ground.
GIFT = re.compile(r"^(?:obtained from|from (?:a|an|the|\{\{|\[\[)|given|received|dropped by|held by|reward|prize|as a reward|in exchange|"
                  r"after (?:defeating|beating|winning)|(?:by )?(?:talking|speaking)|win |for )", re.I)
FIELD_MOVES = {"surf": "surf", "cut": "cut", "rock smash": "rock_smash", "strength": "strength", "rock climb": "rock_climb",
               "waterfall": "waterfall", "fly": "fly", "defog": "defog"}


def ident(name):
    s = plain(name).lower().replace("é", "e").replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def item_of(args, nm):
    """The item id an ``{{Itemlist}}`` row names, its quantity, and what it is not (None when it is no Gen 4 item)."""
    disp = nm.get("display", "")
    qty = 1
    m = re.search(r"×\s*(\d+)", disp)
    if m:
        qty = int(m.group(1))
    mt = re.match(r"\{\{\s*(TM|HM)\s*\|\s*(\d+)", disp, re.I)
    if mt:
        return f"{mt.group(1).lower()}{int(mt.group(2)):02d}", qty
    first = NAME_SUFFIX.sub("", args[0].strip())
    if first.lower() in ("none", ""):
        return None, qty
    if disp:
        link = re.match(r"\s*(?:\{\{\s*(?:i|si)\s*\|\s*([^|}]+)|\[\[([^|\]#]+)(?:\|([^\]]*))?\]\])", disp)
        if link:
            name = link.group(1) or link.group(3) or link.group(2)
            return ident(name), qty
    return ident(first), qty


def bullets(desc):
    """The description split into its bullet lines (one placement each), or the one line."""
    parts = [re.sub(r"^\*+\s*", "", p).strip() for p in desc.split("\n") if p.strip().startswith("*")]
    return parts or [desc.strip()]


def requirements(desc):
    out = []
    for m in re.finditer(r"requires\s+\{\{m\|([^}|]+)\}\}", desc):
        f = FIELD_MOVES.get(m.group(1).strip().lower())
        if f:
            out.append(f"field_move:{f}")
    return out


def item_rows(text, page):
    """Every ``{{Itemlist}}`` row with a Diamond, Pearl or Platinum flag:
    ``[{item, qty, hint, method, hidden, requires, versions: {d, p, pt}, page, raw}]``."""
    rows = []
    for _, args, _pos in templates(text, r"Itemlist"):
        nm = named(args)
        flags = {"d": nm.get("d") == "yes", "p": nm.get("p") == "yes", "pt": nm.get("pt") == "yes"}
        if not any(flags.values()):
            continue
        pos = [a for a in args if not re.match(r"^\s*(?:sprite|size|display|[A-Za-z]{1,2})\s*=", a)]
        desc = pos[1] if len(pos) > 1 else ""
        item, qty = item_of(pos, nm)
        lines = bullets(desc)
        for line in lines:
            hidden = bool(re.search(r"\(hidden\)", line, re.I))
            rows.append(OrderedDict(
                item=item, qty=qty if len(lines) == 1 else 1, hint=plain(line), hidden=hidden,
                method="hidden" if hidden else ("gift" if GIFT.match(plain(line)) else "item_ball"),
                requires=requirements(line), versions=flags, page=page, raw=args[0]))
    return rows


# ---------------------------------------------------------------- catch tables (Generation IV)

CATCH_METHODS = {"grass": "land", "surf": "surf", "fish old": "old_rod", "fish good": "good_rod", "fish super": "super_rod",
                 "swarm": "land", "poké radar": "land", "lg": "land", "fr": "land", "r": "land", "s": "land", "e": "land",
                 "honey": "honey_tree", "honey tree": "honey_tree", "gift": "gift", "egg": "gift", "static": "static", "trade": "trade",
                 "frlge": "land", "cave": "land", "building": "land", "any": "land", "backlot": "land"}


def method_of(raw):
    """A catch row's method cell -> our method (cave floors such as ``B1F`` are land tables)."""
    k = raw.lower()
    if k in CATCH_METHODS:
        return CATCH_METHODS[k]
    return "land" if re.fullmatch(r"b?\d+f", k) else None


def _pct(r):
    """A rate cell ("30%", "5.5%", "") -> a number, None when empty."""
    m = re.search(r"\d+(?:\.\d+)?", plain(r))
    if not m:
        return None
    x = float(m.group(0))
    return int(x) if x == int(x) else x


def catch_rows(text):
    """The page's Generation IV ``{{catch/entry4}}`` rows:
    ``[{species, versions: {d, p, pt}, method, raw_method, div, min, max, rates: {morning, day, night}}]``.

    The row is ``ndex|name|D|P|Pt|method|levels|morning|day|night`` (``all=`` repeats one rate for the three)."""
    secs = sections(text)
    marks = templates(text, r"catch/(?:header|div|footer)")
    rows = []
    for _, args, pos in templates(text, r"catch/entry4"):
        path = heading_path(text, pos, secs)
        if not any("Generation IV" in p for p in path):
            continue
        pa = [a for a in args if not re.match(r"^\s*[A-Za-z0-9_]+\s*=", a)]
        kw = named(args)
        if len(pa) < 7:
            continue
        mark = [m for m in marks if m[2] < pos][-1:] or [("header", [], 0)]
        div = plain(mark[0][1][1]) if mark[0][0].lower().endswith("div") and len(mark[0][1]) > 1 else ""
        levels = [int(x) for x in re.findall(r"\d+", plain(pa[6]))]
        raw_rates = [kw["all"]] * 3 if "all" in kw else pa[7:10]
        pct = [_pct(r) for r in raw_rates]
        pct += [None] * (3 - len(pct))
        raw = plain(pa[5])
        yes = lambda s: s.strip().lower() == "yes"  # noqa: E731
        rows.append(OrderedDict(
            species=plain(pa[1]), versions={"d": yes(pa[2]), "p": yes(pa[3]), "pt": yes(pa[4])},
            method=method_of(raw), raw_method=raw, div=div,
            min=min(levels) if levels else None, max=max(levels) if levels else None,
            rates=dict(zip(("morning", "day", "night"), pct))))
    return rows
