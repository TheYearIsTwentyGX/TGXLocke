"""Sacred Gold and Storm Silver's documentation: the pinned text files, and parsers for each of them.

Drayano ships Sacred Gold and Storm Silver (v1.0.5, 2012-06-01, the last release) as Complete and
Classic patches for HeartGold and SoulSilver, with text documentation: Pokemon Locations (every wild
table), Pokemon Changes (stats, types, abilities, level-up moves, TM compatibility), Evolution
Changes, Item Locations (TMs, evolution and key items), Special Events (gifts, statics and the
legendaries), and a community Trainer Pokemon list that ships with the mirror (JD48096761's, for
Sacred Gold; the trainers are the same in both). The hack has no source, so these files are the
source. They are read from a mirror that reproduces them verbatim, zhenga8533-archive/sgss-wiki
(``data/documentation/``), pinned to a commit, each file's sha256 in ``sources.lock.json``
(``sacred_gold_storm_silver``). The documents carry no licence: only facts are extracted, with credit.

Two derived sources are read as cross-checks, never as data:

- nuzlocke.app's lists for the hack (domtronn/nuzlocke.data ``routes/sacredgold.txt``,
  ``routes/stormsilv.txt``, ``leagues/sssg.txt``, ``patches/sssg.txt``): a second, hand-entered
  transcription of the wild species, boss teams and changed stats and types.
- the same mirror's generated Pokédex pages (``docs/pokedex/pokemon/<name>.md``): another
  program's reading of Pokemon Changes.txt over HeartGold's learnsets. They use the same document,
  so they check how the notation is read, not the facts.

Every parser is regular-expression based and fails loudly on a line it cannot read.

    python3 -I tools/data/tgxdata/sgss.py   # once, with network: caches the docs, the lists and the pages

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
else:
    from .remote import PinnedRepo

DOC_DIR = "data/documentation"
DOCS = ["Pokemon Locations.txt", "Pokemon Changes.txt", "Trainer Pokemon.txt", "Evolution Changes.txt",
        "Item Locations.txt", "Special Events.txt", "Changelog.txt", "Patching Guide.txt", "Forum Post.txt"]
NZ_FILES = ["routes/sacredgold.txt", "routes/stormsilv.txt", "leagues/sssg.txt", "patches/sssg.txt"]
WIKI_DIR = "docs/pokedex/pokemon"
WIKI_MOVES = "docs/pokedex/moves"


def lock():
    return json.loads(LOCK.read_text())["sacred_gold_storm_silver"]


def doc_repo(offline=True, **kw):
    src = lock()
    return PinnedRepo(src["repo"], src["commit"], offline=offline, **kw)


def nz_repo(offline=True, **kw):
    src = json.loads(LOCK.read_text())["nuzlocke_data"]
    return PinnedRepo(src["repo"], src["commit"], offline=offline, **kw)


def _checked(data, want, name):
    digest = hashlib.sha256(data).hexdigest()
    if digest != want:
        raise SystemExit(f"{name}: sha256 {digest} does not match sources.lock.json ({want})")
    return data.decode("utf-8-sig").replace("\r\n", "\n")


def read_docs(offline=True):
    """{file name: text}, each verified against its pinned sha256."""
    src, repo = lock(), doc_repo(offline)
    return {name: _checked(repo.get(f"{DOC_DIR}/{name}"), src["files"][name], name) for name in DOCS}


def read_nz(offline=True):
    src, repo = lock(), nz_repo(offline)
    return {p: _checked(repo.get(p), src["nuzlocke_data_files"][p], p) for p in NZ_FILES}


def wiki_slug(species_id):
    return {"nidoran_f": "nidoran-f", "nidoran_m": "nidoran-m", "mr_mime": "mr-mime", "mime_jr": "mime-jr",
            "ho_oh": "ho-oh", "porygon_z": "porygon-z", "farfetchd": "farfetchd", "deoxys": "deoxys-normal",
            "wormadam": "wormadam-plant", "giratina": "giratina-altered", "shaymin": "shaymin-land"}.get(species_id, species_id.replace("_", "-"))


def read_wiki_pages(species_ids, offline=True):
    """{species id: page text}: the mirror's generated pages, at the pinned commit (git fixes their bytes)."""
    repo = doc_repo(offline)
    out = {}
    for sid in species_ids:
        data = repo.get(f"{WIKI_DIR}/{wiki_slug(sid)}.md", missing_ok=True)
        if data is not None:
            out[sid] = data.decode("utf-8")
    return out


# --------------------------------------------------------------------------- names

def key(s):
    """A spelling-proof key for names: 'Nidoran♀' -> 'nidoranf', "Farfetch’d" -> 'farfetchd'."""
    s = s.replace("♀", "f").replace("♂", "m").replace("é", "e")
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9]", "", s.lower())


class Names:
    """Maps the docs' spellings onto contract ids; unknown names are collected, not guessed."""

    # The docs' spellings that differ from HeartGold's names (after key()): Gen 5 renames and typos.
    MOVE_ALIASES = {"feintattack": "faint_attack", "highjumpkick": "hi_jump_kick", "smellingsalts": "smelling_salt",
                    "visegrip": "vice_grip"}
    ITEM_ALIASES = {}
    ABILITY_ALIASES = {}

    def __init__(self, species, moves, items, abilities):
        self.species = self._index(species, {})
        self.moves = self._index(moves, {})
        self.items = self._index(items, {})
        self.abilities = self._index(abilities, {})
        # Rotom's forms in the trainer list are Rotom: forms are not modelled
        self.species.update({f"rotom{f}": "rotom" for f in ("heat", "wash", "frost", "fan", "mow")})
        for table, aliases in ((self.moves, self.MOVE_ALIASES), (self.items, self.ITEM_ALIASES),
                               (self.abilities, self.ABILITY_ALIASES)):
            ids = set(table.values())
            for k, v in aliases.items():
                if v in ids and k not in table:
                    table[k] = v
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
            raise SystemExit("Sacred Gold and Storm Silver docs: unknown names:\n" + "\n".join(f"  {k} ({v})" for k, v in self.unknown.items()))


VERSIONS = ("sacred_gold", "storm_silver")
VERSION_TAG = {"sg": "sacred_gold", "ss": "storm_silver"}


def for_version(text, version):
    """A doc list with version markers -> [names] in this version.

    'Illumise [SG], Volbeat [SS]', 'Scyther (SG), Pinsir (SS), Heracross (SG/SS)' and
    'Arcanine, Alakazam (SG) / Gengar, Ninetales (SS)' are the three spellings the docs use.
    """
    groups = re.split(r"\s+/\s+(?=[A-Z])", text) if re.search(r"\((?:SG|SS)\)\s+/\s+", text) else [text]
    out = []
    for g in groups:
        gm = re.fullmatch(r"(.+?)\s*\((SG|SS)\)", g.strip()) if len(groups) > 1 else None
        if gm:
            if VERSION_TAG[gm.group(2).lower()] != version:
                continue
            g = gm.group(1)
        for part in g.split(","):
            part = part.strip()
            if not part:
                continue
            m = re.fullmatch(r"(.+?)\s*[\[(]((?:SG|SS)(?:/(?:SG|SS))?)[\])]", part)
            if m:
                tags = {VERSION_TAG[t.lower()] for t in m.group(2).split("/")}
                if version not in tags:
                    continue
                part = m.group(1)
            out.append(part)
    return out


# --------------------------------------------------------------------------- Pokemon Locations.txt

HEADERS = re.compile(r"^(Grass|Cave|Building|Surf|Old Rod|Good Rod|Super Rod|Rock Smash|Swarm|Meridian Sound|Pastoral Sound|"
                     r"Morning|Day|Night)(?:, (Morning / Day|Morning|Day|Night))?(\*)?:$")
TIMES = {None: None, "Morning / Day": ("morning", "day"), "Morning": ("morning",), "Day": ("day",), "Night": ("night",)}
METHOD = {"Grass": "land", "Cave": "land", "Building": "land", "Surf": "surf", "Old Rod": "old_rod", "Good Rod": "good_rod",
          "Super Rod": "super_rod", "Rock Smash": "rock_smash", "Swarm": "swarm", "Meridian Sound": "radio:hoenn_sound",
          "Pastoral Sound": "radio:sinnoh_sound"}
SPLIT_LEVELS = re.compile(r"^(Sacred Gold|Storm Silver) Wild Levels: (\d+) [–-] (\d+)$")


def parse_wild(text):
    """[{name, line, levels: {version or None: (lo, hi)} or None, notes, rows: [{method, times, waterfall, body, line}]}].

    ``body`` is the row's text with its wrapped lines joined; ``times`` is a tuple of times of day or
    None (every time). A header with no body that is followed by another header (Route 47's
    "Grass, Morning / Day*:" then "Day*:") shares that header's body; the merge is reported.
    """
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.strip() == "Encounters") + 2
    areas, cur, i = [], None, start
    merged = []
    while i < len(lines):
        l = lines[i].strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if not l:
            i += 1
            continue
        if nxt.startswith("Wild Levels") or SPLIT_LEVELS.match(nxt):
            cur = {"name": l, "line": i + 1, "levels": {}, "notes": [], "rows": []}
            areas.append(cur)
            i += 1
            while i < len(lines) and (lines[i].strip().startswith("Wild Levels") or SPLIT_LEVELS.match(lines[i].strip())):
                ll = lines[i].strip()
                sm = SPLIT_LEVELS.match(ll)
                if sm:
                    cur["levels"][VERSION_TAG["sg" if sm.group(1) == "Sacred Gold" else "ss"]] = (int(sm.group(2)), int(sm.group(3)))
                else:
                    m = re.fullmatch(r"Wild Levels: (?:N/A|(\d+) [–-] (\d+))", ll)
                    if not m:
                        raise SystemExit(f"Pokemon Locations.txt:{i + 1}: cannot read {ll!r}")
                    cur["levels"][None] = (int(m.group(1)), int(m.group(2))) if m.group(1) else None
                i += 1
            continue
        if l.startswith("Route 48") and nxt.startswith("Whirl Islands"):
            # Route 48's heading has no body: the page break in the doc put Whirl Islands B2F after it.
            i += 1
            continue
        hm = HEADERS.match(l)
        if hm and cur is not None:
            kind, time, star = hm.group(1), hm.group(2), bool(hm.group(3))
            if kind in ("Morning", "Day", "Night"):  # "Day*:" on its own, after "Grass, Morning / Day*:"
                time, kind = kind, cur["rows"][-1]["kind"] if cur["rows"] else "Grass"
            body, j = [], i + 1
            while j < len(lines) and lines[j].strip() and not HEADERS.match(lines[j].strip()):
                bl = lines[j].strip()
                if re.match(r"\((?!\d)", bl):  # Whirl Islands B3F: "(See near bottom for Bell Tower)." after a list
                    break
                after = lines[j + 1].strip() if j + 1 < len(lines) else ""
                if after.startswith("Wild Levels") or SPLIT_LEVELS.match(after) or after.startswith("Sacred Gold Wild Levels"):
                    break  # Bell Tower [ 7F, 8F, 9F ]: the next area starts with no blank line before it
                if HEADERS.match(after) and after.startswith(bl + " "):
                    # Sprout Tower 2F: a stray "Meridian" line just before "Meridian Sound:"
                    merged.append(f"Pokemon Locations.txt:{j + 1}: stray {bl!r} before '{after}' left out")
                    j += 1
                    continue
                body.append(bl)
                j += 1
            row = {"kind": kind, "method": METHOD[kind], "times": TIMES[time], "waterfall": star, "body": " ".join(body), "line": i + 1}
            if cur["rows"] and not cur["rows"][-1]["body"] and cur["rows"][-1]["kind"] == kind:
                prev = cur["rows"].pop()
                row["times"] = tuple(sorted(set(prev["times"] or ()) | set(row["times"] or ()), key=["morning", "day", "night"].index)) or None
                merged.append(f"Pokemon Locations.txt:{prev['line']}: '{lines[prev['line'] - 1].strip()}' has no list; "
                              f"read with the next one ({l})")
            cur["rows"].append(row)
            i = j
            continue
        if cur is not None and (l.startswith("*") or l.startswith("(") or l.endswith(".")):
            cur["notes"].append(l)
            i += 1
            continue
        if cur is not None and areas and re.fullmatch(r"[A-Z][a-z’']+ \(\d+%\)", l):
            # Mt. Silver [ 2F – Spiral Cave ]'s list wraps onto a line of its own after a page break
            raise SystemExit(f"Pokemon Locations.txt:{i + 1}: stray list line {l!r}")
        raise SystemExit(f"Pokemon Locations.txt:{i + 1}: cannot read {l!r}")
    for a in areas:
        for r in a["rows"]:
            if not r["body"]:
                raise SystemExit(f"Pokemon Locations.txt:{r['line']}: {a['name']}: empty list")
    return areas, merged


def rated(body, version, line):
    """'Pidgey (20%), Sentret (20%) ...' -> [(name, rate)] for one version."""
    out = []
    for part in for_version(body, version):
        m = re.fullmatch(r"(.+?) \((\d+)%\)", part)
        if not m:
            raise SystemExit(f"Pokemon Locations.txt:{line}: cannot read {part!r}")
        out.append((m.group(1), int(m.group(2))))
    return out


# --------------------------------------------------------------------------- Pokemon Changes.txt

STAT_NAMES = {"HP": "hp", "Attack": "atk", "Defense": "def", "Special Attack": "spa", "Special Defense": "spd", "Speed": "spe"}


def parse_pokemon_changes(text):
    """[{dex, name, form, line, fields: [(field, value, line)]}] in the doc's order."""
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.strip() == "Changes") + 2
    out, cur = [], None
    for i in range(start, len(lines)):
        l = lines[i].rstrip()
        if not l:
            continue
        m = re.fullmatch(r"#(\d{3}) (.+)", l)
        if m:
            name = m.group(2).strip()
            form = None
            fm = re.fullmatch(r"(Rotom|Wormadam) (Fan|Frost|Heat|Mow|Wash|Plant|Sandy|Trash)", name)
            if fm:
                name, form = fm.group(1), fm.group(2).lower()
            cur = {"dex": int(m.group(1)), "name": name, "form": form, "line": i + 1, "fields": []}
            out.append(cur)
            continue
        m = re.fullmatch(r"\+ ([A-Za-z ]+?): (.+)", l)
        if m and cur is not None:
            cur["fields"].append((m.group(1), m.group(2).strip(), i + 1))
            continue
        raise SystemExit(f"Pokemon Changes.txt:{i + 1}: cannot read {l!r}")
    return out


def level_up_changes(value, line):
    """'Sludge (17), Flame Wheel {25}, Gust [1], Crunch [{17}]' -> [(move name, level, op)].

    op is 'new' (), 'replace' {} (takes the place of the move learned at that level), 'shift' []
    (the move moves to that level) or 'shift_replace' [{}] (it moves there, in place of the move
    learned there: Poochyena's Crunch).
    """
    out = []
    for part in re.split(r",\s*", value):
        m = re.fullmatch(r"(.+?) (\(|\[\{|\{|\[)(\d+)(\)|\}\]|\}|\])", part.strip())
        if not m:
            raise SystemExit(f"Pokemon Changes.txt:{line}: cannot read level-up move {part!r}")
        out.append((m.group(1).strip(), int(m.group(3)), {"(": "new", "{": "replace", "[": "shift", "[{": "shift_replace"}[m.group(2)]))
    return out


def stat_changes(value, line):
    out = {}
    for name, v in re.findall(r"([A-Za-z ]+?) \((\d+)\)(?:,\s*|$)", value):
        name = name.strip()
        if name == "Total":
            continue
        if name not in STAT_NAMES:
            raise SystemExit(f"Pokemon Changes.txt:{line}: cannot read stat {name!r}")
        out[STAT_NAMES[name]] = int(v)
    if not out:
        raise SystemExit(f"Pokemon Changes.txt:{line}: cannot read stats {value!r}")
    return out


def tm_changes(value, line):
    """'Compatibility with TM65 (Shadow Claw) and HM07 (Waterfall).' -> [(item id, move name)]"""
    found = re.findall(r"(TM|HM)(\d\d) \(([^)]+)\)", value)
    if not value.startswith("Compatibility with") or not found:
        raise SystemExit(f"Pokemon Changes.txt:{line}: cannot read TM compatibility {value!r}")
    return [(f"{k.lower()}{n}", mv) for k, n, mv in found]


# --------------------------------------------------------------------------- Trainer Pokemon.txt

SUMMARY = re.compile(r"^(?P<label>\S.*?)\s{2,}(?P<party>\S.*\bLv\. \d+.*)$")
DETAIL = re.compile(r"^(?P<sp>.+?) ?\(Lv\. ?(?P<lv>\d+) ?\) @ (?P<item>.+?)\s+/\s+(?P<ability>.+?)\s+/\s+(?P<moves>.+?)\s*$")


def parse_trainers(text):
    """[{section, line, teams: [{label, flags, when, party: [(species, level)], line}], details: [{label, rows, line}]}].

    The "Rematches" lists (phone and Battle Marathon rematches) are left out, as for every other
    game. Labels keep their tags: '(!)' (more teams by phone) and '(MW)' (Mondays and Wednesdays).
    """
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.strip() == "Area Changes") + 2
    sections, cur, mode, i = [], None, "teams", start
    while i < len(lines):
        l = lines[i].rstrip()
        nxt = lines[i + 1].rstrip() if i + 1 < len(lines) else ""
        if not l:
            i += 1
            continue
        if nxt == "---":
            if l in ("Round 1", "Round 2"):  # "Pokemon League / --- / Round 1 / ---"
                if sections and sections[-1]["section"] == "Pokemon League" and not sections[-1]["teams"]:
                    sections.pop()
                l = f"Pokemon League ~ {l}"
            cur = {"section": l, "line": i + 1, "teams": [], "details": []}
            sections.append(cur)
            mode, i = "teams", i + 2
            continue
        if l == "Rematches" or l == "[Battle Marathon Only]":
            mode, i = "skip", i + 1
            continue
        m = SUMMARY.match(l)
        if m and not DETAIL.match(l):
            label, flags = _label(m.group("label"))
            if mode == "teams":  # the Fighting Dojo's leaders carry their rematch day and hours: kept, flagged
                party = []
                for part in m.group("party").split(", "):
                    pm = re.fullmatch(r"(.+?) Lv\. (\d+)", part.strip())
                    if not pm:
                        raise SystemExit(f"Trainer Pokemon.txt:{i + 1}: cannot read {part!r}")
                    party.append((pm.group(1), int(pm.group(2))))
                rematch = any(TIME_TAG.fullmatch(f) for f in flags)
                cur["teams"].append({"label": label, "flags": flags, "rematch": rematch, "party": party, "line": i + 1})
            i += 1
            continue
        if DETAIL.match(nxt):
            rows, j = [], i + 1
            while j < len(lines) and lines[j].strip():
                dm = DETAIL.match(lines[j].rstrip())
                if not dm:
                    raise SystemExit(f"Trainer Pokemon.txt:{j + 1}: cannot read {lines[j]!r}")
                rows.append({**dm.groupdict(), "line": j + 1})
                j += 1
            label = _label(l)[0]
            rm = re.match(r"\((R[12])\)\s*", label)
            home = cur
            if rm:  # "(R1)Elite Four Will": a League detail block, filed under its round
                label = label[rm.end():]
                home = next(s for s in sections if s["section"] == f"Pokemon League ~ Round {rm.group(1)[1]}")
            home["details"].append({"label": label, "rows": rows, "line": i + 1})
            i = j
            continue
        if mode == "skip" or l.startswith("("):
            i += 1
            continue
        raise SystemExit(f"Trainer Pokemon.txt:{i + 1}: cannot read {l!r}")
    return sections


TIME_TAG = re.compile(r"[A-Z][a-z]?\d+(?::\d+)?[ap]?[-–]\d+(?::\d+)?[ap]")


def _label(s):
    flags = set()
    s = s.strip()
    while True:
        m = re.search(r"\s*\((!|MW|[A-Z][a-z]?\d+(?::\d+)?[ap]?[-–]\d+(?::\d+)?[ap])\)$", s)
        if not m:
            break
        flags.add(m.group(1))
        s = s[:m.start()].strip()
    return s, flags


# --------------------------------------------------------------------------- Item Locations.txt

def parse_item_locations(text):
    """{section title: [(name, text, line)]}: the 'Name: what' lines of each section."""
    out, cur = OrderedDict(), None
    lines = text.split("\n")
    for i, l in enumerate(lines):
        l = l.strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if nxt == "---":
            cur = l
            out[cur] = []
            continue
        if not l or l == "---" or cur is None:
            continue
        m = re.fullmatch(r"(TM\d\d [^:]+|[A-Z][A-Za-z.’' -]+?): (.+)", l)
        if m and cur != "General Notes":
            out[cur].append((m.group(1), m.group(2), i + 1))
    return out


# --------------------------------------------------------------------------- the cross-check sources

def parse_nz_routes(text):
    """[(place, [species ids], line)], [(place, boss id, kind, name, line)] from a nuzlocke.app routes file."""
    places, bosses = [], []
    for i, l in enumerate(text.split("\n")):
        l = l.strip()
        if not l or l.startswith("#"):
            continue
        if l.startswith("--"):
            p = l[2:].split("|")
            bosses.append((p[0], p[1], p[2] if len(p) > 2 else "", p[3] if len(p) > 3 else "", i + 1))
        else:
            name, _, sp = l.partition("|")
            places.append((name, [s for s in sp.split(",") if s], i + 1))
    return places, bosses


def parse_nz_league(text):
    """{boss id: [(species, level, moves, ability, line)]} from a nuzlocke.app league file."""
    out, cur = OrderedDict(), None
    for i, l in enumerate(text.split("\n")):
        l = l.strip()
        if l.startswith("--"):
            cur = l[2:].split("|")[0]
            out[cur] = []
        elif l and cur and "|" in l and not l.startswith("#"):
            p = l.split("|")
            if len(p) > 1 and p[1].isdigit():
                out[cur].append((p[0], int(p[1]), [m for m in (p[2].split(",") if len(p) > 2 else []) if m],
                                 p[3] if len(p) > 3 else "", i + 1))
    return out


def parse_nz_patches(text):
    """{species: (stats {stat: value}, types or None, line)} from nuzlocke.app's patch file."""
    out, on = OrderedDict(), False
    order = ["hp", "atk", "def", "spa", "spd", "spe"]
    for i, l in enumerate(text.split("\n")):
        l = l.strip()
        if l.startswith("--"):
            on = l == "--pokemon"
            continue
        if not on or not l:
            continue
        p = l.split("|")
        stats = {order[j]: int(v) for j, v in enumerate(p[0].split(",")) if v}
        types = re.split(r"[,/]", p[2]) if len(p) > 2 and p[2] else None
        out[p[1]] = (stats, types, i + 1)
    return out


def read_wiki_moves(offline=True):
    """{move slug: page text}: the mirror's generated move pages."""
    repo = doc_repo(offline)
    return {p.rsplit("/", 1)[1][:-3]: repo.get(p).decode("utf-8") for p in repo.tree()
            if p.startswith(WIKI_MOVES + "/") and p.endswith(".md")}


def parse_wiki_move_changes(page):
    """{field: (old, new)} from a generated move page's 'ROM Changes' note."""
    note = page.split("ROM Changes\"", 1)
    if len(note) < 2:
        return {}
    body = note[1].split("\n\n- **", 1)[0].split("\n- **:", 1)[0]
    out = {}
    for field, old, new in re.findall(r"\*\*(\w+) Changes:\*\*\s*\n\s*- `([^`]*)` → `([^`]*)`", body):
        out[field.lower()] = (old, new)
    return out


def parse_wiki_level_up(page):
    """[(level, move slug)] from a generated Pokédex page's Level-Up table."""
    sect = page.split('=== ":material-arrow-up-bold: Level-Up"', 1)
    if len(sect) < 2:
        return None
    body = sect[1].split("===", 1)[0]
    return [(int(lv), slug) for lv, slug in re.findall(r"^\s*\| (\d+) \| \[[^\]]+\]\(\.\./\.\./pokedex/moves/([a-z0-9-]+)\.md\)", body, re.M)]


# --------------------------------------------------------------------------- fetch

def fetch():
    src = lock()
    repo = doc_repo(offline=False, verbose=True)
    for name in DOCS:
        data = repo.get(f"{DOC_DIR}/{name}")
        digest = hashlib.sha256(data).hexdigest()
        print(f"{name}: {'ok' if digest == src['files'].get(name) else f'MISMATCH ({digest})'}")
    nz = nz_repo(offline=False, verbose=True)
    for p in NZ_FILES:
        digest = hashlib.sha256(nz.get(p)).hexdigest()
        print(f"nuzlocke.data {p}: {'ok' if digest == src['nuzlocke_data_files'].get(p) else f'MISMATCH ({digest})'}")
    pages = [p for p in repo.tree() if (p.startswith(WIKI_DIR + "/") or p.startswith(WIKI_MOVES + "/")) and p.endswith(".md")]
    n = repo.get_many(pages)
    print(f"sgss-wiki Pokédex pages: {n} fetched ({len(pages)} in the tree)")


if __name__ == "__main__":
    if __package__ in (None, ""):
        import tgxdata.sgss as _s
        _s.fetch()
    else:
        fetch()
