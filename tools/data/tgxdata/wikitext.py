"""Small readers for Bulbapedia wikitext: template calls, ``{{Party}}`` teams and ``{{catch/entry…}}`` rows.

Bulbapedia (CC BY-NC-SA) is read for facts only, at pinned revisions (``gen6.Bulbapedia``).
Standard library only.
"""

import re


def templates(text, name_re):
    """Every top-level call of a template whose name matches ``name_re``: ``[(name, [args], start)]``.

    Arguments are split on ``|`` outside nested ``{{…}}`` and ``[[…]]``; each is stripped."""
    out = []
    pat = re.compile(r"\{\{\s*(" + name_re + r")\s*(?=[|}])", re.I)
    for m in pat.finditer(text):
        i, depth, args, cur = m.end(), 1, [], []
        while i < len(text) and depth:
            two = text[i:i + 2]
            if two in ("{{", "[["):
                depth += 1
                cur.append(two)
                i += 2
                continue
            if two in ("}}", "]]"):
                depth -= 1
                if depth == 0:
                    break
                cur.append(two)
                i += 2
                continue
            c = text[i]
            if c == "|" and depth == 1:
                args.append("".join(cur))
                cur = []
            else:
                cur.append(c)
            i += 1
        args.append("".join(cur))
        out.append((m.group(1), [a.strip() for a in args[1:]], m.start()))
    return out


def named(args):
    """The ``key = value`` arguments of a template call as a dict."""
    out = {}
    for a in args:
        if "=" in a:
            k, v = a.split("=", 1)
            out[k.strip().lower()] = v.strip()
    return out


def positional(args):
    return [a for a in args if not re.match(r"^\s*[A-Za-z0-9_ ]+\s*=", a)]


def plain(s):
    """Wikitext → plain text: links and simple templates reduced to their label."""
    s = re.sub(r"<br\s*/?>", " ", s or "")
    s = re.sub(r"<[^>]+>", "", s)
    for _ in range(4):
        s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
        s = re.sub(r"\{\{(?:mcolor|pcolor|tcolor|icolor)\|([^|{}]*)(?:\|[^{}]*)?\}\}", r"\1", s, flags=re.I)
        s = re.sub(r"\{\{(?:tt|sup/\d+|color2|mcolor|pcolor|DL)\|(?:[^|{}]*\|)?([^|{}]*)(?:\|[^{}]*)?\}\}", r"\1", s, flags=re.I)
        s = re.sub(r"\{\{(?:p|m|t|a|i|ga|rt|tc|pkmn|pkmn2|badge|g|game|game2|player|Steven|gameabbrev\d)\|([^|{}]*)(?:\|[^{}]*)?\}\}", r"\1", s, flags=re.I)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    return re.sub(r"\s+", " ", s).strip()


def sections(text):
    """``[(level, title, start)]`` for every ``==heading==``."""
    return [(len(m.group(1)), plain(m.group(2)), m.start()) for m in re.finditer(r"^(={2,6})\s*(.*?)\s*\1\s*$", text, re.M)]


def heading_path(text, pos, secs=None):
    """The headings enclosing ``pos``, outermost first."""
    secs = secs if secs is not None else sections(text)
    path = []
    for lvl, title, start in secs:
        if start > pos:
            break
        path = [p for p in path if p[0] < lvl] + [(lvl, title)]
    return [t for _, t in path]


def parties(text):
    """Every ``{{Party}}`` block and the ``{{Pokémon}}`` calls after it, up to ``{{Party/end}}``.

    Returns ``[{head: {...}, path: [headings], pokemon: [{species, level, gender, ability, held, moves}]}]``."""
    secs = sections(text)
    out = []
    ends = [m.start() for m in re.finditer(r"\{\{\s*Party/(?:end|Footer)", text, re.I)]
    mons = templates(text, r"Pok[ée]mon")
    for name, args, start in templates(text, r"Party(?:/(?:Single|Double|Multi|Tag|Tabs?|\d))?"):
        end = next((e for e in ends if e > start), len(text))
        head = named(args)
        team = []
        for _, margs, mstart in mons:
            if start < mstart < end:
                d = named(margs)
                if "pokemon" not in d:
                    continue
                moves = [plain(d[f"move{i}"]) for i in range(1, 5) if d.get(f"move{i}")]
                team.append({"species": plain(d["pokemon"]), "level": d.get("level"), "gender": d.get("gender"),
                             "ability": plain(d.get("ability", "")) or None, "held": plain(d.get("held", "")) or None,
                             "moves": [m for m in moves if m and m != "None"], "form": d.get("form")})
        out.append({"head": head, "template": name, "path": heading_path(text, start, secs), "pokemon": team, "start": start})
    return out
