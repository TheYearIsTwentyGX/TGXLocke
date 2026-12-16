"""Run & Bun's sources: pinned reads, the synthesized source tree, and a parser per document.

Run & Bun (dekzeh, v1.07, the patch in the official documentation folder is dated 2023-04-23)
is closed source. What it publishes is enough to rebuild its data:

- **dekzeh/runandbundex**: the hack's own data headers (base stats, learnsets, evolutions, moves,
  ability text, wild tables), published by its author the day 1.07 shipped. They are
  pokeemerald-expansion files of the "legacy" layout, so they are dropped into the expansion
  release they were cut from (rh-hideout/pokeemerald-expansion 1.3.0, whose form tables and
  learnset pointers are byte-identical) and read by ``tgxdata/expansion.py`` like any other
  hack tree (``tree()``).
- **the official documentation** (a public Google Drive folder): ``Trainer Battles.txt`` (every
  trainer's exact set), ``Mechanic Changes.txt`` (the rules and the level caps), ``Learnset,
  Evolution Methods and Abilities.txt``, and the sheets ``Pokémon Locations``, ``Item
  Locations`` and ``Move Changes``. Text files are pinned by sha256. A sheet's xlsx export is
  not byte-stable, so a sheet is pinned by the sha256 of its cells (``sheet_digest``).
- **dekzeh/calc** (MIT), the hack's damage calculator, whose ``gen8.js`` holds every trainer
  set the author imported (with IVs, which the docs omit), and **SylmarDev/syl-rnb-calc**
  (MIT), its maintained fork: the second source for trainers.
- **domtronn/nuzlocke.data** ``emrunbun`` (nuzlocke.app): the route order, starters and boss ids.

Nothing here carries a licence beyond the calculators' MIT: facts are extracted with credit.
Every parser fails loudly on a line it cannot read.

    python3 -I tools/data/tgxdata/runbun.py          # once, with network: caches and checks everything
    python3 -I tools/data/tgxdata/runbun.py --pin    # print the hashes for sources.lock.json instead

Standard library only.
"""

import hashlib
import io
import json
import re
import shutil
import sys
import tarfile
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"
UA = "Mozilla/5.0 (compatible; tgxlocke-data-pipeline/1.0)"

if __package__ in (None, ""):
    sys.path.insert(0, str(HERE.parent))
    from tgxdata.remote import PinnedRepo  # noqa: E402
    from tgxdata.cachedir import CACHE  # noqa: E402
else:
    from .remote import PinnedRepo
    from .cachedir import CACHE
DOCS = CACHE / "run_and_bun"

# dekzeh/runandbundex path -> where the file sits in a pokeemerald-expansion 1.3.0 tree.
DEX_FILES = OrderedDict([
    ("abilities/abilities.h", "src/data/text/abilities.h"),
    ("locations/wild_encounters.json", "src/data/wild_encounters.json"),
    ("moves/battle_moves.h", "src/data/battle_moves.h"),
    ("moves/move_descriptions.h", "src/data/text/move_descriptions.h"),
    ("species/base_stats.h", "src/data/pokemon/base_stats.h"),
    ("species/egg_moves.h", "src/data/pokemon/egg_moves.h"),
    ("species/evolution.h", "src/data/pokemon/evolution.h"),
    ("species/form_species_tables.h", "src/data/pokemon/form_species_tables.h"),
    ("species/front_pic_table.h", "src/data/pokemon_graphics/front_pic_table.h"),
    ("species/level_up_learnset_pointers.h", "src/data/pokemon/level_up_learnset_pointers.h"),
    ("species/level_up_learnsets.h", "src/data/pokemon/level_up_learnsets.h"),
    ("species/pokemon.h", "src/data/graphics/pokemon.h"),
    ("species/species.h", "include/constants/species.h"),
    ("species/teachable_learnset_pointers.h", "src/data/pokemon/teachable_learnset_pointers.h"),
    ("species/teachable_learnsets.h", "src/data/pokemon/teachable_learnsets.h"),
])
# Constants the hack's files use under an older name than expansion 1.3.0 declares.
CONST_ALIASES = {"MOVE_VICE_GRIP": "MOVE_VISE_GRIP"}

DOC_TEXTS = ["Trainer Battles.txt", "Mechanic Changes.txt", "Learnset, Evolution Methods and Abilities.txt"]
DOC_SHEETS = ["Pokémon Locations", "Item Locations", "Move Changes"]


def lock():
    return json.loads(LOCK.read_text())["run_and_bun"]


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- xlsx (stdlib)

_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
       "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def read_xlsx(data):
    """{sheet name: [[cell text, ...], ...]}: every row with a value, cells as their displayed raw value."""
    z = zipfile.ZipFile(io.BytesIO(data))
    strings = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", _NS):
            strings.append("".join(t.text or "" for t in si.iter("{%s}t" % _NS["m"])))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = OrderedDict()
    for s in wb.find("m:sheets", _NS):
        target = rels[s.get("{%s}id" % _NS["r"])].lstrip("/")
        target = target if target.startswith("xl/") else "xl/" + target
        rows = []
        for row in ET.fromstring(z.read(target)).iter("{%s}row" % _NS["m"]):
            cells = {}
            for c in row.findall("m:c", _NS):
                t, v = c.get("t"), c.find("m:v", _NS)
                if t == "s":
                    val = strings[int(v.text)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter("{%s}t" % _NS["m"]))
                elif v is not None:
                    val = v.text
                else:
                    continue
                col = 0
                for ch in re.match(r"[A-Z]+", c.get("r")).group(0):
                    col = col * 26 + ord(ch) - 64
                cells[col - 1] = val
            if cells:
                rows.append([cells.get(i, "") for i in range(max(cells) + 1)])
        out[s.get("name")] = rows
    return out


def sheet_digest(sheets):
    """sha256 of a sheet's cells, independent of the xlsx container."""
    return _sha(json.dumps(sheets, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))


# --------------------------------------------------------------------------- fetch and read

def _check(name, digest, want, pin, found):
    found[name] = digest
    if not pin and digest != want:
        raise SystemExit(f"{name}: sha256 {digest} does not match sources.lock.json ({want})")


def fetch(pin=False):
    """Cache every source and check it against the lock. With pin, print the hashes instead."""
    src = lock()
    found = OrderedDict()
    dex = PinnedRepo(src["dex"]["repo"], src["dex"]["commit"])
    for path in DEX_FILES:
        _check(f"dex {path}", _sha(dex.get(path)), src["dex"]["files"].get(path), pin, found)
    for key in ("calc", "calc_fork", "nuzlocke"):
        s = src[key]
        repo = PinnedRepo(s["repo"], s["commit"])
        for path, want in s["files"].items():
            _check(f"{key} {path}", _sha(repo.get(path)), want, pin, found)
    sc = src["scaffold"]
    tar = CACHE / f"{sc['name']}.tar.gz"
    if not tar.exists():
        print(f"downloading {sc['tarball']}")
        tar.parent.mkdir(parents=True, exist_ok=True)
        tar.write_bytes(_get(sc["tarball"]))
    _check("scaffold", _sha(tar.read_bytes()), sc["sha256"], pin, found)
    dest = CACHE / "src" / sc["dir"]
    if not dest.exists():
        with tarfile.open(tar) as tf:
            tf.extractall(CACHE / "src", filter="data")
    docs = src["docs"]
    (DOCS / "docs").mkdir(parents=True, exist_ok=True)
    for name in DOC_TEXTS:
        f = DOCS / "docs" / name
        if not f.exists():
            print(f"downloading {name}")
            f.write_bytes(_get(f"https://drive.google.com/uc?export=download&id={docs['files'][name]['id']}"))
        _check(name, _sha(f.read_bytes()), docs["files"][name]["sha256"], pin, found)
    (DOCS / "sheets").mkdir(parents=True, exist_ok=True)
    for name in DOC_SHEETS:
        f = DOCS / "sheets" / f"{name}.json"
        if not f.exists():
            print(f"downloading {name}")
            cells = read_xlsx(_get(f"https://docs.google.com/spreadsheets/d/{docs['sheets'][name]['id']}/export?format=xlsx"))
            f.write_text(json.dumps(cells, ensure_ascii=False), encoding="utf-8")
        cells = json.loads(f.read_text(encoding="utf-8"))
        want = docs["sheets"][name]["cells_sha256"]
        if not pin and sheet_digest(cells) != want:
            f.unlink()  # a changed sheet is fetched again next time, and the build stops until the lock is updated
        _check(f"sheet {name}", sheet_digest(cells), want, pin, found)
    if pin:
        for k, v in found.items():
            print(f"{v}  {k}")
    return found


def docs():
    """{file name: text}, each verified against its pinned sha256."""
    src = lock()["docs"]["files"]
    out = {}
    for name in DOC_TEXTS:
        f = DOCS / "docs" / name
        if not f.exists():
            raise SystemExit(f"missing {f}; run python3 -I tools/data/tgxdata/runbun.py first")
        data = f.read_bytes()
        if _sha(data) != src[name]["sha256"]:
            raise SystemExit(f"{name}: sha256 does not match sources.lock.json")
        out[name] = data.decode("utf-8-sig").replace("\r\n", "\n")
    return out


def sheets():
    """{sheet file: {tab: rows}}, each verified against its pinned cell digest."""
    src = lock()["docs"]["sheets"]
    out = {}
    for name in DOC_SHEETS:
        f = DOCS / "sheets" / f"{name}.json"
        if not f.exists():
            raise SystemExit(f"missing {f}; run python3 -I tools/data/tgxdata/runbun.py first")
        cells = json.loads(f.read_text(encoding="utf-8"))
        if sheet_digest(cells) != src[name]["cells_sha256"]:
            raise SystemExit(f"sheet {name}: cells do not match sources.lock.json")
        out[name] = cells
    return out


def repo_text(key, path):
    s = lock()[key]
    data = PinnedRepo(s["repo"], s["commit"], offline=True).get(path)
    if _sha(data) != s["files"][path]:
        raise SystemExit(f"{key} {path}: sha256 does not match sources.lock.json")
    return data.decode("utf-8")


def tree():
    """The synthesized hack tree: expansion 1.3.0 with the hack's own data files in place. Built once."""
    src = lock()
    sc, dx = src["scaffold"], src["dex"]
    root = CACHE / "src" / f"run_and_bun-{dx['commit'][:12]}-{sc['commit'][:12]}"
    stamp = root / ".tgx-synthesized"
    if stamp.exists():
        return root
    base = CACHE / "src" / sc["dir"]
    if not base.exists():
        raise SystemExit(f"missing {base}; run python3 -I tools/data/tgxdata/runbun.py first")
    if root.exists():
        shutil.rmtree(root)
    shutil.copytree(base, root, symlinks=True)
    dex = PinnedRepo(dx["repo"], dx["commit"], offline=True)
    used = set()
    for path, dest in DEX_FILES.items():
        data = dex.get(path)
        if _sha(data) != dx["files"][path]:
            raise SystemExit(f"dex {path}: sha256 does not match sources.lock.json")
        (root / dest).write_bytes(data)
        used |= set(re.findall(rb"\b((?:MOVE|ABILITY|ITEM|SPECIES|EFFECT)_[A-Z0-9_]+)", data))
    declared = set()
    for h in (root / "include" / "constants").glob("*.h"):
        declared |= set(re.findall(rb"\b((?:MOVE|ABILITY|ITEM|SPECIES|EFFECT)_[A-Z0-9_]+)", h.read_bytes()))
    missing = sorted(x.decode() for x in used - declared)
    # The hack's move table names Legends: Arceus effects that 1.3.0 lacks: give each its own number
    # (the effect names are kept as data, the numbers are never shown).
    effects = [m for m in missing if m.startswith("EFFECT_")]
    with open(root / "include" / "constants" / "battle_move_effects.h", "a", encoding="utf-8") as f:
        f.write("\n// tgxlocke: effects the hack's battle_moves.h uses that expansion 1.3.0 lacks\n")
        for i, e in enumerate(effects):
            f.write(f"#define {e} {1000 + i}\n")
    with open(root / "include" / "constants" / "moves.h", "a", encoding="utf-8") as f:
        f.write("\n// tgxlocke: older spellings the hack's files use\n")
        for old, new in CONST_ALIASES.items():
            f.write(f"#ifndef {old}\n#define {old} {new}\n#endif\n")
    rest = [m for m in missing if not m.startswith("EFFECT_") and m not in CONST_ALIASES and not m.startswith("SPECIES_SPRITE")]
    if rest:
        raise SystemExit(f"run & bun: constants the hack's files use that expansion 1.3.0 does not declare: {rest}")
    # dekzeh's abilities.h drops Air Lock's name line; 1.3.0's text is used for it.
    abil = root / "src" / "data" / "text" / "abilities.h"
    text = abil.read_text(encoding="utf-8")
    if "[ABILITY_AIR_LOCK] = _(" not in text:
        text = text.replace("    [ABILITY_CLOUD_NINE] = _(\"Cloud Nine\"),", "    [ABILITY_CLOUD_NINE] = _(\"Cloud Nine\"),\n    [ABILITY_AIR_LOCK] = _(\"Air Lock\"),", 1)
        abil.write_text(text, encoding="utf-8")
    imperium = json.loads(LOCK.read_text())["emerald_imperium"]
    borrowed = _resolve_graphics(root, CACHE / "src" / imperium["dir"])
    stamp.write_text(json.dumps({"dex": dx["commit"], "scaffold": sc["commit"], "effects": effects, "graphics": borrowed}, indent=1))
    return root


def _graphic_candidates(rel):
    """Other spellings of a graphic path: expansion versions moved forms into subfolders."""
    d, f = rel.rsplit("/", 1)
    stem, ext = f.split(".", 1)
    out = [rel, f"{d}/normal/{f}"]
    if stem.endswith("f") and stem[:-1] in ("front", "normal", "shiny", "back"):
        out.append(f"{d}/f/{stem[:-1]}.{ext}")
    if "/hisuian" in d:
        out.append(f"{d.replace('/hisuian', '/hisui')}/{f}")
    if stem == "icon":
        out.append(f"{d.rsplit('/', 1)[0]}/{f}")  # a form with no icon of its own shows its species' icon
    return out


def _resolve_graphics(root, fallback):
    """Point every front pic, palette and icon the hack's graphics table names at a file that exists.

    The hack's table (dekzeh/runandbundex species/pokemon.h) names its own art. Paths that expansion 1.3.0
    lays out differently are rewritten to 1.3.0's file; art 1.3.0 lacks (the Legends: Arceus species) is
    copied from the pinned Emerald Imperium tree (a later pokeemerald-expansion), whose sprites the app
    already carries. Returns {path the table names: where the file came from}."""
    if not fallback.is_dir():  # tools/data/fetch.py caches it with the other decomp trees; this fetcher does not
        raise SystemExit(f"run & bun: {fallback.name} (the pinned Emerald Imperium tree, which holds the Legends: Arceus art "
                         f"expansion 1.3.0 lacks) is not cached; run tools/data/fetch.py")
    gfx = root / "src" / "data" / "graphics" / "pokemon.h"
    text = gfx.read_text(encoding="utf-8")
    borrowed = OrderedDict()
    for sym, rel in re.findall(r'(gMon(?:FrontPic|Palette|Icon)\w*)\[\]\s*=\s*INCBIN_U\d+\("([^"]+)"\)', text):
        m = re.match(r"(.*?)\.(4bpp|8bpp|gbapal)(\.lz)?$", rel)
        base, kind, lz = m.group(1), m.group(2), m.group(3) or ""
        ext = ".pal" if kind == "gbapal" else ".png"
        if (root / (base + ext)).exists():
            continue
        hit = next((c for c in _graphic_candidates(base + ext) if (root / c).exists()), None)
        if hit:
            text = text.replace(f'"{rel}"', f'"{hit[:-len(ext)]}.{kind}{lz}"', 1)
            borrowed[rel] = f"expansion 1.3.0: {hit}"
            continue
        hit = next((c for c in _graphic_candidates(base + ext) if (fallback / c).exists()), None)
        if not hit:
            raise SystemExit(f"run & bun: no art for {sym} ({rel}) in expansion 1.3.0 or {fallback.name}")
        (root / (base + ext)).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fallback / hit, root / (base + ext))
        borrowed[rel] = f"{fallback.name}: {hit}"
    gfx.write_text(text, encoding="utf-8")
    return borrowed


# --------------------------------------------------------------------------- names

def key(s):
    """A spelling-proof key: 'Farfetch’d' -> 'farfetchd', 'Nidoran♀' -> 'nidoranf', 'U-Turn' -> 'uturn'."""
    s = s.replace("♀", "f").replace("♂", "m").replace("’", "'")
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9]", "", s.lower())


FORM_WORDS = {"g": "galarian", "galar": "galarian", "a": "alolan", "alola": "alolan", "h": "hisuian", "hisui": "hisuian",
              "f": "female", "m": "male"}


class Names:
    """The docs' and the calc's spellings onto contract ids. Unknown names are collected, never guessed."""

    SPECIES_ALIASES = {"deerlinga": "deerling_autumn", "indeedeef": "indeedee_female", "meowsticf": "meowstic_female",
                       "basculegion": "basculegion", "basculegionmale": "basculegion", "lycanroc": "lycanroc",
                       "toxtricitylowkey": "toxtricity_low_key", "urshifu": "urshifu", "urshifusinglestrike": "urshifu",
                       "darmanitang": "darmanitan_galarian", "silvallyfire": "silvally_fire", "silvallygrass": "silvally_grass",
                       # the Pokémon Locations sheet's spellings
                       "deerlings": "deerling_summer", "deerlingw": "deerling_winter", "sawsbucka": "sawsbuck_autumn",
                       "sawsbucks": "sawsbuck_summer", "sawsbuckw": "sawsbuck_winter", "shelloseast": "shellos_east_sea",
                       "basculinbs": "basculin_blue_striped", "hakomoo": "hakamo_o", "rowlett": "rowlet", "cyndaquill": "cyndaquil",
                       **{f"{b}{c}": f"{b}_{c}_flower" for b in ("flabebe", "floette", "florges") for c in ("yellow", "orange", "blue", "white")}}
    MOVE_ALIASES = {"hijumpkick": "high_jump_kick",
                    "visegrip": "vise_grip", "vicegrip": "vise_grip", "kingsshield": "kings_shield"}
    ITEM_ALIASES = {"kingsrock": "kings_rock", "cameruptitte": "cameruptite", "nevermelt": "never_melt_ice",
                    "nevermeltice": "never_melt_ice", "brightpowder": "bright_powder", "silverpowder": "silver_powder"}
    ABILITY_ALIASES = {"asoneglastrier": "as_one_ice_rider", "asonespectrier": "as_one_shadow_rider"}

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
            idx.setdefault(key(r["name"]), r["id"])
        for r in records:
            idx[key(r["id"])] = r["id"]
        idx.update(aliases)
        return idx

    def _get(self, kind, table, name, ctx):
        k = key(name)
        if k in table:
            return table[k]
        self.unknown.setdefault(f"{kind} {name!r}", ctx)
        return None

    def sp(self, name, ctx=""):
        k = key(name)
        if k in self.species:
            return self.species[k]
        parts = re.split(r"[-_ ]+", name.strip())
        if len(parts) > 1:  # Zigzagoon-G, Growlithe-Hisui, Arcanine-Hisuian, Hakamo_O
            for cand in ("".join(parts[:-1]) + FORM_WORDS.get(parts[-1].lower(), parts[-1].lower()),
                         "".join(parts[:-1]) + FORM_WORDS.get(parts[-1].lower(), parts[-1].lower()).rstrip("n")):
                if key(cand) in self.species:
                    return self.species[key(cand)]
        return self._get("species", self.species, name, ctx)

    def mv(self, name, ctx=""):
        if key(name).startswith("hiddenpower"):
            return "hidden_power"
        return self._get("move", self.moves, name, ctx)

    def item(self, name, ctx=""):
        return self._get("item", self.items, name, ctx)

    def ability(self, name, ctx=""):
        return self._get("ability", self.abilities, name, ctx)

    def check(self):
        if self.unknown:
            raise SystemExit("run & bun: names the docs use that the data lacks:\n" + "\n".join(f"  {k} ({v})" for k, v in self.unknown.items()))


# --------------------------------------------------------------------------- Trainer Battles.txt

MON = re.compile(r"^(?P<sp>[^@\[]+?) Lv\.(?P<lv>\d+)(?: @(?P<item>[^:\[]+?)(?=:| \[))?(?::? (?P<moves>[^\[]+?))? "
                 r"\[(?P<nat>[^|\]]+)\|(?P<ab>[^\]]+)\]\s*$")
TITLE_FLAGS = re.compile(r"\s*\[(Boss|Double|Double Battle With [^\]]+)\]")


def parse_trainer_battles(text):
    """[{place, notes, battles: [{title, boss, double, partner, notes, line, mons: [...]}]}], in the doc's order."""
    lines = text.split("\n")
    sections, cur, battle, pending = [], None, None, []
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln == "------" and i + 2 < len(lines) and lines[i + 2].rstrip() == "------":
            cur = OrderedDict(place=lines[i + 1].strip(), line=i + 2, notes=[], battles=[])
            sections.append(cur)
            battle, pending = None, []
            i += 3
            continue
        if not ln:
            battle = None
        elif ln == "~":  # a tag battle: the partner trainer's Pokémon follow
            if battle is None or not battle["partner"]:
                raise SystemExit(f"Trainer Battles.txt:{i + 1}: '~' outside a battle with a partner")
            battle["split"] = len(battle["mons"])
        elif ln.startswith("- "):
            if cur is None:
                pass  # the file's preamble
            elif not cur["battles"] and battle is None:
                cur["notes"].append(ln[2:].strip())
            else:
                pending.append(ln[2:].strip())
        elif " Lv." in ln:
            m = MON.match(ln)
            if not m or battle is None:
                raise SystemExit(f"Trainer Battles.txt:{i + 1}: cannot read {ln!r}")
            battle["mons"].append(OrderedDict(
                species=m["sp"].strip(), level=int(m["lv"]), item=(m["item"] or "").strip() or None,
                moves=[x.strip() for x in (m["moves"] or "").split(",") if x.strip()],
                nature=m["nat"].strip(), ability=m["ab"].strip(), line=i + 1))
        else:
            if cur is None:
                raise SystemExit(f"Trainer Battles.txt:{i + 1}: a trainer before any place: {ln!r}")
            flags = TITLE_FLAGS.findall(ln)
            title = TITLE_FLAGS.sub("", ln).strip()
            partner = next((f[len("Double Battle With "):] for f in flags if f.startswith("Double Battle With ")), None)
            battle = OrderedDict(title=title, boss="Boss" in flags, double="Double" in flags or partner is not None,
                                 partner=partner, split=None, notes=pending, line=i + 1, mons=[])
            pending = []
            cur["battles"].append(battle)
        i += 1
    for s in sections:
        for b in s["battles"]:
            if not b["mons"]:
                raise SystemExit(f"Trainer Battles.txt:{b['line']}: {b['title']} has no Pokémon")
    return sections


# --------------------------------------------------------------------------- Mechanic Changes.txt

CAP = re.compile(r"^(?P<label>\S.*?)\s+lvl (?P<lvl>\d+)\s*$")


def parse_caps(text):
    """[(label, level)] from the "Level Cap" list, in story order."""
    body = text.split("Here is a list of all the bosses and their matching level caps:", 1)
    if len(body) != 2:
        raise SystemExit("Mechanic Changes.txt: the level cap list is missing")
    out = []
    for ln in body[1].replace("Champion Wallace\t\tlvl 99Pokemon", "Champion Wallace\t\tlvl 99\nPokemon").split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        m = CAP.match(ln)
        if not m:
            break
        out.append((re.sub(r"\s+", " ", m["label"]), int(m["lvl"])))
    if len(out) < 20:
        raise SystemExit(f"Mechanic Changes.txt: only {len(out)} level caps read")
    return out


# --------------------------------------------------------------------------- Learnset, Evolution Methods and Abilities.txt

def parse_learnset_doc(text):
    """{doc name: {level_up: [(lvl, move name)], abilities: [a1, a2, hidden], evolution: [lines]}}."""
    out = OrderedDict()
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l.rstrip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue
        rec = OrderedDict(level_up=[], abilities=[None, None, None], evolution=[], other=[])
        for ln in lines[1:]:
            m = re.match(r"^Lv\.\s*(\d+)\s+(.+)$", ln)
            a = re.match(r"^(Ability 1|Ability 2|Hidden Ability):\s*(.*)$", ln)
            if m:
                rec["level_up"].append((int(m.group(1)), m.group(2).strip()))
            elif a:
                v = a.group(2).strip()
                rec["abilities"][["Ability 1", "Ability 2", "Hidden Ability"].index(a.group(1))] = None if v in ("None", "") else v
            elif ln.startswith("Evolves") or ln.startswith("Evolution"):
                rec["evolution"].append(ln)
            else:
                rec["other"].append(ln)
        out[lines[0].strip()] = rec
    return out


# --------------------------------------------------------------------------- Pokémon Locations

METHOD_ROWS = {"Land": "land", "Fishing": "super_rod", "Surf": "surf", "Rock Smash": "rock_smash", "Underwater": "underwater"}


def _rate(s):
    s = s.strip()
    if s.endswith("%"):
        return float(s[:-1])
    return round(float(s) * 100, 3)


def parse_encounter_sheet(rows):
    """{column place: {method: [(rate, level text, species name)]}} from an encounter tab, plus 'other' notes."""
    head = rows[0]
    places = [(c, head[c].strip()) for c in range(len(head)) if c >= 2 and head[c].strip()]
    out = OrderedDict((p, OrderedDict()) for _, p in places)
    method = None
    for r in rows[2:]:
        if r and r[0].strip():
            method = METHOD_ROWS.get(r[0].strip(), r[0].strip().lower())
        if method is None:
            continue
        rate = r[1].strip() if len(r) > 1 else ""
        for c, p in places:
            lvl = r[c].strip() if c < len(r) else ""
            sp = r[c + 1].strip() if c + 1 < len(r) else ""
            if method == "other":
                if lvl or sp:
                    out[p].setdefault("other", []).append(" ".join(x for x in (lvl, sp) if x))
            elif sp:
                out[p].setdefault(method, []).append((_rate(rate), lvl, sp))
    return out


def parse_move_changes(rows):
    """[{move, bp, pp, accuracy, effect_chance, type}] (each "old > new" or None)."""
    out = []
    for r in rows[1:]:
        if not r or not r[0].strip():
            continue
        rec = OrderedDict(move=r[0].strip())
        for i, k in enumerate(("bp", "pp", "accuracy", "effect_chance", "type"), start=1):
            v = r[i].strip() if i < len(r) else ""
            rec[k] = None if v in ("", "None") else v
        out.append(rec)
    return out


# --------------------------------------------------------------------------- dekzeh's calc

def parse_setdex(text):
    """SETDEX_SS from a calc's gen8.js: {species: {trainer label: set}}."""
    m = re.search(r"var SETDEX_SS\s*=\s*", text)
    if not m:
        raise SystemExit("gen8.js: no SETDEX_SS")
    i, depth = m.end(), 0
    for j in range(i, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                break
    body = re.sub(r",\s*([}\]])", r"\1", text[i:j + 1])
    body = body.replace("\\'", "'")
    body = re.sub(r"(?<=[A-Za-z])\\s ", "'s ", body)  # dekzeh's export writes "King\s Rock", "Nature\s Madness"
    return json.loads(body)


CALC_STATS = {"hp": "hp", "at": "atk", "df": "def", "sa": "spa", "sd": "spd", "sp": "spe"}


def calc_mons(setdex):
    """[(trainer label, index, species, set)] sorted by the calc's index (its story order and send order)."""
    out = []
    for sp, sets in setdex.items():
        for label, s in sets.items():
            out.append((label, s["index"], sp, s))
    return sorted(out, key=lambda x: x[1])


def main():
    pin = "--pin" in sys.argv
    found = fetch(pin=pin)
    if not pin:
        tree()
        print(f"run & bun: {len(found)} sources cached and checked; tree at {tree()}")


if __name__ == "__main__":
    main()
