"""Brilliant Diamond and Shining Pearl: the pinned sources build_bdsp.py reads.

There is no decompilation of a Switch game and PokeAPI has no BDSP encounters, so the data comes from
dumps of the games' own tables, each pinned and fetched once into the source cache's ``remote/``, then read offline:

- **kwsch/PKHeX** (GPL-3.0 for its code; only its data resources are read, as facts), at the commit
  the Gen 7 builder pins: BDSP's personal table (stats, types, abilities, items, gender, egg groups,
  TM and type-tutor compatibility), level-up and egg-move tables, the evolution table, the wild slots
  of each version and of the Grand Underground (a cross-check of species and levels), English names,
  the location names, and ``Encounters8b.cs``: the gifts, statics, roamers and in-game trades.
- **Manu098vm/Sys-EncounterBot.NET** (AGPL-3.0 for its code; the two JSON resources are dumps of the
  games' ``FieldEncountTable_d`` and ``FieldEncountTable_p``, read as facts): every zone's wild table
  slot by slot (grass with its swarm, time-of-day and Poké Radar replacements, Surf, the three rods),
  the honey trees, the Trophy Garden and Great Marsh daily pools, the roamers' routes and the
  legendary encounters. Slot order gives the rates, as in Diamond and Pearl.
- **SteveCookTU/bdsp_ug_generator** (MIT): dumps of the Grand Underground's tables (``UgEncount_*``,
  ``UgRandMark``, ``UgSpecialPokemon``): which Pokémon each Hideaway can hold, in which version, and
  from which story stage.
- **TeamLumi/opendpr** (``Assets/Scripts/ZoneID.cs``): the games' zone codes (``D05R0101``), which
  name the zones the encounter tables use; the codes are Diamond and Pearl's map names.
- **Bulbapedia** (CC BY-NC-SA; facts only, with credit): each place's BDSP wild tables
  (``{{Catch/entrybdsp}}`` rows, the second source for species and rates), the Hideaway pages, item
  lists, the TM list and the boss parties (``{{Party|game=BDSP}}``), pinned by revision id and sha256
  in ``bdsp_bulbapedia.lock.json``.
- **PokeAPI/api-data** (BSD-3), at the commit every builder pins: move data (rewound to BDSP's version
  group), ability and item text, the BDSP TM list and learnsets (the second learnset source).
- **domtronn/nuzlocke.data** (no licence; facts with credit): ``leagues/bdsp.txt`` (boss order, nzsav
  ids and teams).
- **pkmn/smogon** (MIT): the BDSP OU sets, ``data/sets/gen8bdspou.json``.

Standard library only.
"""

import hashlib
import json
import re
import struct
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

if __package__:
    from .remote import CACHE, UA, PinnedRepo
    from .pokeapi import PokeAPI, tail_id
else:  # run as a script: python3 -I tools/data/tgxdata/bdsp.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tgxdata.remote import CACHE, UA, PinnedRepo
    from tgxdata.pokeapi import PokeAPI, tail_id

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"
PAGES_LOCK = HERE.parent / "bdsp_bulbapedia.lock.json"
VERSION_GROUP = "brilliant-diamond-shining-pearl"
VERSIONS = {"brilliant_diamond": "bd", "shining_pearl": "sp"}
NATIONAL = 493
MOVES = 826  # the highest move number in BDSP's tables (Generation VIII's last); the dummied-move flags pad past it
BULBAPEDIA_API = "https://bulbapedia.bulbagarden.net/w/api.php"
NZ_FILES = ["leagues/bdsp.txt"]


def lock():
    return json.loads(LOCK.read_text())


def pin():
    return lock()["bdsp"]


# ------------------------------------------------------------------ PKHeX

PKHEX_RES = "PKHeX.Core/Resources/"
PKHEX_FILES = [
    "byte/personal/personal_bdsp", "byte/levelup/lvlmove_bdsp.pkl", "byte/eggmove/eggmove_bdsp.pkl", "byte/evolve/evos_bs.pkl",
    "legality/wild/Gen8/encounter_bd.pkl", "legality/wild/Gen8/encounter_sp.pkl",
    "legality/wild/Gen8/encounter_bd_underground.pkl", "legality/wild/Gen8/encounter_sp_underground.pkl",
    "text/other/en/text_Species_en.txt", "text/other/en/text_Moves_en.txt", "text/other/en/text_Abilities_en.txt",
    "text/items/text_Items_en.txt", "text/other/en/text_Natures_en.txt", "text/locations/gen8b/text_bdsp_00000_en.txt",
    "legality/gen8/text_tradebdsp_en.txt",
]
PKHEX_CODE = ["PKHeX.Core/Legality/Encounters/Data/Gen8/Encounters8b.cs", "PKHeX.Core/PersonalInfo/Info/PersonalInfo8BDSP.cs",
              "PKHeX.Core/Items/ItemStorage8BDSP.cs", "PKHeX.Core/Moves/MoveInfo8b.cs"]
PERSONAL_SIZE = 0x44


class PKHeX:
    """Read access to the pinned PKHeX resources (BDSP's)."""

    def __init__(self, offline=True):
        p = pin()["pkhex"]
        self.r = PinnedRepo(p["repo"], p["commit"], offline=offline)

    def res(self, path):
        return self.r.get(PKHEX_RES + path)

    def text(self, path):
        return self.r.read_text(path if path.startswith("PKHeX.Core/") else PKHEX_RES + path)

    def lines(self, path):
        return self.text(path).lstrip("﻿").split("\n")

    @staticmethod
    def linker16(data):
        n = struct.unpack_from("<H", data, 2)[0]
        offs = struct.unpack_from(f"<{n + 1}H", data, 4)
        return [data[offs[i]:offs[i + 1]] for i in range(n)]

    @staticmethod
    def linker32(data):
        n = struct.unpack_from("<H", data, 2)[0]
        offs = struct.unpack_from(f"<{n + 1}I", data, 4)
        return [data[offs[i]:offs[i + 1]] for i in range(n)]

    def personal(self):
        data = self.res("byte/personal/personal_bdsp")
        return [data[i:i + PERSONAL_SIZE] for i in range(0, len(data), PERSONAL_SIZE)]

    def learnsets(self):
        """Level-up moves per personal index: ``[[(level, move_num)]]``, in the game's order."""
        out = []
        for e in self.linker16(self.res("byte/levelup/lvlmove_bdsp.pkl")):
            n = len(e) // 3
            moves = struct.unpack_from(f"<{n}H", e, 0)
            out.append(list(zip(e[2 * n:3 * n], moves)))
        return out

    def egg_moves(self):
        return [list(struct.unpack_from(f"<{len(e) // 2}H", e, 0)) for e in self.linker16(self.res("byte/eggmove/eggmove_bdsp.pkl"))]

    def evolutions(self):
        """Per personal index: ``[(type, arg, species, form, level)]`` (8-byte records)."""
        out = []
        for e in self.linker16(self.res("byte/evolve/evos_bs.pkl")):
            out.append([(e[i], struct.unpack_from("<H", e, i + 2)[0], struct.unpack_from("<H", e, i + 4)[0], e[i + 6], e[i + 7])
                        for i in range(0, len(e), 8)])
        return out

    def wild(self, version, underground=False):
        """A version's slots: ``[(location, slot type, [(species, form, min, max)])]``. Types: 1 grass, 2 surf, 3-5 the
        rods, 8 honey tree (``EncounterArea8b``)."""
        name = f"legality/wild/Gen8/encounter_{version}{'_underground' if underground else ''}.pkl"
        out = []
        for e in self.linker32(self.res(name)):
            loc, typ = struct.unpack_from("<HB", e, 0)
            slots = []
            for i in range(4, len(e), 4):
                sp, lo, hi = struct.unpack_from("<HBB", e, i)
                slots.append((sp & 0x3FF, sp >> 11, lo, hi))
            out.append((loc, typ, slots))
        return out


# ------------------------------------------------------------------ pinned GitHub files (sha-checked)

class Pinned:
    """Files of a pinned GitHub repository whose sha256 the lock also records (``bdsp.<key>.files``)."""

    def __init__(self, key, offline=True):
        p = pin()[key]
        self.key, self.files = key, p["files"]
        self.r = PinnedRepo(p["repo"], p["commit"], offline=offline)

    def get(self, path):
        data = self.r.get(path)
        want = self.files.get(path)
        if want is None:
            raise SystemExit(f"{self.key}: {path} is not pinned in sources.lock.json")
        got = hashlib.sha256(data).hexdigest()
        if got != want:
            raise SystemExit(f"{self.key}: {path} sha256 {got} does not match the lock")
        return data

    def json(self, path):
        return json.loads(self.get(path).decode("utf-8-sig"))

    def text(self, path):
        return self.get(path).decode("utf-8-sig").replace("\r\n", "\n")

    def fetch(self):
        for path in self.files:
            self.get(path)


def field_tables(offline=True):
    """``{version: FieldEncountTable}`` for ``bd`` and ``sp``."""
    f = Pinned("field_encount", offline)
    return {"bd": f.json(pin()["field_encount"]["paths"]["bd"]), "sp": f.json(pin()["field_encount"]["paths"]["sp"])}


def underground(offline=True):
    """The Grand Underground's tables: ``(rand_mark rows, {file name: rows}, special rows)``."""
    u = Pinned("underground", offline)
    marks = u.json("UgRandMark.json")["table"]
    tables = {}
    for path in u.files:
        if path.startswith("UgEncount_"):
            tables[path[:-5]] = u.json(path)["table"]
    special = u.json("UgSpecialPokemon.json")["Sheet1"]
    return marks, tables, special


def zone_codes(offline=True):
    """zone id → code (``D05R0101``), from the games' ``ZoneID`` enum."""
    import re
    z = Pinned("zone_ids", offline)
    src = z.text("Assets/Scripts/ZoneID.cs")
    return {int(n): code for code, n in re.findall(r"(\w+)\s*=\s*(-?\d+)\s*,", src)}


# ------------------------------------------------------------------ Bulbapedia

class Bulbapedia:
    """Bulbapedia pages at pinned revisions (``bdsp_bulbapedia.lock.json``: title → ``[revid, sha256]``).
    ``fetch(titles)`` pins titles not yet in the lock to their current revision, and caches every pinned
    revision under the source cache's ``remote/bulbapedia/``."""

    def __init__(self, offline=True):
        self.offline = offline
        self.root = CACHE / "bulbapedia"
        self.pins = json.loads(PAGES_LOCK.read_text()) if PAGES_LOCK.is_file() else {}
        self._last = 0.0

    def text(self, title):
        if title not in self.pins:
            raise KeyError(f"Bulbapedia page {title!r} is not pinned in {PAGES_LOCK.name}; run bdsp.py with network")
        revid, sha = self.pins[title]
        f = self.root / f"{revid}.wiki"
        if not f.is_file():
            if self.offline:
                raise RuntimeError(f"Bulbapedia revision {revid} ({title}) is not cached; run bdsp.py with network")
            self._fetch_revids([revid])
        data = f.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise SystemExit(f"Bulbapedia {title} rev {revid}: sha256 does not match {PAGES_LOCK.name}")
        return data.decode("utf-8")

    def _get(self, params):
        wait = self._last + 2.0 - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()
        url = BULBAPEDIA_API + "?" + urllib.parse.urlencode(dict(params, action="query", prop="revisions", rvprop="ids|content",
                                                                  rvslots="main", format="json", formatversion=2))
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())

    def _store(self, page):
        rev = page["revisions"][0]
        data = rev["slots"]["main"]["content"].encode("utf-8")
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / f"{rev['revid']}.wiki").write_bytes(data)
        return rev["revid"], hashlib.sha256(data).hexdigest()

    def _fetch_revids(self, revids):
        for i in range(0, len(revids), 50):
            d = self._get({"revids": "|".join(str(r) for r in revids[i:i + 50])})
            for p in d["query"]["pages"]:
                self._store(p)

    def fetch(self, titles):
        new = [t for t in dict.fromkeys(titles) if t not in self.pins]
        for i in range(0, len(new), 50):
            d = self._get({"titles": "|".join(new[i:i + 50])})
            q = d["query"]
            norm = {x["to"]: x["from"] for x in q.get("normalized", [])}
            for p in q["pages"]:
                if p.get("missing"):
                    raise SystemExit(f"Bulbapedia has no page {p['title']!r}")
                self.pins[norm.get(p["title"], p["title"])] = list(self._store(p))
        missing = [p for t, (p, _) in self.pins.items() if not (self.root / f"{p}.wiki").is_file()]
        self._fetch_revids(missing)
        PAGES_LOCK.write_text("{\n" + ",\n".join(f"{json.dumps(t, ensure_ascii=False)}: {json.dumps(v)}"
                                                  for t, v in sorted(self.pins.items())) + "\n}\n")
        return len(new)


# ------------------------------------------------------------------ nuzlocke.data, PokeAPI, Smogon

def nzdata(offline=True):
    p = lock()["nuzlocke_data"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


def nz_text(r, path):
    data = r.get(path)
    want = pin()["nuzlocke_data_files"][path]
    if hashlib.sha256(data).hexdigest() != want:
        raise SystemExit(f"nuzlocke.data {path}: sha256 does not match the lock")
    return data.decode("utf-8")


def usable_moves(pk):
    """Move numbers the games let a Pokémon use: PKHeX's ``MoveInfo8b.DummiedMoves`` bit flags mark the rest."""
    import re
    src = pk.text("PKHeX.Core/Moves/MoveInfo8b.cs")
    body = re.search(r"DummiedMoves\s*=>.*?\[(.*?)\]", src, re.S).group(1)
    flags = bytes(int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", body))
    return [m for m in range(1, MOVES + 1) if not flags[m >> 3] & (1 << (m & 7))]


def pokeapi(offline=True):
    return PokeAPI(lock()["pokeapi"]["commit"], offline=offline)


def smogon(offline=True):
    p = pin()["smogon_sets"]
    r = PinnedRepo("pkmn/smogon", p["commit"], offline=offline)
    data = r.get(p["path"])
    got = hashlib.sha256(data).hexdigest()
    if got != p["sha256"]:
        raise SystemExit(f"smogon {p['path']} sha256 {got} does not match the lock")
    return json.loads(data)


def pokeapi_paths(api, move_nums, ability_nums):
    paths = [api.path("item"), api.path("move"), api.path("pokemon"), api.path("ability"), api.path("version-group")]
    paths += [api.path("version-group", i) for i in range(1, 40)]
    paths += [api.path("pokemon", i) for i in range(1, NATIONAL + 1)]
    paths += [api.path("move", i) for i in sorted(move_nums)]
    paths += [api.path("ability", i) for i in sorted(ability_nums)]
    return paths


POUCHES = ["General", "Balls", "Battle", "Key", "Medicine", "Berry", "Treasure", "Machine"]


def bag_items(pk):
    """BDSP's items by bag pouch, from PKHeX's ``ItemStorage8BDSP`` (less its unreleased list): ``{item number: pouch}``."""
    src = pk.text("PKHeX.Core/Items/ItemStorage8BDSP.cs")

    def nums(name):
        body = re.search(r"\b" + name + r"\s*=>[^\[]*\[(.*?)\]", src, re.S).group(1)
        return [int(x) for x in re.findall(r"\d+", re.sub(r"//[^\n]*", "", body))]

    unreleased = set(nums("Unreleased"))
    out = {}
    for pouch in POUCHES:
        for n in nums(pouch):
            if n not in unreleased:
                out.setdefault(n, pouch)
    return out


def api_item_ids(api, pk):
    """BDSP item number → PokeAPI item id, matched by English name."""
    idx = {re.sub(r"[^a-z0-9]", "", k): v for k, v in api.index("item").items()}
    names = pk.lines("text/items/text_Items_en.txt")
    out = {}
    for n in bag_items(pk):
        k = re.sub(r"[^a-z0-9]", "", names[n].lower().replace("é", "e").replace("’", "").replace("'", ""))
        if k in idx:
            out[n] = idx[k]
    return out


def pokeapi_second_paths(api, move_nums, pk):
    """Files known only once the first ones are cached: BDSP's machines, and its items."""
    paths = []
    for i in sorted(move_nums):
        d = api.repo.json(api.path("move", i), missing_ok=True)
        for m in (d or {}).get("machines", []):
            if m["version_group"]["name"] == VERSION_GROUP:
                paths.append(api.path("machine", tail_id(m["machine"]["url"])))
    paths += [api.path("item", i) for i in sorted(set(api_item_ids(api, pk).values()))]
    return paths


def fetch(verbose=True):
    """Caches every file a build needs (resumable)."""
    from tgxdata import bdsp_curated as C
    pk = PKHeX(offline=False)
    pk.r.get_many([PKHEX_RES + p for p in PKHEX_FILES] + PKHEX_CODE, missing_ok=False)
    for key in ("field_encount", "underground", "zone_ids"):
        Pinned(key, offline=False).fetch()
    nz = nzdata(offline=False)
    nz.get_many(NZ_FILES, missing_ok=False)
    for f in NZ_FILES:
        nz_text(nz, f)
    bp = Bulbapedia(offline=False)
    n = bp.fetch(C.bulbapedia_pages())
    if verbose:
        print(f"Bulbapedia: {len(bp.pins)} pages pinned, {n} new", file=sys.stderr)
    # Every move the games let a Pokémon use and every ability up to the highest a species has, so PokeAPI is asked only for those.
    moves = set(usable_moves(pk))
    abilities = set()
    for p in pk.personal()[1:NATIONAL + 1]:
        abilities |= {struct.unpack_from("<H", p, o)[0] for o in (0x18, 0x1A, 0x1C)}
    abilities = set(range(1, max(abilities) + 1))
    api = PokeAPI(lock()["pokeapi"]["commit"], offline=False, verbose=verbose)
    api.repo.get_many(pokeapi_paths(api, moves, abilities))
    api.repo.get_many(pokeapi_second_paths(api, moves, pk))
    smogon(offline=False)


if __name__ == "__main__":
    fetch()
