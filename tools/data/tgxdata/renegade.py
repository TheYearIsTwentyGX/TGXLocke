"""Renegade Platinum's documentation: the pinned text files, and parsers for each of them.

Drayano ships Renegade Platinum (v1.3.0, 2019-04-16, the latest release) as a patch with text
documentation: Wild Pokemon, Trainer Pokemon, Pokemon Changes, Move/Type/Evolution/Item/Trade
Changes, Special Events and NPC Changes. The hack has no source, so these files are the source.
They are read from a mirror that reproduces them verbatim, zhenga8533/renegade-platinum-wiki
(``data/documentation/``), pinned to a commit, each file's sha256 in ``sources.lock.json``
(``renegade_platinum``). The documents carry no licence: only facts are extracted, with credit.

Every parser is regular-expression based and fails loudly on a line it cannot read, so a doc
revision that changes a format stops the build instead of silently dropping data.

    python3 -I tools/data/tgxdata/renegade.py   # once, with network: caches the docs and PokeAPI files

Standard library only.
"""

import hashlib
import json
import re
import sys
import unicodedata
from collections import OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"

if __package__ in (None, ""):
    sys.path.insert(0, str(HERE.parent))
    from tgxdata.remote import PinnedRepo  # noqa: E402
    from tgxdata.pokeapi import PokeAPI  # noqa: E402
else:
    from .remote import PinnedRepo
    from .pokeapi import PokeAPI

DOC_DIR = "data/documentation"
DOCS = ["Wild Pokemon.txt", "Pokemon Changes.txt", "Trainer Pokemon.txt", "Move Changes.txt", "Type Changes.txt",
        "Evolution Changes.txt", "Item Changes.txt", "Trade Changes.txt", "Special Events.txt", "NPC Changes.txt",
        "Changelog.txt"]

# The moves Renegade Platinum overwrites in the ROM (Move Changes.txt, "Move Replacements"):
# every reference to the old move (learnsets, trainers, TMs) is now the new one.
MOVE_REPLACEMENTS = OrderedDict([
    ("barrage", "draining_kiss"), ("brine", "scald"), ("constrict", "icicle_crash"), ("horn_drill", "drill_run"),
    ("lunar_dance", "moonblast"), ("luster_purge", "dazzling_gleam"), ("mist_ball", "disarming_voice"),
    ("sand_tomb", "bulldoze"), ("submission", "play_rough"), ("twister", "hurricane"), ("volt_tackle", "wild_charge"),
])
# Item Changes.txt, "Replaced Items".
ITEM_REPLACEMENTS = OrderedDict([
    ("contest_pass", "ice_stone"), ("coupon_1", "red_orb"), ("coupon_2", "blue_orb"), ("coupon_3", "jade_orb"),
    ("loot_sack", "prism_scale"), ("point_card", "silver_wing"), ("rule_book", "rainbow_wing"), ("s_s_ticket", "tea"),
    ("seal_bag", "gs_ball"), ("storage_key", "mysterious_invitation"),
])


def lock():
    return json.loads(LOCK.read_text())["renegade_platinum"]


def doc_repo(offline=True, **kw):
    src = lock()
    return PinnedRepo(src["repo"], src["commit"], offline=offline, **kw)


def read_docs(offline=True):
    """{file name: text}, each verified against its pinned sha256."""
    src, repo = lock(), doc_repo(offline)
    out = {}
    for name in DOCS:
        data = repo.get(f"{DOC_DIR}/{name}")
        digest = hashlib.sha256(data).hexdigest()
        if digest != src["files"][name]:
            raise SystemExit(f"{name}: sha256 {digest} does not match sources.lock.json ({src['files'][name]})")
        out[name] = data.decode("utf-8-sig").replace("\r\n", "\n")
    return out


# --------------------------------------------------------------------------- names

def key(s):
    """A spelling-proof key for names: 'Nidoran♀' -> 'nidoranf', "Farfetch'd" -> 'farfetchd'."""
    s = s.replace("♀", "f").replace("♂", "m")
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9]", "", s.lower())


class Names:
    """Maps the docs' spellings onto contract ids; unknown names are collected, not guessed."""

    MOVE_ALIASES = {"feintattack": "faint_attack", "highjumpkick": "hi_jump_kick", "smellingsalts": "smelling_salt",
                    "visegrip": "vice_grip", "ancientpower": "ancient_power"}
    ITEM_ALIASES = {"kingsrock": "kings_rock",
                    "vsrecorder": "vs_recorder", "vsseeker": "vs_seeker", "oddinvitation": "mysterious_invitation"}
    ABILITY_ALIASES = {}

    def __init__(self, species, moves, items, abilities):
        self.species = self._index(species, {})
        self.moves = self._index(moves, self.MOVE_ALIASES)
        self.items = self._index(items, self.ITEM_ALIASES)
        self.abilities = self._index(abilities, self.ABILITY_ALIASES)
        self.unknown = OrderedDict()

    @staticmethod
    def _index(records, aliases):
        idx = {}
        for r in records:
            idx[key(r["id"])] = r["id"]
            idx[key(r["name"])] = r["id"]
        idx.update(aliases)
        return idx

    def _get(self, kind, table, name, ctx):
        k = key(name)
        if k in table:
            return table[k]
        self.unknown.setdefault(f"{kind} {name!r}", ctx)
        return None

    def sp(self, name, ctx=""):
        return self._get("species", self.species, name, ctx)

    def mv(self, name, ctx=""):
        return self._get("move", self.moves, name, ctx)

    def it(self, name, ctx=""):
        return self._get("item", self.items, name, ctx)

    def ab(self, name, ctx=""):
        return self._get("ability", self.abilities, name, ctx)

    def check(self):
        if self.unknown:
            raise SystemExit("Renegade Platinum docs: unknown names:\n" + "\n".join(f"  {k} ({v})" for k, v in self.unknown.items()))


# --------------------------------------------------------------------------- Wild Pokemon.txt

LEVEL_KINDS = {"walking": "land", "surf": "surf", "honey tree": "honey_tree", "all rods": "rods"}
ROW_LABELS = {"Morning": ("land", "time:morning"), "Day": ("land", "time:day"), "Night": ("land", "time:night"),
              "Poké Radar": ("land", "radar"), "Surf": ("surf", None), "Old Rod": ("old_rod", None),
              "Good Rod": ("good_rod", None), "Super Rod": ("super_rod", None), "Honey Tree": ("honey_tree", None)}
ROD_LEVELS = {"old_rod": (10, 10), "good_rod": (25, 25), "super_rod": (50, 50)}  # "Fishing rod encounters have fixed levels"


LEVELS_LINE = re.compile(r"^(?:Wild )?Levels?: ")


def parse_wild(text):
    """[{name, line, levels: {kind: (lo, hi)}, rows: [(method, condition, [(species name, rate)], line)]}]"""
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("Area Changes"))
    areas, cur = [], None
    for i in range(start + 2, len(lines)):
        l = lines[i].rstrip()
        if not l or l.startswith("====="):
            continue
        lv = LEVELS_LINE.match(l)
        if lv:
            cur["levels"] = _levels(l[lv.end():], i + 1)
            continue
        m = re.match(r"^(Morning|Day|Night|Poké Radar|Surf|Old Rod|Good Rod|Super Rod|Honey Tree)\s{2,}(.+)$", l)
        if m:
            method, cond = ROW_LABELS[m.group(1)]
            if m.group(2).strip() == "-":  # an empty row
                continue
            mons = []
            for part in m.group(2).split(", "):
                pm = re.fullmatch(r"(.+?) \((\d+)%\)", part.strip())
                if not pm:
                    raise SystemExit(f"Wild Pokemon.txt:{i + 1}: cannot read {part!r}")
                mons.append((pm.group(1), int(pm.group(2))))
            cur["rows"].append((method, cond, mons, i + 1))
            continue
        if LEVELS_LINE.match(lines[i + 1]):
            cur = {"name": l, "line": i + 1, "levels": {}, "rows": []}
            areas.append(cur)
            continue
        raise SystemExit(f"Wild Pokemon.txt:{i + 1}: cannot read {l!r}")
    return areas


def _levels(s, line):
    out = {}
    for part in s.split(", "):
        m = re.fullmatch(r"(\d+)(?: - (\d+))?(?: \(([^)]+)\))?", part.strip())
        if not m:
            raise SystemExit(f"Wild Pokemon.txt:{line}: cannot read levels {part!r}")
        lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
        out[LEVEL_KINDS[(m.group(3) or "walking").lower()]] = (lo, hi)
    return out


# --------------------------------------------------------------------------- Pokemon Changes.txt

STAT_KEYS = {"HP": "hp", "Atk": "atk", "Def": "def", "SAtk": "spa", "SDef": "spd", "Spd": "spe"}
# The forme each multi-form species has in our data (one record per species).
DEFAULT_FORMES = {"Normal Forme", "Plant Forme", "Land Forme", "Altered Forme"}


def parse_pokemon_changes(text):
    """{dex: {"name", "line", "blocks": [(field, variant, forme, [lines], line)]}}.

    ``field`` is the block heading ("Ability", "Base Stats", "Level Up", ...), ``variant`` is
    "complete", "classic" or None (both), ``forme`` the "(... Forme)" qualifier or None.
    """
    lines = text.split("\n")
    out, cur, i = OrderedDict(), None, 0
    start = next(i for i, l in enumerate(lines) if l.startswith("Specific Changes"))
    i = start + 2
    while i < len(lines):
        l = lines[i].rstrip()
        m = re.fullmatch(r"(\d{3}) - (.+)", l)
        if m and i > 0 and lines[i - 1].startswith("====") and lines[i + 1].startswith("===="):
            cur = {"name": m.group(2), "line": i + 1, "blocks": []}
            out[int(m.group(1))] = cur
            i += 2
            continue
        hm = re.fullmatch(r"([A-Z][A-Za-z ]+?)((?: \([A-Za-z ]+\))*):", l) or re.fullmatch(r"(Level Up|Moves|Evolution|Ability|Type|Base Stats)()[;:]?", l)
        if hm and cur is not None:
            quals = re.findall(r"\(([A-Za-z ]+)\)", hm.group(2))
            variant = next((q.lower() for q in quals if q in ("Complete", "Classic")), None)
            forme = next((q for q in quals if q.endswith("Forme")), None)
            body, j = [], i + 1
            while j < len(lines) and lines[j].strip():
                body.append(lines[j].rstrip())
                j += 1
            cur["blocks"].append((hm.group(1), variant, forme, body, i + 1))
            i = j
            continue
        if l and not l.startswith("====") and not l.startswith("(") and cur is not None:  # "(...)" lines are remarks
            raise SystemExit(f"Pokemon Changes.txt:{i + 1}: cannot read {l!r}")
        i += 1
    return out


TYPOS = []  # documentation slips the parsers read through, reported by the build


def old_new(body, line):
    old = next((b for b in body if b.startswith("Old ")), None)
    new = next((b for b in body if b.startswith("New ")), None)
    olds = [b for b in body if b.startswith("Old ")]
    if new is None and len(olds) == 2:
        new = "New " + olds[1][4:]  # a typo in the docs: the second "Old" line is the new value (Volbeat's stats)
        TYPOS.append(f"Pokemon Changes.txt:{line}: two 'Old' lines; the second read as 'New'")
    if new is None:
        raise SystemExit(f"Pokemon Changes.txt:{line}: no 'New' line in {body!r}")
    return (old[4:].strip() if old else None), new[4:].strip()


def stats_of(s, line):
    out = {}
    for part in s.split(" / "):
        m = re.fullmatch(r"(\d+) (HP|Atk|Def|SAtk|SDef|Spd|BST)", part.strip())
        if not m:
            raise SystemExit(f"Pokemon Changes.txt:{line}: cannot read stats {s!r}")
        if m.group(2) != "BST":
            out[STAT_KEYS[m.group(2)]] = int(m.group(1))
    return out


def level_up_of(body, line):
    out = []
    for b in body:
        m = re.fullmatch(r"(\d+) - (.+?)( \(!!\))?", b.strip())
        if not m:
            raise SystemExit(f"Pokemon Changes.txt:{line}: cannot read level-up move {b!r}")
        out.append((int(m.group(1)), m.group(2)))
    return out


def compat_of(b, line):
    """'Now compatible with TM88, Hurricane. (!!)' -> ("machine", "tm88", "Hurricane", complete_only)."""
    complete_only = "(Complete only)" in b
    m = re.match(r"Now compatible with (TM|HM)(\d\d), (.+?)\.", b)
    if m:
        return "machine", f"{m.group(1).lower()}{m.group(2)}", m.group(3), complete_only
    m = re.match(r"Now compatible with (.+?) from the Move Tutor\.", b)
    if m:
        return "tutor", None, m.group(1), complete_only
    raise SystemExit(f"Pokemon Changes.txt:{line}: cannot read move compatibility {b!r}")


# --------------------------------------------------------------------------- Trainer Pokemon.txt

SUMMARY = re.compile(r"^(?P<label>\S.*?)\s{2,}(?P<party>\S.*\bLv\. \d+.*)$")
DETAIL = re.compile(r"^(?P<sp>.+?) \(Lv\. (?P<lv>\d+)(?:, (?P<iv>\d+) IV)?\) @ (?P<item>.+?)\s+/\s+(?P<nature>\S+)\s+/\s+"
                    r"(?P<ability>.+?)\s+/\s+(?P<moves>.+?)(?:\s+\(!\))?\s*$")
REMATCH_TAG = re.compile(r"\s*\((?:\d|C|S)\)$")


def parse_trainers(text):
    """[{section, line, teams: [{label, flags, party: [(species, level)], line}], details: [{label, rows, line}]}].

    Rematch teams (the "Rematches" lists and labels tagged (3), (C), ...) and the "[Battle
    Marathon Only]" teams are left out, as for every other game (no VS Seeker rematches).
    """
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("Area Changes"))
    sections, cur, mode, i = [], None, "teams", start + 2
    while i < len(lines):
        l = lines[i].rstrip()
        nxt = lines[i + 1].rstrip() if i + 1 < len(lines) else ""
        if nxt == "---" and l:
            cur = {"section": l, "line": i + 1, "teams": [], "details": []}
            sections.append(cur)
            mode, sub, i = "teams", None, i + 2
            continue
        if not l or l.startswith("Note:"):
            i += 1
            continue
        if l == "Rematches" or l.startswith("[Battle Marathon"):
            mode, i = "skip", i + 1
            continue
        m = SUMMARY.match(l)
        if m and not DETAIL.match(l):
            if mode == "teams" and not REMATCH_TAG.search(m.group("label")):
                label, flags = _label(m.group("label"))
                party = []
                for part in m.group("party").split(", "):
                    pm = re.fullmatch(r"(.+?) Lv\. (\d+)", part.strip())
                    if not pm:
                        raise SystemExit(f"Trainer Pokemon.txt:{i + 1}: cannot read {part!r}")
                    party.append((pm.group(1), int(pm.group(2))))
                cur["teams"].append({"label": label, "flags": flags, "party": party, "line": i + 1, "sub": sub})
            i += 1
            continue
        if not DETAIL.match(nxt):  # a sub-heading such as "With Rock Climb": the teams below it follow
            sub, mode, i = l, "teams", i + 1
            continue
        # a detail block: a trainer label, then rows until a blank line
        rows, j = [], i + 1
        while j < len(lines) and lines[j].strip():
            dm = DETAIL.match(lines[j].rstrip())
            if not dm:
                raise SystemExit(f"Trainer Pokemon.txt:{j + 1}: cannot read {lines[j]!r}")
            rows.append({**dm.groupdict(), "line": j + 1})
            j += 1
        if not rows:
            raise SystemExit(f"Trainer Pokemon.txt:{i + 1}: cannot read {l!r}")
        label = re.sub(r"^\(R\d\)\s*", "", l)
        cur["details"].append({"label": _label(label)[0], "rows": rows, "line": i + 1})
        i = j
    return sections


def _label(s):
    flags = set()
    s = s.strip()
    while True:
        m = re.search(r"\s*(\(!\)|\*)$", s)
        if not m:
            break
        flags.add(m.group(1))
        s = s[:m.start()].strip()
    return s, flags


# --------------------------------------------------------------------------- the small docs

def parse_move_changes(text):
    """{"modifications": {move name: {field: new value}}, "types": {move name: type}}"""
    mods, cur = OrderedDict(), None
    body = text.split("Move Modifications", 1)[1].split("\n")
    for l in body:
        l = l.rstrip()
        if not l or l.startswith("=") or l.startswith("Some moves") or l.startswith("There are also"):
            continue
        m = re.fullmatch(r"(Power|Accuracy|PP|Type|Effect|Recovery): (.+?) >> (.+?)(?: \(Engine limitation\))?", l)
        if m:
            mods[cur][m.group(1).lower()] = m.group(3)
            continue
        cur = l
        mods[cur] = OrderedDict()
    types = {}
    for m in re.finditer(r"^- (?:Curse) is now a (\w+)-type", text, re.M):
        types["Curse"] = m.group(1).lower()
    m = re.search(r"^- (.+?) are now (\w+)-type", text, re.M)
    if m:
        for n in re.split(r", | and ", m.group(1)):
            types[n] = m.group(2).lower()
    return {"modifications": mods, "types": types}


def parse_type_changes(text):
    """[(dex, name, old types, new types, line)] from the 'Pokémon Type Changes' table (Complete only)."""
    out = []
    for i, l in enumerate(text.split("\n")):
        m = re.match(r"^#(\d{3}) (.+?)\s{2,}(.+?)\s{2,}(.+?)\s{2,}", l)
        if m:
            out.append((int(m.group(1)), m.group(2).strip(), _types(m.group(3)), _types(m.group(4)), i + 1))
    return out


def _types(s):
    return [t.strip().lower() for t in s.split("/")]


def parse_evolution_changes(text):
    """[(species name, kind, target or None, value, line)]: kind is item, level, level_new, stone_only, friendship."""
    out = []
    for i, l in enumerate(text.split("\n")):
        l = l.strip()
        if not l.startswith("- "):
            continue
        m = re.fullmatch(r"- (.+?): Now able to evolve into (.+?) by using an? (.+?)\.", l)
        if m:
            out.append((m.group(1), "item", m.group(2), m.group(3), i + 1))
            continue
        m = re.fullmatch(r"- (.+?): Now evolves into (.+?) at Level (\d+)\.", l)
        if m:
            out.append((m.group(1), "level", m.group(2), int(m.group(3)), i + 1))
            continue
        m = re.fullmatch(r"- (.+?): Now able to evolve into (.+?) at Level (\d+)\.", l)
        if m:
            out.append((m.group(1), "level_new", m.group(2), int(m.group(3)), i + 1))
            continue
        m = re.fullmatch(r"- (.+?): Now only evolves into (.+?) with the (.+?)\.", l)
        if m:
            out.append((m.group(1), "stone_only", m.group(2), m.group(3), i + 1))
            continue
        m = re.fullmatch(r"- (.+?): Now evolves into (.+?) when happy regardless of the time\.", l)
        if m:
            out.append((m.group(1), "friendship", m.group(2), None, i + 1))
            continue
        raise SystemExit(f"Evolution Changes.txt:{i + 1}: cannot read {l!r}")
    return out


def parse_trades(text):
    """[{location, requested, species, nickname, item, ivs, nature, line}]"""
    out = []
    for m in re.finditer(r"^(.+)\n---\nYou will be asked for an? (.+?) in exchange for an? (?:\(German\) )?(.+?)\.\n\n"
                         r"(\S+) the .+\n- Item: (.+)\n- IVs: (.+)\n- Nature: (\w+)", text, re.M):
        ivs = {STAT_KEYS[k]: int(v) for v, k in re.findall(r"(\d+) (HP|Atk|Def|SAtk|SDef|Spd)", m.group(6))}
        out.append({"location": m.group(1).strip(), "requested": m.group(2), "species": m.group(3), "nickname": m.group(4),
                    "item": m.group(5).strip(), "ivs": ivs, "nature": m.group(7),
                    "line": text[:m.start()].count("\n") + 1})
    return out


def parse_tm_locations(text):
    """[(tm item id, move name, location, obtained, changed, line)] from Item Changes.txt's TM table."""
    out = []
    for i, l in enumerate(text.split("\n")):
        m = re.match(r"^(TM|HM)(\d\d) (.+?)\s{2,}(.+?)\s{2,}(.+?)(\s{2,}\*)?\s*$", l)
        if m:
            out.append((f"{m.group(1).lower()}{m.group(2)}", m.group(3).strip(), m.group(4).strip(), m.group(5).strip(),
                        bool(m.group(6)), i + 1))
    return out


def parse_tm_moves(text):
    """{tm item id: new move name} from 'Modified TMs'."""
    return {f"tm{m.group(1)}": m.group(3) for m in re.finditer(r"^- TM(\d\d): (.+?) >> (.+)$", text, re.M)}


def parse_key_items(text):
    """[(item name, location, method, marker, line)] from Item Changes.txt's 'Key Items' table."""
    sect = _section(text, "Key Items")
    base = text[:text.index(sect)].count("\n")
    out = []
    for i, l in enumerate(sect.split("\n")):
        m = re.match(r"^(\S.*?)\s{2,}(.+?)\s{2,}(.+?)(?:\s{2,}(\*\*?))?\s*$", l)
        if m and m.group(1) not in ("Item", "---") and not l.startswith("A *"):
            out.append((m.group(1), m.group(2), m.group(3), m.group(4) or "", base + i + 1))
    return out


def parse_item_locations(text):
    """[(item name, [location text], line)] from Item Changes.txt's 'Item Locations' table (held items)."""
    sect = _section(text, "Item Locations")
    base = text[:text.index(sect)].count("\n")
    out = []
    for i, l in enumerate(sect.split("\n")):
        m = re.match(r"^(\S.*?)\s{2,}(\S.*)$", l)
        if m and m.group(1) not in ("Item", "---"):
            out.append((m.group(1), _split_locs(m.group(2)), base + i + 1))
    return out


def _section(text, title):
    """The body of a '=====\\nTitle\\n=====' section, up to the next '=' rule."""
    body = text.split(f"\n{title}\n", 1)[1]
    body = body.split("\n", 1)[1] if body.startswith("=") else body
    return body.split("\n=", 1)[0]


def _split_locs(s):
    parts, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    # "attached to Bulbasaur, Chikorita and Treecko gifts" is one entry, not three places.
    for i, p in enumerate(parts):
        if p.startswith("attached to"):
            return parts[:i] + [", ".join(parts[i:])]
    return parts


# --------------------------------------------------------------------------- fetch

def needed_pokeapi(api, species_count=493):
    """The PokeAPI files the build reads: every species (stats, types, held items, USUM learnsets),
    every move by name (USUM numbers), and the version groups (to order past_values)."""
    paths = [api.path("pokemon"), api.path("move"), api.path("version-group"), api.path("item")]
    paths += [api.path("pokemon", n) for n in range(1, species_count + 1)]
    return paths


def fetch():
    src = lock()
    repo = doc_repo(offline=False, verbose=True)
    for name in DOCS:
        data = repo.get(f"{DOC_DIR}/{name}")
        digest = hashlib.sha256(data).hexdigest()
        status = "ok" if digest == src["files"].get(name) else f"MISMATCH ({digest})"
        print(f"{name}: {status}")
    pin = json.loads(LOCK.read_text())["pokeapi"]["commit"]
    api = PokeAPI(pin, verbose=True)
    n = api.repo.get_many(needed_pokeapi(api))
    print(f"PokeAPI: {n} files fetched")
    from .renegade_build import pokeapi_moves_needed  # the move list depends on Platinum's moves
    n = api.repo.get_many([api.path("move", api.id_of("move", m)) for m in pokeapi_moves_needed(api)])
    n += api.repo.get_many([api.path("version-group", i) for i in api.index("version-group").values()])
    print(f"PokeAPI moves and version groups: {n} files fetched")


if __name__ == "__main__":
    if __package__ in (None, ""):
        import tgxdata.renegade as _r
        _r.fetch()
    else:
        fetch()
