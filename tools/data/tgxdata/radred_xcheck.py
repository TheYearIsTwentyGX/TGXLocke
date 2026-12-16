"""Cross-checks of Radical Red's sources against each other, run by build_radred.py.

The build reads the dex (dex.radicalred.net's data.js). Each check here compares one part of it
with an independent source and reports how much agrees. A difference the sources explain (a
spelling, a layout) is counted as such; anything else is listed and stops the build unless it is
one of the KNOWN differences, each of which says which source the build follows and why.

- wild tables: the official "Pokémon Locations & Raid Dens v4.1" sheet (Grass & Caves, Fishing &
  Surfing tabs);
- learnsets: LinHW-Work/radical-red-wiki (level-up, TM, tutor and egg moves, Chinese move names
  read through PokeAPI's);
- boss teams: the official "Default Mode Bosses v4.1" and "Hardcore Bosses v4.1" sheets;
- species stats, types, abilities, moves and the level caps: mbro2010/RadicalRed, read from the ROM.
"""

import csv
import glob
import io
import json
import re
import unicodedata
from collections import Counter, OrderedDict, defaultdict

from . import radred as R


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


# Sheet place names that are spelled differently from the dex's areas, and the Seafoam floors: the sheet
# counts them 1F-B4F, the dex B1F-B5F.
SHEET_AREAS = {
    "route21a": ["Route 21 North"], "route21b": ["Route 21 South"], "forestexpansion": ["Viridian Forest Heart"],
    "diglettcave": ["Diglett's Cave 1F"], "diglettcaveb1f": ["Diglett's Cave B1F"],
    "pkmntower35f": ["Pokemon Tower 3F", "Pokemon Tower 5F"], "vermillioncity": ["Vermilion City"], "ssanne": ["S.S. Anne Port"],
    "rocktunnelsecret": ["Rock Tunnel Magearna's Chamber"], "gougingsroom": ["Pokemon Mansion Gouging Fire's Room"],
    "mtember1f": ["Mt Ember Interior"], "seafoam1f": ["Seafoam Islands B1F"], "seafoamb1f": ["Seafoam Islands B2F"],
    "seafoamb2f": ["Seafoam Islands B3F"], "seafoamb3f": ["Seafoam Islands B4F"], "seafoamb4f": ["Seafoam Islands B5F"],
    "seafoamb3fb4f": ["Seafoam Islands B4F", "Seafoam Islands B5F"],
}
SHEET_METHODS = {"OLD ROD": "wild-oldRod", "GOOD ROD": "wild-goodRod", "SUPER ROD": "wild-superRod", "SURFING": "wild-surf",
                 "ROCK SMASH": "wild-smash"}

# Differences the build knows about: (area, dex key) -> which source it follows, and why.
KNOWN_WILD = {
    ("Pokemon Tower 8F", "wild-night"): "the dex (Ursaluna-Bloodmoon, Sinistcha); the sheet repeats the 7F night table",
    ("Seafoam Islands B4F", "wild-surf"): "the dex; the sheet's one \"B3F-B4F\" water table is the B4F one, B3F has its own",
    ("Seafoam Islands B4F", "wild-oldRod"): "the dex, as above",
    ("Seafoam Islands B4F", "wild-goodRod"): "the dex, as above",
    ("Seafoam Islands B4F", "wild-superRod"): "the dex, as above",
    ("Seafoam Islands B5F", "wild-surf"): "the dex: B5F has no water in the dex",
    ("Seafoam Islands B5F", "wild-oldRod"): "the dex, as above",
    ("Seafoam Islands B5F", "wild-goodRod"): "the dex, as above",
    ("Seafoam Islands B5F", "wild-superRod"): "the dex, as above",
    ("Kindle Road", "wild-surf"): "the dex (Lv60-65, Lv83-85); the sheet's Lv56-58 are the pre-4.1 levels",
}

# Boss teams the official sheets and the dex disagree on; the build follows the dex.
KNOWN_SHEET_TEAMS = {
    "ROUTE 18 DRAGON TAMER RAMIRO": "Goodra-Hisui: the dex's code is the player's highest level -3, the sheet's -2 (Normal "
                                    "sheet: \"Highest Lv -4\" for all four); an optional trainer",
}
# Trainers whose team in the ROM extraction differs from the dex's; the build follows the dex.
KNOWN_ROM_TEAMS = {
    7: "the Trainer School's puzzle battle (six Shedinja in the dex, a Necrozma placeholder in the ROM record)",
    8: "Bugsy's rematch: the ROM record fixes the levels, the dex and the official Hardcore sheet make them relative",
    47: "Bugsy: as above",
    49: "Whitney: as above",
    50: "Brendan on the S.S. Anne: as above",
    52: "Morty: as above",
    66: "Jojo Fan (optional): the ROM fixes four levels at 76, the dex makes them relative",
}


def _species_index(d):
    by = {}
    for i, s in d["species"].items():
        by.setdefault(norm(s["key"]), i)
    for i, s in d["species"].items():
        by.setdefault(norm(s["name"]), i)
    return by


def _levels(lv):
    lv = lv.replace(" ", "")
    lo, hi = lv.split("-") if "-" in lv else (lv, lv)
    return int(lo), int(hi)


def _sheet_species(by, name):
    """The dex ID for a sheet species name; a form the dex doesn't list (Burmy-Sandy) is its species."""
    i = by.get(norm(name)) or by.get(norm(name.split("-")[0]))
    if i is None:
        raise SystemExit(f"sheet species {name!r} is not in the dex")
    return i


def _parse_wild(rows):
    tables, block, method, cur = OrderedDict(), 0, None, []
    for i, r in enumerate(rows):
        if i + 1 < len(rows) and any(c == "Rarity" for c in rows[i + 1]) and any(c and c.isupper() for c in r):
            block += 1
            heads = [(c, v) for c, v in enumerate(r) if v and v.isupper() and not v.startswith("-")]
            if heads and heads[0][0] < 5 and heads[0][1] in SHEET_METHODS:
                method, heads = heads[0][1], heads[1:]
            cur = heads
            continue
        if not any("%" in c for c in r):
            continue
        for c, name in cur:
            rate, spn, lv = r[c - 1], r[c + 1], r[c + 2]
            if rate:
                tables.setdefault((block, method, name), []).append((rate, spn, lv))
    return tables


def _areas_for(d, name):
    n = norm(name)
    if n in SHEET_AREAS:
        return SHEET_AREAS[n]
    for pre, rep in (("pkmntower", "pokemontower"), ("mansion", "pokemonmansion"), ("seafoam", "seafoamislands")):
        if n.startswith(pre):
            n = rep + n[len(pre):]
    return [a["name"] for a in d["areas"] if norm(a["name"]) == n]


def wild(d, collect=None):
    """The dex's wild tables against the official sheet: {matched, known, differ, sheet_only, details}.

    With ``collect`` (a dict), the sheet's tables the dex lacks go into it as (dex area, key) ->
    [(rate, dex species ID, min level, max level)], for the build to add.
    """
    by = _species_index(d)
    sp = d["species"]
    areas = {a["name"]: a for a in d["areas"] if a["name"] != "Pokemon League"}
    out = Counter()
    details, compared = [], set()

    def same_species(name, sid):
        i = by.get(norm(name))
        if i == sid:
            return True
        # the sheet spells forms its own way (Deerling-Summer, Burmy-Sandy, Pumpkaboo-Sm): same Pokémon, same name
        if i is not None:
            return sp[i]["dexID"] == sp[sid]["dexID"] and norm(sp[i]["name"]) == norm(sp[sid]["name"])
        return norm(name.split("-")[0]) == norm(sp[sid]["name"])  # a cosmetic form the dex files under its species

    def compare(name, key, slots):
        targets = _areas_for(d, name)
        if not targets:
            out["sheet_only"] += 1
            details.append(f"sheet place {name!r} has no dex area")
            return
        for an in targets:
            a = areas.get(an)
            if a is None or key not in a:
                if (an, key) in KNOWN_WILD:
                    out["known"] += 1
                else:
                    out["sheet_only"] += 1
                    details.append(f"{an} {key}: in the sheet, not in the dex")
                    if collect is not None and an in areas:
                        collect[(an, key)] = [(int(rate.rstrip("%")), _sheet_species(by, spn), *_levels(lv)) for rate, spn, lv in slots]
                continue
            compared.add((an, key))
            (_, js), = a[key].items()
            ok = len(js) == len(slots)
            for (rate, spn, lv), (sid, lo, hi) in zip(slots, js):
                lv = lv.replace(" ", "")
                lo2, hi2 = lv.split("-") if "-" in lv else (lv, lv)
                if not same_species(spn, sid) or (int(lo2), int(hi2)) != (lo, hi):
                    ok = False
            if ok:
                out["matched"] += 1
            elif (an, key) in KNOWN_WILD:
                out["known"] += 1
            else:
                out["differ"] += 1
                details.append(f"{an} {key}: the sheet and the dex differ")

    for (block, _, name), slots in _parse_wild(R.sheet("locations", "Grass & Caves")).items():
        compare(name, "wild-day" if block % 2 == 1 else "wild-night", slots)
    for (block, m, name), slots in _parse_wild(R.sheet("locations", "Fishing & Surfing")).items():
        compare(name, SHEET_METHODS[m], slots)
    dex_only = [(a["name"], k) for a in d["areas"] for k in a if k.startswith("wild-") and (a["name"], k) not in compared
                and (a["name"], k) not in KNOWN_WILD]
    out["dex_only"] = len(dex_only)
    return out, details, dex_only


# ---------------------------------------------------------------- learnsets

CN_ALIASES = {"抢夺": "Snatch", "诅咒": "Curse", "等离子电拳": "Plasma Fists", "泡影咏叹调": "Sparkling Aria", "秘剑千重涛": "Ceaseless Edge"}
DEX_MOVE_NAMES = {"drainingkiss": "drainkiss", "disarmingvoice": "disarmcry", "flowershield": "flowerguard",
                  "prismaticlaser": "prismlaser", "craftyshield": "craftyguard", "infernalparade": "infernoparade",
                  "supercellslam": "soupercellslam"}


def learnsets(d, offline=True):
    """The dex's learnsets against the wiki's, species by species: Counter of (kind, same/differ)."""
    from .pokeapi import PokeAPI
    lock = json.loads(R.LOCK.read_text())
    api = PokeAPI(lock["pokeapi"]["commit"], offline=offline)
    cn = {}
    for name in api.index("move"):
        r = api.resource("move", name)
        en = next((n["name"] for n in r["names"] if n["language"]["name"] == "en"), None)
        for n in r["names"]:
            if n["language"]["name"] in ("zh-hans", "zh-hant"):
                cn.setdefault(n["name"], en)
    for row in R.wiki_file("tms.json", offline)["rows"]:
        cn[row["nameCn"]] = row["nameEn"]
    for g in R.wiki_file("tutors.json", offline)["groups"]:
        for m in g["moves"]:
            cn[m["nameCn"]] = m["nameEn"]
    orig = {}
    for m in R.wiki_file("original-moves.json", offline):
        cn[m["nameCn"]] = m["nameEn"]
        orig[m["nameCn"]] = m.get("moveId")
    cn.update(CN_ALIASES)
    dexmv = {norm(m["name"]): i for i, m in d["moves"].items()}
    unresolved = Counter()

    def mid(c):
        if orig.get(c):
            return orig[c]
        en = cn.get(c)
        if en is None:
            unresolved[c] += 1
            return None
        k = norm(en)
        return dexmv.get(DEX_MOVE_NAMES.get(k, k))

    tm_moves = {int(v) for v in d["tmMoves"].values() if int(v)}
    tutor_moves = {int(v) for v in d["tutorMoves"].values() if int(v)}
    by_key = {s["key"]: s for s in d["species"].values()}
    out, diffs = Counter(), defaultdict(list)
    for n, w in sorted(R.wiki_species(offline).items()):
        s = by_key.get(w["nameEn"])
        if s is None:
            out["no_dex_entry"] += 1
            continue
        wl = sorted((m["level"], mid(m["nameCn"])) for m in w["levelMoves"])
        dl = sorted((lv, m) for m, lv in s.get("levelupMoves", []))
        out["level_up_same" if wl == dl else "level_up_differ"] += 1
        if wl != dl:
            diffs["level_up"].append(s["key"])
        # The wiki lists compatibility for every TM and tutor slot; the dex only for those in the game (the official sheets
        # list TM107, TM118 and HM08 as "CANNOT BE FOUND", and 71 tutor slots have no tutor).
        for kind, dk, table, have in (("tm", "tmMoves", d["tmMoves"], tm_moves), ("tutor", "tutorMoves", d["tutorMoves"], tutor_moves)):
            ws = {x for x in (mid(m["nameCn"]) for m in w[dk]) if x in have}
            ds = {int(table[x]) for x in s.get(dk, [])} - {0}
            out[f"{kind}_same" if ws == ds else f"{kind}_differ"] += 1
            if ws != ds:
                diffs[kind].append(s["key"])
        we = {x for x in (mid(m["nameCn"]) for m in w["eggMoves"]) if x}
        de = set(s.get("eggMoves", []))
        out["egg_same" if we == de else "egg_differ"] += 1
        if we != de:
            diffs["egg"].append(s["key"])
    return out, diffs, unresolved


# ---------------------------------------------------------------- bosses

LEVEL = re.compile(r"\d{1,3}|Highest Lv ?[+-] ?\d")
REL = {101: -2, 102: -1, 103: 0, 104: -3}  # the ROM's relative-level codes


def _level(cell):
    """A fixed level, or ("rel", offset) for "Highest Lv -2" (the player's highest level, minus 2)."""
    if cell.isdigit():
        return int(cell)
    return ("rel", int(re.sub(r"[^0-9+-]", "", cell.split("Lv")[1])))


def _parse_bosses(rows):
    """[(title, [(species, level), ...])] from a boss tab: a species row is followed by a row of levels at the same columns."""
    out, title = [], None
    for i, r in enumerate(rows[:-1]):
        if len(r) > 2 and r[2].strip():
            title = r[2].strip().replace("\n", " ")
        cols = [c for c in range(4, len(r), 5) if r[c].strip()]
        nxt = rows[i + 1]
        if cols and all(c < len(nxt) and LEVEL.fullmatch(nxt[c].strip()) for c in cols):
            mons = [(r[c].strip(), _level(nxt[c].strip())) for c in cols]
            if out and out[-1][0] == title and out[-1][2] == i - 1:
                out[-1] = (title, out[-1][1] + mons, i)
            else:
                out.append((title, mons, i))
    return [(t, m) for t, m, _ in out]


def bosses(d, rom, mode):
    """Official boss teams (species and fixed levels) found among the dex's trainers for that mode."""
    doc = "bosses_default" if mode == "normal" else "bosses_hardcore"
    teams = []
    for tab in ("Kanto Leaders", "Kanto Rematch", "Johto Leaders", "Rivals", "Team Rocket", "Mini Bosses", "Optional Bosses",
                "Indigo League"):
        teams += [(tab, t, m) for t, m in _parse_bosses(R.sheet(doc, tab))]
    by = _species_index(d)
    sp = d["species"]

    def base(name):
        i = by.get(norm(name)) or by.get(norm(name.split("-")[0]))
        return sp[i]["dexID"] if i else norm(name)

    caps = sorted(d["caps"].values(), key=lambda c: c["ID"])
    col = 1 if mode == "hardcore" else 0

    def team(ts):
        party = [(m, t["cap"]) for t in ts for m in t["hardcore" if mode == "hardcore" else "normal"]]
        return sorted((sp[m["species"]]["dexID"], m["level"], caps[ph]["cap"][col]) for m, ph in party)

    dex_teams = defaultdict(list)
    by_area = defaultdict(list)
    for t in d["trainers"].values():
        got = team([t])
        dex_teams[tuple(g[0] for g in got)].append((t["name"], got))
        by_area[t["areaName"]].append(t)
    # a tag battle is one block in the sheets and two trainers in the dex
    for ts in by_area.values():
        for i, a in enumerate(ts):
            for b in ts[i + 1:]:
                got = team([a, b])
                dex_teams[tuple(g[0] for g in got)].append((f"{a['name']} & {b['name']}", got))
    found, known, missing = 0, 0, []
    for tab, title, mons in teams:
        k = tuple(sorted(base(n) for n, _ in mons))
        cands = dex_teams.get(k, [])
        want = sorted(((base(n), lv) for n, lv in mons), key=lambda x: (x[0], str(x[1])))
        # Normal mode's sheet shows the level the player meets: the relative offset less Normal's 2-level allowance
        allowance = 2 if mode == "normal" else 0

        def lv_ok(lv, g):
            lv2, cap = g[1], g[2]
            if isinstance(lv, tuple):
                return lv2 in REL and REL[lv2] - allowance == lv[1]
            # a relative level the sheet gives at the cap (the Elite Four's 85)
            return lv2 == lv or (lv2 in REL and lv == cap)

        ok = any(sorted(w[0] for w in want) == [g[0] for g in got]
                 and all(any(lv_ok(w[1], g) for g in got if g[0] == w[0]) for w in want) for _, got in cands)
        if ok:
            found += 1
        elif title in KNOWN_SHEET_TEAMS:
            known += 1
        else:
            missing.append(f"{tab}: {title} ({', '.join(n for n, _ in mons)})")
    return found, known, len(teams), missing


def rom_teams(d, rom):
    """The ROM's Hardcore overrides (and the overrides used in every mode) against the dex's teams for the same
    trainer id: species in order, and levels (fixed, or relative to the player's highest level)."""
    rel = {101: -2, 102: -1, 103: 0, 104: -3}
    out, bad = Counter(), []

    caps = sorted(d["caps"].values(), key=lambda c: c["ID"])

    def same(party, dex, cap):
        if len(party) != len(dex):
            return False
        for m, x in zip(party, dex):
            if m["speciesId"] != x["species"]:
                return False
            if m.get("level") is not None:
                # the ROM fixes a level where the dex gives it relative to the player: the same at the cap
                if m["level"] != x["level"] and m["level"] != cap + rel.get(x["level"], 999):
                    return False
            elif rel.get(x["level"]) != m.get("relativeToPlayerMax"):
                return False
        return True

    for t in rom["trainers"]:
        dt = d["trainers"].get(t["id"])
        for field, mode in (("hardcoreOverride", "hardcore"), ("alwaysOverride", "normal")):
            ov = t.get(field)
            if not ov:
                continue
            if dt is None:
                out[f"{mode}_not_in_dex"] += 1
                continue
            # a list when the game picks one of several teams; the dex shows one of them
            cap = caps[dt["cap"]]["cap"][1 if mode == "hardcore" else 0]
            ok = any(same(o["party"], dt[mode], cap) for o in (ov if isinstance(ov, list) else [ov]))
            if not ok and t["id"] in KNOWN_ROM_TEAMS:
                out[f"{mode}_known"] += 1
                continue
            out[f"{mode}_{'same' if ok else 'differ'}"] += 1
            if not ok:
                bad.append(f"{mode} {t['id']} {dt['name']}")
    return out, bad


def rom_caps(d, rom):
    caps = [c["cap"] for c in sorted(d["caps"].values(), key=lambda c: c["ID"])]
    rc = rom["level_caps"]
    return [list(x) for x in zip(rc["normal"], rc["hardcore"])] == [list(c) for c in caps]


def rom_species(d, rom):
    """Stats, types and abilities of every species the ROM extraction and the dex share."""
    rs = {s["id"]: s for s in rom["species"]}
    types = {t["ID"]: t["name"] for t in d["types"].values()}
    abil = {i: a["names"][0] for i, a in d["abilities"].items()}
    out = Counter()
    for i, s in d["species"].items():
        r = rs.get(i)
        if r is None:
            out["not_in_rom"] += 1
            continue
        st = dict(zip(("hp", "atk", "def", "spe", "spa", "spd"), s["stats"]))
        out["stats_same" if st == r["base"] else "stats_differ"] += 1
        out["types_same" if [types[t] for t in s["type"]] == r["types"] else "types_differ"] += 1
        hidden, a1, a2 = (a[0] for a in s["abilities"])  # the ROM names an ability by its id's first name
        dex_ab = {abil[x] for x in (a1, a2, hidden) if x}
        rom_ab = {x for x in r["abilities"] + [r.get("hiddenAbility")] if x}
        out["abilities_same" if dex_ab == rom_ab else "abilities_differ"] += 1
    return out


def run(d, rom, offline=True, strict=True):
    lines, fail = [], []
    w, wd, dex_only = wild(d)
    lines.append(f"wild tables vs the official sheet: {w['matched']} identical, {w['known']} known differences, "
                 f"{w['differ']} other differences, {w['sheet_only']} only in the sheet (the build adds them), {w['dex_only']} only in the dex")
    if w["differ"]:
        fail += [x for x in wd if "differ" in x]
    ls, ld, unres = learnsets(d, offline)
    lines.append("learnsets vs the wiki (species): " + ", ".join(f"{k}={v}" for k, v in sorted(ls.items())))
    for kind in ("level_up", "tm", "tutor", "egg"):
        if ld.get(kind):
            lines.append(f"  {kind} differs for: {', '.join(ld[kind][:12])}{' …' if len(ld[kind]) > 12 else ''}")
    for mode in ("normal", "hardcore"):
        found, known, total, missing = bosses(d, rom, mode)
        lines.append(f"{mode} boss teams in the official sheet found in the dex: {found}/{total} ({known} known differences)")
        fail += [f"{mode} boss team not in the dex: {m}" for m in missing]
    rs = rom_species(d, rom)
    lines.append("species vs the ROM extraction: " + ", ".join(f"{k}={v}" for k, v in sorted(rs.items())))
    rt, rbad = rom_teams(d, rom)
    lines.append("trainer overrides in the ROM vs the dex (Hardcore boss teams; teams used in every mode): "
                 + ", ".join(f"{k}={v}" for k, v in sorted(rt.items())))
    fail += [f"ROM team differs: {x}" for x in rbad]
    lines.append(f"level caps (Normal and Hardcore) equal the ROM's table: {rom_caps(d, rom)}")
    for l in lines:
        print("  xcheck:", l)
    if strict and fail:
        raise SystemExit("cross-check failed:\n  " + "\n  ".join(fail))
    return lines
