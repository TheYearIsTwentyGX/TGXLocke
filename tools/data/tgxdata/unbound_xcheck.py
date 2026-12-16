"""Cross-checks of the Unbound build against its second sources. Each returns report lines; the build
prints them, and ``unbound_checks.py`` holds the counts to a floor.

- wild tables (the Unbound dex, read from the ROM) against the Location Guide v2.1.1.1's species
  lists per place: grass and caves, surfing, fishing, Rock Smash;
- boss teams (the 2.1.1.1 sheets) against the trainer documentation's 2.0.3.2 Showdown pastes, by
  trainer label, species and level;
- Difficult and Expert boss teams against nuzlocke.app's ``unbound`` league lists, by species.
"""

import re
from collections import Counter, defaultdict

from . import unbound as U
from . import unbound_curated as C
from .radred_build import key

SECTIONS = {"surfing": ("surf",), "fishing": ("old_rod", "good_rod", "super_rod"), "rock smash": ("rock_smash",)}
REGIONAL = r"(alolan?|galar(ian)?|hisuian?)$"


def _place_index():
    idx = {key(name): pid for pid, name, *_ in C.PLACES}
    idx.update({key(k): v for k, v in C.LEGEND_PLACES.items()})
    idx.update({key(k): v for k, v in C.TM_PLACES.items()})
    idx.update({key("Thundercap Mountain"): "thundercap_mountain", key("Frozen Heights"): "frozen_heights"})
    return idx


def _species_key(name):
    n = re.sub(r"[♀♂]️?", lambda m: "f" if m.group(0)[0] == "♀" else "m", name.strip())
    n = re.sub(r"\s*\(.*?\)", "", n)
    return key(n)


def guide_species(species_keys, offline=True):
    """{(place, kind): {species key}} from the Location Guide; kind is "land", "surfing", "fishing" or
    "rock smash". Within a column, a label cell (Old Rod, Rock Smash, Swarm, Special Encounter,
    Underwater, Headbutt Trees) switches what the species below it are; only species names count."""
    places = _place_index()
    labels = {"surfing": "surfing", "fishing": "fishing", "oldrod": "fishing", "goodrod": "fishing", "superrod": "fishing",
              "rocksmash": "rock smash", "underwater": "land", "swarm": None, "specialencounter": None, "headbutttrees": None}
    out = defaultdict(set)
    for tab, kind0 in (("Grass & Cave Encounters", "land"), ("Surfing, Fishing, Rock Smash", "surfing")):
        rows = U.sheet("locations", tab, offline)
        kind, cols, col_kind = kind0, {}, {}
        for r in rows:
            cells = [c.strip() for c in r]
            filled = [(j, c) for j, c in enumerate(cells) if c]
            if not filled:
                continue
            if len(filled) == 1 and filled[0][0] == 0 and key(filled[0][1]) in ("surfing", "fishing"):
                kind, cols = labels[key(filled[0][1])], {}
                continue
            hits = [(j, places.get(key(c))) for j, c in filled]
            if sum(1 for _, p in hits if p) * 2 >= len(filled):
                cols = {j: p for j, p in hits if p}
                col_kind = {j: kind for j in cols}
                continue
            for j, c in filled:
                k = key(re.sub(r"\(.*?\)", "", c))
                if k in labels:
                    col_kind[j] = labels[k]
                    continue
                sk = _species_key(c)
                if j in cols and col_kind.get(j) and sk in species_keys:
                    out[(cols[j], col_kind[j])].add(sk)
    return out


def wild(b):
    """The build's tables against the guide's lists, per place and kind."""
    names = {s["id"]: _species_key(s["name"]) for s in b.species}
    ours = defaultdict(set)
    for e in b.encounters:
        for m in e["methods"]:
            if any(c.startswith("swarm:") for c in m.get("conditions", [])) or m["method"] == "raid":
                continue
            kind = "land" if m["method"] == "land" else next((k for k, v in SECTIONS.items() if m["method"] in v), None)
            if m["method"] == "surf" and "field_move:dive" in m["requires"]:
                kind = "land"
            for s in m["species"]:
                ours[(e["location"], kind)].add(names[s["species"]])
                base = re.sub(r"(alolan?|galar(ian)?|hisuian?)$", "", names[s["species"]])
                ours[(e["location"], kind)].add(base)
    keys = {_species_key(s['name']) for s in b.species} | {re.sub(REGIONAL, '', _species_key(s['name'])) for s in b.species}
    keys |= {k for x in list(keys) for k in (re.sub(r'^(.*?)(alolan?|galar(ian)?|hisuian?)$', r'\2\1', x),)}
    guide = guide_species(keys, b.offline)
    lines, same, compared = [], 0, 0
    for (pid, kind), want in sorted(guide.items()):
        have = ours.get((pid, kind), set())
        compared += 1
        missing = sorted(w for w in want if w not in have)
        if not missing:
            same += 1
        else:
            lines.append(f"wild {pid} {kind}: the Location Guide lists {missing}, the ROM's tables do not have them")
    return compared, same, lines


def paste_teams(text):
    """{trainer label: [(species key, level)]} from a Showdown export whose nicknames are trainer labels."""
    out = defaultdict(list)
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        lines = [l.strip() for l in block.strip().splitlines() if l.strip()]
        if not lines:
            continue
        m = re.match(r"^(.*?) \(([^()]+)\)(?: \([MF]\))?(?:\s*@.*)?$", lines[0])
        lv = next((int(l.split(":")[1]) for l in lines if l.startswith("Level:")), None)
        if not m or lv is None:
            continue
        sp = re.sub(r"-(Mega|Mega-[XY]|Primal)$", "", m.group(2).strip())
        out[m.group(1).strip()].append((key(sp), lv))
    return out


def bosses_vs_pastes(sheet_labels, offline=True):
    """sheet_labels: {(difficulty, label): [(species key, level)]} gathered by the build."""
    pastes = {d: paste_teams(t) for d, t in U.pastes(offline).items()}
    compared, same, lines = 0, 0, []
    for (diff, label), team in sorted(sheet_labels.items()):
        p = pastes.get(diff.lower(), {}).get(label)
        if p is None:
            continue
        compared += 1
        a = Counter(s for s, _ in team)
        b = Counter(re.sub(r"(alolan?|galar(ian)?|hisuian?)$", "", s) for s, _ in p)
        a = Counter(re.sub(r"(alolan?|galar(ian)?|hisuian?)$", "", s) for s in a.elements())
        if a == b:
            same += 1
        else:
            lines.append(f"{diff} {label}: 2.1.1.1 sheet {sorted(a.elements())}, 2.0.3.2 paste {sorted(b.elements())}")
    return compared, same, lines


def league(offline=True):
    """{nuzlocke.app boss id: {species key}} from nuzlocke.data's league list."""
    out, cur = defaultdict(set), None
    for line in U.text("nuzlocke_data", "leagues/unbound.txt", offline).splitlines():
        if line.startswith("--"):
            cur = line[2:].split("|")[0]
        elif cur and line.strip() and not line.startswith("#"):
            out[cur].add(key(line.split("|")[0]))
    return out


def bosses_vs_league(bosses_by_game, sp_name, offline=True):
    lg = league(offline)
    compared, same, lines = 0, 0, []
    for gid, (trainers, bosses) in bosses_by_game.items():
        tr = {t["id"]: t for t in trainers}
        for b in bosses:
            nz = b.get("nzsav")
            if not nz or nz not in lg:
                continue
            ours = {key(sp_name[m["species"]]) for v in b["variants"] for m in tr[v["trainer"]]["party"]}
            ours |= {re.sub(r"(alolan?|galar(ian)?|hisuian?)$", "", x) for x in ours}
            theirs = {re.sub(r"(alolan?|galar(ian)?|hisuian?)$", "", x) for x in lg[nz]}
            compared += 1
            shared = len(theirs & ours) / max(1, len(theirs))
            if shared >= 0.5:
                same += 1
            else:
                lines.append(f"{gid} {b['id']} ({nz}): nuzlocke.app has {sorted(theirs - ours)} not in the 2.1.1.1 sheet")
    return compared, same, lines
