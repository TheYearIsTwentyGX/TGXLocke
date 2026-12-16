"""Blaze Black 2 and Volt White 2 Redux's documentation: the pinned text files, and parsers for each.

Drayano and AphexCubed ship Redux (v1.4.1, 2023-06-24, the latest documented release) as a patch for
Black 2 or White 2 with text documentation: Wild Area Changes, Trainer Changes, Pokemon Changes,
Move/Type/Evolution/Item/Trade Changes, Gift Pokemon and Legendary Locations. The hack has no
public source, so these files are the source. They are read from a mirror that reproduces them
verbatim, zhenga8533/bbvw2-redux-wiki (``data/documentation/``), pinned to a commit, each file's
sha256 in ``sources.lock.json`` (``bbvw2_redux``). The documents carry no licence: only facts are
extracted, with credit.

The second source is nuzlocke.app's hand-entered lists for the hack (domtronn/nuzlocke.data
``routes/blazevolt2.txt``, ``routes/blazevolt2_c.txt``, ``leagues/blazevolt2.txt``), at the commit
already pinned for the Gen 5 games, each file sha-checked here too.

Every parser is regular-expression based and fails loudly on a line it cannot read, so a doc
revision that changes a format stops the build instead of silently dropping data.

    python3 -I tools/data/tgxdata/redux.py   # once, with network: caches the docs and the PokeAPI files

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
DOCS = ["Wild Area Changes.txt", "Pokemon Changes.txt", "Trainer Changes.txt", "Move Changes.txt", "Type Changes.txt",
        "Evolution Changes.txt", "Item Changes.txt", "Trade Changes.txt", "Gift Pokemon.txt", "Legendary Locations.txt",
        "Important and General Information.txt", "Changelog.txt"]
NZ_FILES = ["routes/blazevolt2.txt", "routes/blazevolt2_c.txt", "leagues/blazevolt2.txt"]

# Move Changes.txt, "Move Replacements": every reference to the old move (learnsets, trainers, TMs) is now the new one.
MOVE_REPLACEMENTS = OrderedDict([
    ("sand_tomb", "accelerock"), ("horn_drill", "boomburst"), ("spike_cannon", "breaking_swipe"), ("slam", "brutal_swing"),
    ("luster_purge", "dazzling_gleam"), ("round", "disarming_voice"), ("sweet_kiss", "draining_kiss"),
    ("vice_grip", "dual_wingbeat"), ("bubble", "esper_wing"), ("razor_wind", "fire_lash"), ("constrict", "infestation"),
    ("rolling_kick", "headlong_rush"), ("mega_kick", "high_horsepower"), ("barrage", "lunge"), ("mist_ball", "moonblast"),
    ("sacred_fire", "mystical_fire"), ("sharpen", "nuzzle"), ("submission", "play_rough"), ("comet_punch", "power_up_punch"),
    ("egg_bomb", "psychic_fangs"), ("smelling_salt", "psyshield_bash"), ("thrash", "raging_fury"),
    ("metal_sound", "scorching_sands"), ("mega_punch", "smart_strike"), ("triple_kick", "triple_axel"),
    ("punishment", "wave_crash"),
])
# Item Changes.txt, "Modified Items": the replaced items.
ITEM_REPLACEMENTS = OrderedDict([("red_scarf", "ice_stone"), ("oval_stone", "link_cable"), ("god_stone", "old_sea_map")])


def lock():
    return json.loads(LOCK.read_text())["bbvw2_redux"]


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
    """{path: text} of nuzlocke.app's Redux lists, each sha-checked."""
    src, repo = lock(), nz_repo(offline)
    return {p: _checked(repo.get(p), src["nuzlocke_data_files"][p], p) for p in NZ_FILES}


# --------------------------------------------------------------------------- names

def key(s):
    """A spelling-proof key for names: 'Nidoran♀' -> 'nidoranf', "Farfetch'd" -> 'farfetchd'."""
    s = s.replace("♀", "f").replace("♂", "m")
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9]", "", s.lower())


class Names:
    """Maps the docs' spellings onto contract ids; unknown names are collected, not guessed."""

    MOVE_ALIASES = {"feintattack": "faint_attack", "highjumpkick": "hi_jump_kick", "smellingsalts": "smelling_salt",
                    "visegrip": "vice_grip", "ancientpower": "ancient_power", "doubleedge": "double_edge",
                    "mudslap": "mud_slap", "selfdestruct": "selfdestruct", "softboiled": "softboiled",
                    "uturn": "u_turn", "vcreate": "v_create", "willowisp": "will_o_wisp", "xscissor": "x_scissor",
                    "lockon": "lock_on", "poweruppunch": "power_up_punch", "dazzlinggleam": "dazzling_gleam",
                    "thunderpunch": "thunder_punch", "dynamicpunch": "dynamic_punch", "solarbeam": "solar_beam",
                    "solarbeam1": "solar_beam", "hijumpkick": "hi_jump_kick", "conversion2": "conversion_2"}
    ITEM_ALIASES = {"kingsrock": "kings_rock", "upgrade": "up_grade", "nevermeltice": "never_melt_ice",
                    "blackglasses": "black_glasses", "silkscarf": "silk_scarf", "twistedspoon": "twisted_spoon",
                    "brightpowder": "bright_powder", "expshare": "exp_share", "deepseatooth": "deep_sea_tooth",
                    "deepseascale": "deep_sea_scale", "parlyzheal": "paralyze_heal", "electirizer": "electirizer",
                    "thunderstone": "thunder_stone", "tinymushroom": "tiny_mushroom"}
    ABILITY_ALIASES = {"compoundeyes": "compound_eyes", "lightningrod": "lightning_rod"}
    SPECIES_ALIASES = {"nidoranm": "nidoran_m", "nidoranf": "nidoran_f", "mrmime": "mr_mime", "mimejr": "mime_jr",
                       "porygonz": "porygon_z", "hooh": "ho_oh"}

    def __init__(self, species, moves, items, abilities):
        self.species = self._index(species, self.SPECIES_ALIASES)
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
        for k, v in aliases.items():
            idx.setdefault(k, v)
        return idx

    def _get(self, kind, table, name, ctx):
        k = key(name)
        if k in table:
            return table[k]
        self.unknown.setdefault(f"{kind} {name!r}", ctx)
        return None

    def sp(self, name, ctx=""):
        """A species name, with the docs' form suffixes ('Basculin-Red Striped', 'Unown-H', 'Jellicent♂') dropped."""
        base, _ = split_form(name)
        return self._get("species", self.species, base, ctx)

    def mv(self, name, ctx=""):
        return self._get("move", self.moves, name, ctx)

    def it(self, name, ctx=""):
        return self._get("item", self.items, name, ctx)

    def ab(self, name, ctx=""):
        return self._get("ability", self.abilities, name, ctx)

    def check(self):
        if self.unknown:
            raise SystemExit("Redux docs: unknown names:\n" + "\n".join(f"  {k} ({v})" for k, v in self.unknown.items()))


FORM_NAMES = {"Porygon-Z", "Ho-Oh", "Ho-oh", "Mime Jr.", "Mr. Mime"}


def split_form(name):
    """'Unown-H' -> ('Unown', 'H'); 'Basculin-Blue Striped' -> ('Basculin', 'Blue Striped');
    'Jellicent♂' -> ('Jellicent', '♂'); 'Kyurem-White' -> ('Kyurem', 'White'). Nidoran keeps its sign."""
    name = name.strip().rstrip("*").strip()
    if name in FORM_NAMES:
        return name, None
    m = re.fullmatch(r"(Jellicent|Frillish)([♀♂])", name)
    if m:
        return m.group(1), m.group(2)
    if "-" in name:
        a, b = name.split("-", 1)
        return a.strip(), b.strip()
    return name, None


# --------------------------------------------------------------------------- Wild Area Changes.txt

ROW_ANY = re.compile(r"(?P<sp>\S[^%]*?)\s+Lv\. (?P<lo>\d+)(?:-(?P<hi>\d+))?\*?\s+(?P<rate>(?:[A-Za-z0-9]+ )?[^\s%]+)%")


def parse_wild(text):
    """{"areas": [{name, line, section, tables: [{terrain, kind, qual, line, rows: [(species, lo, hi, rate, line)]}]}],
        "grottoes": [{name, line, guaranteed: [text], common: [names], uncommon: [...], rare: [...]}]}

    ``section`` is "main" or "postgame". ``rate`` is the doc's text before '%': a number, 'BB2'/'VW2'
    (a version's static), or '--' (an event encounter).
    """
    lines = text.split("\n")
    areas, grottoes, section, cur, cols, bucket = [], [], None, None, [None, None], None
    pairs, solo = [], set()
    i = 0
    while i < len(lines):
        l = lines[i].rstrip()
        nxt = lines[i + 1].rstrip() if i + 1 < len(lines) else ""
        if l.startswith("=====") and nxt and not nxt.startswith("="):
            section = {"Main Story Changes": "main", "Postgame Location Changes": "postgame",
                       "Hidden Grotto Guide": "grotto"}.get(nxt, "other")
            i += 3
            continue
        if section in (None, "other"):
            i += 1
            continue
        m = re.fullmatch(r"~{5,6} (.+?) ~{5,6}", l)
        if m:
            if section == "grotto":
                cur = {"name": m.group(1), "line": i + 1, "guaranteed": [], "common": [], "uncommon": [], "rare": []}
                bucket = None
                grottoes.append(cur)
            else:
                cur = {"name": m.group(1), "line": i + 1, "section": section, "tables": []}
                areas.append(cur)
            cols = [None, None]
            i += 1
            continue
        if section == "grotto":
            gm = re.fullmatch(r"(Guaranteed|Common|Uncommon|Rare) Encounters:", l)
            if gm:
                bucket = gm.group(1).lower()
            elif l.strip().startswith("- ") and cur is not None:
                (cur[bucket] if bucket != "guaranteed" else cur["guaranteed"]).append(l.strip()[2:].strip())
            elif l.strip() and cur is not None and bucket is not None:
                raise SystemExit(f"Wild Area Changes.txt:{i + 1}: cannot read {l!r}")
            i += 1
            continue
        if not l.strip() or set(l.replace(" ", "")) == {"-"}:
            i += 1
            continue
        if set(nxt.replace(" ", "")) == {"-"}:  # a label line: the next line underlines it
            cells = [c.rstrip(":") for c in re.split(r"(?<=:)\s+|\s{2,}", l.strip())]
            # "Grass, Surface, Normal" (Dreamyard) lacks its colon; it reads the same
            lefty = not l[0].isspace()
            cols = [None, None]
            made = []
            for c, cell in zip((0, 1) if lefty else (1,), cells):
                parts = [x.strip() for x in cell.split(", ")]
                t = {"label": cell, "terrain": parts[0], "kind": parts[1] if len(parts) > 1 else "",
                     "qual": ", ".join(parts[2:]) or None, "line": i + 1, "rows": []}
                if t["terrain"] in ("Special Gifts", "Hidden Grottos"):
                    t["terrain"] = {"Special Gifts": "Special Event", "Hidden Grottos": "Hidden Grotto"}[t["terrain"]]
                if t["terrain"] in ("Special Event", "Hidden Grotto"):
                    t["qual"], t["kind"] = t["kind"] or None, ""
                cur["tables"].append(t)
                cols[c] = t
                made.append(t)
            if len(made) == 2:
                pairs.append(made)
            i += 2
            continue
        found = list(ROW_ANY.finditer(l))
        if not found and not ("Hidden Grotto" in l or "Search '" in l):
            raise SystemExit(f"Wild Area Changes.txt:{i + 1}: cannot read {l!r}")
        for rm in found:
            c = 0 if rm.start() == 0 else 1
            if cols[c] is None:
                raise SystemExit(f"Wild Area Changes.txt:{i + 1}: a row with no table: {rm.group(0)!r}")
            lo = int(rm.group("lo"))
            cols[c]["rows"].append((rm.group("sp").strip(), lo, int(rm.group("hi") or lo), rm.group("rate"), i + 1))
            if c == 0 and len(found) == 1:
                solo.add((id(cols[0]), i + 1))
        i += 1
    moved = _rebalance(pairs, solo)
    return {"areas": areas, "grottoes": grottoes, "moved": moved}


def _rebalance(pairs, solo):
    """A row alone on its line is read as the left column's, but where the left table then sums past 100% and the
    right one falls short by exactly that row's rate, the row is the right column's (Route 20's surfing Dragonair,
    Wild Area Changes.txt:118, which makes 105% and 95%). Returns [(line, species, to label)]."""
    moved = []
    for left, right in pairs:
        def total(t):
            return sum(int(r[3]) for r in t["rows"] if r[3].isdigit())
        excess, short = total(left) - 100, 100 - total(right)
        if excess <= 0 or excess != short:
            continue
        tail = []
        for r in reversed(left["rows"]):  # the trailing rows alone on their lines (Huntail and Gorebyss, :1433)
            if (id(left), r[4]) not in solo or not r[3].isdigit():
                break
            tail.insert(0, r)
            if sum(int(x[3]) for x in tail) == excess:
                for x in tail:
                    left["rows"].remove(x)
                    right["rows"].append(x)
                    moved.append((x[4], x[0], right["label"]))
                break
    return moved


# --------------------------------------------------------------------------- Pokemon Changes.txt

# Pokemon Changes.txt:21445 heads Kyurem "546 - Kyurem" (546 is Cottonee, listed in its place).
DEX_FIXES = {"Kyurem": 646}
STAT_KEYS = {"HP": "hp", "Atk": "atk", "Def": "def", "SAtk": "spa", "SDef": "spd", "Spd": "spe"}


def parse_pokemon_changes(text):
    """{dex: {"name", "line", "blocks": [(field, variant, forme, [lines], line)]}}.

    ``field`` is the block heading ("Ability", "Base Stats", "Level Up", ...), ``variant`` is
    "complete", "classic" or None (both), ``forme`` the "(... Forme)" qualifier or None.
    """
    lines = text.split("\n")
    out, cur = OrderedDict(), None
    i = next(i for i, l in enumerate(lines) if l.startswith("Specific Changes")) + 2
    while i < len(lines):
        l = lines[i].rstrip()
        m = re.fullmatch(r"(\d{3}) - (.+)", l)
        if m and lines[i - 1].startswith("====") and lines[i + 1].startswith("===="):
            cur = {"name": m.group(2), "line": i + 1, "blocks": []}
            dex = DEX_FIXES.get(m.group(2), int(m.group(1)))
            if dex in out:
                raise SystemExit(f"Pokemon Changes.txt:{i + 1}: #{dex} twice")
            out[dex] = cur
            i += 2
            continue
        # one heading lacks its colon ("Level Up", Pokemon Changes.txt:2123)
        hm = re.fullmatch(r"([A-Z][A-Za-z ]+?)(?: \(([A-Za-z /]+)\))?:", l) or re.fullmatch(r"(Level Up)()", l)
        if hm and cur is not None:
            # "Ability (Complete / Classic):" is both; "Base Stats (Complete / Regular Forme):" one variant of a forme
            quals = [q.strip() for q in (hm.group(2) or "").split("/") if q.strip()]
            modes = [q.lower() for q in quals if q in ("Complete", "Classic")]
            variant = modes[0] if len(modes) == 1 else None
            forme = next((q for q in quals if q.endswith("Forme")), None)
            body, j = [], i + 1
            while j < len(lines) and lines[j].strip():
                body.append(lines[j].rstrip())
                j += 1
            cur["blocks"].append((hm.group(1), variant, forme, body, i + 1))
            i = j
            continue
        if cur is not None and re.match(r"\d+ - ", l):
            # Walrein's level-up moves have no heading (Pokemon Changes.txt:12390)
            body, j = [], i
            while j < len(lines) and lines[j].strip():
                body.append(lines[j].rstrip())
                j += 1
            cur["blocks"].append(("Level Up", None, None, body, i + 1))
            i = j
            continue
        if cur is not None and l.startswith("No longer found carrying"):
            # Pokemon Changes.txt's notes on wild held items the hack removed (General Notes: "the Munchlax line no
            # longer carries Leftovers and Cubone no longer carries a Thick Club")
            cur["blocks"].append(("Held Item Removed", None, None, [l], i + 1))
            i += 1
            continue
        if l and not l.startswith("====") and cur is not None:
            raise SystemExit(f"Pokemon Changes.txt:{i + 1}: cannot read {l!r}")
        i += 1
    return out


def old_new(body, line):
    old = next((b for b in body if re.match(r"Old\s", b)), None)
    new = next((b for b in body if re.match(r"New\s", b)), None)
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
        m = re.fullmatch(r"(\d+) - (.+?)(?: \[\*\])?", b.strip())
        if not m:
            raise SystemExit(f"Pokemon Changes.txt:{line}: cannot read level-up move {b!r}")
        out.append((int(m.group(1)), m.group(2).strip()))
    return out


def compat_of(b, line):
    """'Now compatible with TM56, Weather Ball.' -> ("machine", "tm56", "Weather Ball")."""
    b = b.strip()
    if b == "Now compatible with all TMs and HMs.":
        return "all", None, None
    m = re.match(r"Now compatible with (TM|HM)(\d\d), (.+?)\.?(?: \[\*\])?$", b)  # one lacks its period (:1370)
    if m:
        return "machine", f"{m.group(1).lower()}{m.group(2)}", m.group(3)
    m = re.match(r"Now compatible with (.+?) from the Move Tutor\.$", b)
    if m:
        return "tutor", None, m.group(1)
    raise SystemExit(f"Pokemon Changes.txt:{line}: cannot read move compatibility {b!r}")


# --------------------------------------------------------------------------- Trainer Changes.txt

TRAINER_HEAD = re.compile(r"^(?P<mark>[●○])(?P<star>\*)?(?P<crown>[♕♛])?\s*(?P<label>.+?)(?: - .*?)?:?$")
MON = re.compile(r"^(?P<sp>\S.*?) \[(?P<ability>[^\]]+)\], lv\.\s*(?P<lv>\d+)(?: @(?P<item>[^:]+?))?:\s*(?P<moves>.*)$")
SHIFT = re.compile(r"Levels -(\d+) on Easy mode, \+(\d+) on Challenge mode\.")


def parse_trainers(text):
    """[{section, line, shift, trainers: [{label, head, line, sub, after, mandatory, boss, mode, battle, items,
    variants: [{starter, party: [{sp, ability, lv, item, moves, line}]}]}]}]

    ``mode`` is None (every mode), "normal" ("[Easy and Normal mode]") or "challenge"; ``shift`` the
    Challenge Mode level shift stated last before the trainer (0 where "levels are as stated"; a section can
    state several, as Nimbasa City does); ``sub`` the "~~~ X ~~~"
    sub-heading and ``after`` the "~~~ Cheren Defeated: ~~~" condition the trainer follows.
    """
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.strip() == "Trainer Changes" and lines[i - 1].startswith("===")) + 2
    sections, sec, tr, i = [], None, None, start
    sub = after = None
    while i < len(lines):
        l = lines[i].rstrip()
        nxt = lines[i + 1].rstrip() if i + 1 < len(lines) else ""
        if nxt == "+++" and l:
            sec = {"section": l, "line": i + 1, "shift": None, "trainers": []}
            sections.append(sec)
            sub = after = tr = None
            i += 2
            continue
        if sec is None or not l.strip():
            if not l.strip() and tr is not None and tr["variants"][-1]["party"]:
                tr = None  # a blank line ends a team; one before its first Pokémon is a remark's
            i += 1
            continue
        sm = SHIFT.search(l)
        if sm:
            sec["shift"] = int(sm.group(2))
            if sm.group(1) != sm.group(2):
                raise SystemExit(f"Trainer Changes.txt:{i + 1}: uneven level shift {l!r}")
            i += 1
            continue
        if "No level shift based on difficulty" in l:
            sec["shift"] = 0
            i += 1
            continue
        if re.fullmatch(r"~+", l) and i + 2 < len(lines) and re.fullmatch(r"~+", lines[i + 2].rstrip()):
            text_ = lines[i + 1].strip()
            if text_.endswith(":"):
                after = text_[:-1]
            else:
                sub = text_
            tr = None
            i += 3
            continue
        mm = re.fullmatch(r"~{3,} (.+?) ~{3,}", l)
        if mm:
            sub, tr = mm.group(1), None
            i += 1
            continue
        if l.startswith(("●", "○")):
            h = l.strip()
            mode = None
            if re.search(r"\[Easy and Normal [Mm]ode\]", h):
                mode = "normal"
            elif re.search(r"\[Challenge [Mm]ode\]", h):
                mode = "challenge"
            battle = next((b for b, t in (("double", "(2x)"), ("triple", "(3x)"), ("rotation", "(Rot)"), ("tag", "(Tag)")) if t in h), "single")
            items = re.search(r"\{(.+?)\}", h)
            label = re.sub(r"^[●○]\*?[♕♛]?\s*", "", h)
            label = re.split(r" - |\s*\(|\s*\{|\s*\[|:$", label)[0].strip().rstrip(":")
            by_version = None
            vm2 = re.search(r"\(B2\) (.+?) / \(W2\) (.+?):?$", h)
            if vm2:  # "○ (B2) Policeman Braven / (W2) Backpacker Clifford:" (Trainer Changes.txt:563)
                by_version = {"B": vm2.group(1).strip(), "W": vm2.group(2).strip()}
                label = by_version["B"]
            tr = {"label": label, "by_version": by_version, "shift": sec["shift"], "head": h, "line": i + 1, "sub": sub, "after": after, "mandatory": h.startswith("●"),
                  "boss": "♕" in h or "♛" in h, "cap": "♛" in h, "complete_only": h[1:2] == "*", "mode": mode,
                  "battle": battle, "items": items.group(1) if items else None, "variants": [{"starter": None, "party": []}]}
            sec["trainers"].append(tr)
            i += 1
            continue
        if tr is not None and re.fullmatch(r"Partner .+:", l.strip()):
            tr = None  # the player's partner in a tag battle (Nate or Rosa with Ingo and Emmet), not an opponent
            i += 1
            continue
        if tr is not None:
            vm = re.fullmatch(r"\(If you picked (\w+)\):", l.strip())
            if vm:
                if tr["variants"][-1]["party"] or tr["variants"][-1]["starter"]:
                    tr["variants"].append({"starter": None, "party": []})
                tr["variants"][-1]["starter"] = vm.group(1).lower()
                i += 1
                continue
            if l.strip() == "---":
                i += 1
                continue
            m = MON.match(l.strip())
            if m:
                moves = [x.strip() for x in m.group("moves").split(",") if x.strip()]
                tr["variants"][-1]["party"].append({"sp": m.group("sp"), "ability": m.group("ability"), "lv": int(m.group("lv")),
                                                    "item": (m.group("item") or "").strip() or None, "moves": moves, "line": i + 1})
                i += 1
                continue
        # free text: notes ("- Only accessible in Autumn.") or a stray line
        i += 1
    return sections


# --------------------------------------------------------------------------- the small docs

def parse_move_changes(text):
    """{"modifications": {move name: {field: (old, new)}}, "types": {move name: type}}"""
    body = text.split("With that out of the way", 1)[1].split("\n")
    mods, cur = OrderedDict(), None
    for l in body[1:]:
        l = l.rstrip()
        if not l or l.startswith("="):
            continue
        if l.startswith(" - "):
            m = re.fullmatch(r" - (?:(Power|Accuracy|PP|Priority|Type|Effect)\s+)?(.+?)(?: \[(?:!|L:A)\])?", l)
            if not m:
                raise SystemExit(f"Move Changes.txt: cannot read {l!r}")
            val = m.group(2)
            old, new = (val.split(" -> ", 1) + [None])[:2] if " -> " in val else (None, val)
            # Rock Smash's " - 50% Def -1 -> 100% Def -1" has no field name: it is the effect
            mods[cur][(m.group(1) or "Effect").lower()] = (old, new)
            continue
        if l.startswith(("- ", "*")) or " " not in l and l.endswith(":"):
            continue  # notes and footnotes
        cur = l.strip()
        mods[cur] = OrderedDict()
    mods = OrderedDict((k, v) for k, v in mods.items() if v)  # headings ("Legends: Arceus Moves") and unchanged entries
    types = {}
    sect = text.split("\nType Changes\n", 1)[1].split("Redux Move Modifications", 1)[0]
    for m in re.finditer(r"^(\S.*)\n - (\w+) -> (\w+)", sect, re.M):
        types[m.group(1).strip()] = m.group(3).lower()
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
    """[(dex, species name, kind, target, value, line)]; kind: level, item, friendship, move, party, gender_level, extra_level."""
    out, cur = [], None
    sect = text.split("\nEvolution Changes\n", 1)[1]
    base = text[:text.index(sect)].count("\n")
    for i, l in enumerate(sect.split("\n")):
        m = re.match(r"^(\d{3}) (.+?)\s{2,}(Now .+)$", l)
        if m:
            cur = (int(m.group(1)), m.group(2).strip())
            rule = m.group(3)
        elif l.strip().startswith("Now ") and cur:
            rule = l.strip()
        else:
            continue
        line = base + i + 1
        r = re.fullmatch(r"Now evolves into (.+?) at Level (\d+)\.", rule)
        if r:
            out.append((*cur, "level", r.group(1), int(r.group(2)), line))
            continue
        r = re.fullmatch(r"Now evolves into (.+?) at Level (\d+) in addition to its normal evolution method\.", rule)
        if r:
            out.append((*cur, "extra_level", r.group(1), int(r.group(2)), line))
            continue
        r = re.fullmatch(r"Now evolves into (.+?) at Level (\d+) if \w+ is (female|male)\.", rule)
        if r:
            out.append((*cur, "gender_level", r.group(1), (int(r.group(2)), r.group(3)), line))
            continue
        r = re.fullmatch(r"Now evolves into (.+?) via the use of an? (.+?)\.", rule)
        if r:
            out.append((*cur, "item", r.group(1), r.group(2), line))
            continue
        r = re.fullmatch(r"Now evolves into (.+?) by leveling up while at 220\+ friendship at any time of day\.", rule)
        if r:
            out.append((*cur, "friendship", r.group(1), None, line))
            continue
        r = re.fullmatch(r"Now evolves into (.+?) by leveling up while knowing the move (.+?)\.", rule)
        if r:
            out.append((*cur, "move", r.group(1), r.group(2), line))
            continue
        r = re.fullmatch(r"Now evolves into (.+?) by leveling up when an? (.+?) is in the party\.", rule)
        if r:
            out.append((*cur, "party", r.group(1), r.group(2), line))
            continue
        raise SystemExit(f"Evolution Changes.txt:{line}: cannot read {rule!r}")
    return out


def parse_tms(text):
    """[(tm item id, old move name, new move name or None, location, changed, line)] from 'Modified TMs + Locations'."""
    out = []
    for i, l in enumerate(text.split("\n")):
        m = re.match(r"^(TM|HM)(\d\d)\s{2,}(.+?)\s{2,}(.+?)\s*$", l)
        if m:
            mv, loc = m.group(3).strip(), m.group(4).strip()
            old, new = (mv.split(" -> ") + [None])[:2]
            changed = loc.endswith("*")
            out.append((f"{m.group(1).lower()}{m.group(2)}", old.strip(), new.strip() if new else None, loc.rstrip("* ").strip(),
                        changed, i + 1))
    return out


def parse_item_locations(text):
    """[(place heading, item name, quantity, hidden, line)] from 'Item Locations': the right side of 'Old -> New'."""
    sect = text.split("\nItem Locations\n", 1)[1].split("\nModified Marts\n", 1)[0]
    base = text[:text.index(sect)].count("\n")
    out, place = [], None
    for i, l in enumerate(sect.split("\n")):
        l = l.strip()
        m = re.fullmatch(r"~{3,} (.+?) ~{3,}", l)
        if m:
            place = m.group(1)
            continue
        if not l or place is None or l.startswith(("=", "Almost all", "- ", "(")):
            continue
        item = l.split(" -> ")[-1].strip()
        hidden = "(Hidden)" in item
        item = re.sub(r"\s*\((?:Hidden|[^)]*)\)\s*$", "", item).strip()
        q = re.fullmatch(r"(.+?) x(\d+)", item)
        qty = int(q.group(2)) if q else 1
        item = q.group(1) if q else item
        out.append((place, item, qty, hidden, base + i + 1))
    return out


# --------------------------------------------------------------------------- nuzlocke.app

def parse_nz_routes(text):
    """[(place, [species ids], line)] and [(place, boss id, kind, name, line)] from a routes file."""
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
    """{boss id: [(species, level, line)]} from a league file."""
    out, cur = OrderedDict(), None
    for i, l in enumerate(text.split("\n")):
        l = l.strip()
        if l.startswith("--"):
            cur = l[2:].split("|")[0]
            out[cur] = []
        elif l and cur and "|" in l:
            p = l.split("|")
            if p[1].isdigit():
                out[cur].append((p[0], int(p[1]), i + 1))
    return out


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
    pin = json.loads(LOCK.read_text())["pokeapi"]["commit"]
    api = PokeAPI(pin, verbose=True)
    api.repo.get_many([api.path(e) for e in ("pokemon", "move", "version-group", "item", "ability")])
    n = api.repo.get_many([api.path("pokemon", i) for i in range(1, 650)])
    n += api.repo.get_many([api.path("move", i) for i in sorted(api.index("move").values()) if i < 10000])
    n += api.repo.get_many([api.path("version-group", i) for i in api.index("version-group").values()])
    print(f"PokeAPI: {n} files fetched")


if __name__ == "__main__":
    if __package__ in (None, ""):
        import tgxdata.redux as _r
        _r.fetch()
    else:
        fetch()
