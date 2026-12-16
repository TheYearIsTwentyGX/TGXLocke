"""Readers for the Bulbapedia wikitext build_gen7.py uses: sections, template calls, ``{{Catch/entry7}}``
and ``{{Catch/entryusum}}`` rows, ``{{Party}}`` teams, ``{{Pokémon}}`` cards, ``{{Itemlist}}`` rows and the
``{{tmlist/loc7}}`` rows of the Generation VII TM list.

Bulbapedia (CC BY-NC-SA) is read for facts only, at the revisions ``gen7.Bulbapedia`` pins.
Standard library only.
"""

import re

HEADING = re.compile(r"^(={2,6})\s*(.*?)\s*\1\s*$")


def clean(s):
    """Wikitext → plain text: links, colour templates, tooltips, small tags and bold marks removed."""
    s = s or ""
    for _ in range(4):
        s = re.sub(r"\{\{(?:color2|pcolor|tc|p|pkmn|i|m|t|a|g|ga|rt|rtn|mcolor|ability|type|cat)\|([^{}]*)\}\}",
                   lambda m: _last_visible(m.group(0), m.group(1)), s)
        s = re.sub(r"\{\{tt\|([^|{}]*)\|[^{}]*\}\}", r"\1", s)
        s = re.sub(r"\{\{sup/\d\|[^{}]*\}\}", "", s)
        s = re.sub(r"\{\{dotw\|([^{}]*)\}\}", r"", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"</?(?:small|sup|sub|b|i|span)[^>]*>", "", s)
    s = s.replace("'''", "").replace("''", "")
    return re.sub(r"\s+", " ", s).strip()


def _last_visible(whole, inner):
    parts = inner.split("|")
    name = whole[2:].split("|", 1)[0]
    if name in ("color2", "mcolor") and len(parts) >= 2:
        return parts[-1] if len(parts) >= 3 else parts[1]
    if name == "pcolor":
        return parts[0]
    if name in ("rt", "rtn"):
        return f"Route {parts[0]}"
    if name in ("tc", "p", "pkmn", "i", "m", "t", "a", "g", "ga", "ability", "type", "cat"):
        return parts[-1] if len(parts) > 1 and name in ("tc",) else parts[0]
    return parts[-1]


def sections(text):
    """``[(path, lines)]``: every heading's own lines (not its subsections'), ``path`` the headings from level 2 down."""
    out, path, cur = [], {}, []
    out.append(((), cur))
    for line in text.split("\n"):
        m = HEADING.match(line)
        if m:
            lvl = len(m.group(1))
            path = {k: v for k, v in path.items() if k < lvl}
            path[lvl] = clean(m.group(2))
            cur = []
            out.append((tuple(path[k] for k in sorted(path)), cur))
            continue
        cur.append(line)
    return out


def split_args(body):
    """Arguments of a template body, split on ``|`` outside nested ``{{…}}`` and ``[[…]]``."""
    args, cur, depth, i = [], [], 0, 0
    while i < len(body):
        two = body[i:i + 2]
        if two in ("{{", "[["):
            depth += 1
            cur.append(two)
            i += 2
            continue
        if two in ("}}", "]]") and depth:
            depth -= 1
            cur.append(two)
            i += 2
            continue
        if body[i] == "|" and depth == 0:
            args.append("".join(cur))
            cur = []
        else:
            cur.append(body[i])
        i += 1
    args.append("".join(cur))
    return args


def templates(text, name_re):
    """Every call of a template whose name matches ``name_re``: ``[(name, positional, named, start)]``."""
    out = []
    pat = re.compile(r"\{\{\s*(" + name_re + r")\s*(?=[|}])")
    for m in pat.finditer(text):
        i, depth = m.end(), 1
        start = i
        while i < len(text) and depth:
            two = text[i:i + 2]
            if two == "{{":
                depth += 1
                i += 2
                continue
            if two == "}}":
                depth -= 1
                if depth == 0:
                    break
                i += 2
                continue
            i += 1
        body = text[start:i]
        args = split_args(body)[1:] if body.startswith("|") else []
        pos, named = [], {}
        for a in args:
            k, eq, v = a.partition("=")
            if eq and re.fullmatch(r"\s*[A-Za-z0-9_ ]+\s*", k) and not k.strip().isdigit():
                named[k.strip()] = v.strip()
            else:
                pos.append(a.strip())
        out.append((m.group(1), pos, named, m.start()))
    return out


# ------------------------------------------------------------------ wild tables

def catch_rows(lines):
    """The ``{{Catch/…}}`` lines of one section, in order: ``('div', kind, label)`` or ``('entry', row)``.

    A row is ``{dex, name, versions: (first, second), method, levels, rates, named}``: ``versions`` are the
    two version flags (Sun and Moon, or Ultra Sun and Ultra Moon), ``rates`` is ``("all", r)`` or
    ``("dn", day, night)`` with each rate the raw text."""
    out = []
    text = "\n".join(lines)
    for name, pos, named, _ in templates(text, r"Catch/(?:div|entry7|entryusum|header/[a-z0-9]+|footer)"):
        if name == "Catch/div":
            out.append(("div", pos[0] if pos else "", pos[1] if len(pos) > 1 else ""))
        elif name.startswith("Catch/header"):
            out.append(("header", name.split("/")[-1], pos[0] if pos else ""))
        elif name.startswith("Catch/entry"):
            if len(pos) < 6:
                raise ValueError(f"short catch row {pos}")
            dex, sp, v1, v2, method, levels = pos[:6]
            rest = pos[6:]
            if "all" in named:
                rates = ("all", named["all"])
            elif len(rest) >= 2:
                rates = ("dn", rest[0], rest[1])
            elif len(rest) == 1:
                rates = ("all", rest[0])
            else:
                rates = ("all", "")
            out.append(("entry", {"dex": dex, "name": sp, "versions": (v1 == "yes", v2 == "yes"), "method": method,
                                   "levels": levels, "rates": rates, "named": named}))
    return out


def allies(value):
    """The species of an ``allies=`` value: ``[(dex, name, condition)]``, ``condition`` the weather text or None."""
    if not value:
        return []
    cond = None
    m = re.match(r"\s*<small>(.*?)</small>", value)
    if m:
        cond = clean(m.group(1)).rstrip(":").strip()
    return [(d, n, cond) for d, n in re.findall(r"\{\{MSN\|([0-9A-Za-z]+)\|([^|}]+)", value)]


def percent(s):
    """``'20%'`` → 20; ``'-'`` or empty → None; anything else (``One``) → the text."""
    s = clean(s).strip()
    if s in ("", "-", "—"):
        return None
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*%", s)
    if m:
        v = float(m.group(1))
        return int(v) if v == int(v) else v
    return s


def levels(s):
    s = clean(s)
    m = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", s)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.fullmatch(r"(\d+)", s)
    if m:
        return int(m.group(1)), int(m.group(1))
    m = re.findall(r"\d+", s)
    if m:
        return min(int(x) for x in m), max(int(x) for x in m)
    raise ValueError(f"levels {s!r}")


def days(raw):
    """``{{dotw|Tu}}`` → ``['tuesday']`` (the days an Island Scan row is for)."""
    names = {"Su": "sunday", "M": "monday", "Mo": "monday", "Tu": "tuesday", "W": "wednesday", "We": "wednesday", "Th": "thursday",
             "F": "friday", "Fr": "friday", "Sa": "saturday", "Sat": "saturday"}
    out = []
    for m in re.findall(r"\{\{dotw\|([^}]*)\}\}", raw):
        for d in m.split("|"):
            d = d.strip()
            if d:
                out.append(names[d])
    return out


# ------------------------------------------------------------------ teams

POKEMON_KEYS = ("pokemon", "level", "gender", "ability", "held", "move1", "move2", "move3", "move4", "form", "caption", "ndex")


def pokemon_card(named):
    return {
        "species": clean(named.get("pokemon", "")), "ndex": named.get("ndex", ""), "level": int((re.match(r"\s*(\d+)", named.get("level", "")) or [0, 0])[1]),  # "50<br><small>Sp. Def +1</small>": the number
        "gender": clean(named.get("gender", "")) or None, "ability": clean(named.get("ability", "")) or None,
        "held": clean(named.get("held", "")) or None, "form": clean(named.get("form", "")) or None,
        "moves": [clean(named[f"move{i}"]) for i in range(1, 5) if clean(named.get(f"move{i}", ""))],
        "caption": clean(named.get("caption", "")),
    }


def parties(lines):
    """The ``{{Party}}`` teams of a section: ``[{class, name, game, caption, choice, pokemon: [card]}]``.

    ``choice`` is the starter named by ``{{PlayerChoice|ndex|Name}}`` in the caption (the team the
    rival or captain brings against that choice)."""
    text = "\n".join(lines)
    calls = templates(text, r"Party/end|Party|Pokémon")
    out, cur = [], None
    for name, pos, named, _ in calls:
        if name == "Party":
            choice = None
            m = re.search(r"\{\{PlayerChoice\|\d+\|([^|}]+)", named.get("caption", ""))
            if m:
                choice = m.group(1).strip()
            cur = {"class": clean(named.get("class", "")), "name": clean(named.get("name", "")), "game": clean(named.get("game", "")),
                   "caption": clean(named.get("caption", "")), "choice": choice, "count": named.get("pokemon", ""), "pokemon": []}
            out.append(cur)
        elif name == "Party/end":
            cur = None
        elif name == "Pokémon" and cur is not None:
            cur["pokemon"].append(pokemon_card(named))
    return out


def cards(lines):
    """Every ``{{Pokémon}}`` card of a section, in order (totem battles, statics)."""
    return [pokemon_card(named) for name, pos, named, _ in templates("\n".join(lines), r"Pokémon") if named.get("pokemon")]


# ------------------------------------------------------------------ items

def itemlists(lines):
    """``{{Itemlist|item|where|Su=yes|…}}`` rows: ``[{item, where, games: set, display}]``."""
    out = []
    for name, pos, named, _ in templates("\n".join(lines), r"Itemlist"):
        games = {k for k in ("Su", "S", "M", "US", "UM") if named.get(k, "").strip().lower() == "yes"}
        if "S" in games:
            games = (games - {"S"}) | {"Su"}
        out.append({"item": clean(pos[0]) if pos else "", "where": clean(pos[1]) if len(pos) > 1 else "",
                    "games": games, "display": clean(named.get("display", "")), "raw_display": named.get("display", "")})
    return out


def tm_locations(text):
    """``{{tmlist/loc7|NN|move|type|Sun/Moon place|Ultra place|Sun/Moon price|Ultra price}}`` rows:
    ``{number: {"sun_moon": (where, links, price), "ultra_sun_ultra_moon": (…)}}``. An empty Ultra column is the
    same as Sun and Moon's; ``links`` are the linked page titles (``{{rt|1|Alola}}`` → ``Alola Route 1``); ``price``
    is the mart price, or None when the TM is not bought."""
    out = {}
    for _name, pos, _named, _ in templates(text, r"tmlist/loc7"):
        pos = pos + [""] * (7 - len(pos))
        num, where_sm, where_us, price_sm, price_us = int(pos[0]), pos[3], pos[4], pos[5], pos[6]
        if not where_us.strip():
            where_us, price_us = where_sm, price_sm if price_sm.strip() else price_us

        def one(where, price):
            links = [f"Alola Route {m}" for m in re.findall(r"\{\{rt\|(\d+)\|Alola\}\}", where)]
            links += re.findall(r"\{\{al\|([^|}]+)\}\}", where)
            links += [m.split("|")[0] for m in re.findall(r"\[\[([^\]]+)\]\]", where)]
            digits = re.sub(r"\D", "", re.sub(r"\{\{pdollar\}\}", "", price))
            return clean(where.replace("{{al|", "{{p|")), links, int(digits) if digits else None
        out[num] = {"sun_moon": one(where_sm, price_sm), "ultra_sun_ultra_moon": one(where_us, price_us)}
    return out
