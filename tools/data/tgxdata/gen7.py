"""Sun, Moon, Ultra Sun and Ultra Moon: the pinned sources build_gen7.py reads.

There is no decompilation of a 3DS game, so the data comes from several pinned sources, each
fetched once into ``<cache>/remote/`` and read offline after:

- **kwsch/PKHeX** (GPL-3.0 for its code; only its data files are read), pinned to a commit. Its
  resources are dumps of the games' own tables: the personal tables of Sun and Moon and of Ultra
  Sun and Ultra Moon (``personal_sm``, ``personal_uu``: stats, types, abilities, items, gender,
  egg groups, TM, type-tutor and Battle Point tutor compatibility, forms), their level-up and
  egg-move tables, Ultra Sun and Ultra Moon's evolution table, the wild slots of each version
  (species, form and levels per location, SOS slots apart; read as a cross-check), English names,
  and ``Encounters7SM.cs``/``Encounters7USUM.cs``: the gifts, static encounters, Island Scan
  Pokémon and in-game trades with their levels and locations.
- **Project Pokémon** research dumps of Ultra Sun and Ultra Moon (``projectpokemon.org/research/usum``):
  every trainer's party (``trainers.txt``: levels, moves, held items, IVs, natures) and the
  personal and learnset tables again, pinned by sha256.
- **SciresM's encounter-table dumps** of Ultra Sun and Ultra Moon (GitHub gists, pinned by
  revision and sha256): every wild table with its slot rates, day and night, and the seven SOS
  rows, the second source for Ultra Sun and Ultra Moon's wild tables.
- **Bulbapedia** (CC BY-NC-SA; facts only, with credit): each place's wild tables for both pairs
  (``{{Catch/entry7}}`` and ``{{Catch/entryusum}}`` rows: method, sub-area, levels, day and night
  rates and SOS allies), the Island Scan and Totem Pokémon pages, the TM locations, and the boss
  teams of Sun and Moon. Every page is pinned by revision id and sha256 in
  ``gen7_bulbapedia.lock.json``; the build reads only those revisions.
- **PokeAPI/api-data** (BSD-3), at the commit every builder pins: moves (``past_values`` rewound
  to Generation VII), ability and item text, the TM lists, and both version groups' learnsets,
  the second source for learnsets.
- **domtronn/nuzlocke.data** (no licence; facts with credit): nuzlocke.app's league files
  (``leagues/sm.txt``, ``leagues/usum.txt``), which name the boss battles, their order and nzsav
  ids and give Sun and Moon's boss teams, and its route lists, a further source for wild species.
- **PokeAPI/sprites** (pinned): front sprites (``sprites/pokemon/<id>.png``) and the Generation VII
  box icons (``versions/generation-vii/icons/<id>.png``).
- **pkmn/smogon** (MIT): the SM sets, ``data/sets/gen7.json``.

Standard library only.
"""

import hashlib
import json
import struct
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

if __package__:
    from .remote import CACHE, UA, PinnedRepo
    from .pokeapi import PokeAPI, tail_id
else:  # run as a script: python3 -I tools/data/tgxdata/gen7.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tgxdata.remote import CACHE, UA, PinnedRepo
    from tgxdata.pokeapi import PokeAPI, tail_id

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"
PAGES_LOCK = HERE.parent / "gen7_bulbapedia.lock.json"
VERSIONS = {"sun": "sun", "moon": "moon", "ultra_sun": "ultra-sun", "ultra_moon": "ultra-moon"}
VERSION_GROUPS = {"sun_moon": "sun-moon", "ultra_sun_ultra_moon": "ultra-sun-ultra-moon"}
NATIONAL = {"sun_moon": 802, "ultra_sun_ultra_moon": 807}
# The last item number in each pair (Fairy Memory, Roto Catch); PKHeX's list goes on into later games.
MAX_ITEM = {"sun_moon": 920, "ultra_sun_ultra_moon": 959}
MOVES = 728
ABILITIES = 233
BULBAPEDIA_API = "https://bulbapedia.bulbagarden.net/w/api.php"


def lock():
    return json.loads(LOCK.read_text())


def pin():
    return lock()["gen7"]


# ------------------------------------------------------------------ PKHeX

PKHEX_RES = "PKHeX.Core/Resources/"
PKHEX_FILES = [
    "byte/personal/personal_sm", "byte/personal/personal_uu",
    "byte/levelup/lvlmove_sm.pkl", "byte/levelup/lvlmove_uu.pkl",
    "byte/eggmove/eggmove_sm.pkl", "byte/eggmove/eggmove_uu.pkl",
    "byte/evolve/evos_uu.pkl",
    "legality/wild/Gen7/encounter_sn.pkl", "legality/wild/Gen7/encounter_mn.pkl",
    "legality/wild/Gen7/encounter_us.pkl", "legality/wild/Gen7/encounter_um.pkl",
    "text/other/en/text_Species_en.txt", "text/other/en/text_Moves_en.txt", "text/other/en/text_Abilities_en.txt",
    "text/other/en/text_Forms_en.txt", "text/items/text_Items_en.txt", "text/other/en/text_Natures_en.txt",
    "text/locations/gen7/text_sm_00000_en.txt",
    "legality/gen7/text_tradesm_en.txt", "legality/gen7/text_tradeusum_en.txt",
]
PKHEX_CODE = ["PKHeX.Core/Legality/Encounters/Data/Gen7/Encounters7SM.cs",
              "PKHeX.Core/Legality/Encounters/Data/Gen7/Encounters7USUM.cs",
              "PKHeX.Core/PersonalInfo/Info/PersonalInfo7.cs"]


def pkhex(offline=True):
    p = pin()["pkhex"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


class PKHeX:
    """Read access to the pinned PKHeX resources."""

    def __init__(self, offline=True):
        self.r = pkhex(offline)

    def res(self, path):
        return self.r.get(PKHEX_RES + path)

    def text(self, path):
        return self.r.read_text(path if path.startswith("PKHeX.Core/") else PKHEX_RES + path)

    def lines(self, path):
        """A PKHeX text resource: one string per index (a BOM on the first line is dropped)."""
        return self.text(path).lstrip("﻿").split("\n")

    @staticmethod
    def linker16(data):
        """A BinLinkerAccessor16 container: 2-byte magic, u16 count, then u16 offsets (count + 1)."""
        n = struct.unpack_from("<H", data, 2)[0]
        offs = struct.unpack_from(f"<{n + 1}H", data, 4)
        return [data[offs[i]:offs[i + 1]] for i in range(n)]

    @staticmethod
    def linker32(data):
        """A BinLinkerAccessor container: 2-byte magic, u16 count, then u32 offsets (count + 1)."""
        n = struct.unpack_from("<H", data, 2)[0]
        offs = struct.unpack_from(f"<{n + 1}I", data, 4)
        return [data[offs[i]:offs[i + 1]] for i in range(n)]

    def personal(self, vg):
        data = self.res("byte/personal/personal_" + {"sun_moon": "sm", "ultra_sun_ultra_moon": "uu"}[vg])
        return [data[i:i + 0x54] for i in range(0, len(data), 0x54)]

    def learnsets(self, vg):
        """Level-up moves per personal index: ``[[(level, move_num)]]``, in the game's order."""
        out = []
        for e in self.linker16(self.res("byte/levelup/lvlmove_" + {"sun_moon": "sm", "ultra_sun_ultra_moon": "uu"}[vg] + ".pkl")):
            n = len(e) // 3
            moves = struct.unpack_from(f"<{n}H", e, 0)
            out.append(list(zip(e[2 * n:3 * n], moves)))
        return out

    def egg_moves(self, vg):
        out = []
        for e in self.linker16(self.res("byte/eggmove/eggmove_" + {"sun_moon": "sm", "ultra_sun_ultra_moon": "uu"}[vg] + ".pkl")):
            out.append(list(struct.unpack_from(f"<{len(e) // 2}H", e, 0)))
        return out

    def evolutions(self):
        """Ultra Sun and Ultra Moon's evolution table per personal index: ``[(type, arg, species, form, level)]``."""
        out = []
        for e in self.linker16(self.res("byte/evolve/evos_uu.pkl")):
            out.append([(e[i], struct.unpack_from("<H", e, i + 2)[0], struct.unpack_from("<H", e, i + 4)[0], e[i + 6], e[i + 7])
                        for i in range(0, len(e), 8)])
        return out

    def wild(self, version):
        """The wild slots of a version: ``[(location, sos, [(species, form, min, max)])]``."""
        code = {"sun": "sn", "moon": "mn", "ultra_sun": "us", "ultra_moon": "um"}[version]
        out = []
        for e in self.linker32(self.res(f"legality/wild/Gen7/encounter_{code}.pkl")):
            loc, typ = struct.unpack_from("<HB", e, 0)
            slots = []
            for i in range(4, len(e), 4):
                sp, lo, hi = struct.unpack_from("<HBB", e, i)
                slots.append((sp & 0x3FF, sp >> 11, lo, hi))
            out.append((loc, typ == 1, slots))
        return out


# ------------------------------------------------------------------ pinned files (not in git)

class PinnedFiles:
    """Files fetched by URL and checked against the sha256 in the lock (Project Pokémon, gists)."""

    def __init__(self, offline=True):
        self.offline = offline
        self.root = CACHE / "files"
        self.pins = pin()["files"]

    def get(self, name):
        p = self.pins[name]
        f = self.root / f"{p['sha256'][:16]}-{name}"
        if not f.is_file():
            if self.offline:
                raise RuntimeError(f"{name} is not cached; run gen7.py with network")
            req = urllib.request.Request(p["url"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            got = hashlib.sha256(data).hexdigest()
            if got != p["sha256"]:
                raise SystemExit(f"{name}: sha256 {got} does not match the lock ({p['url']})")
            self.root.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
        data = f.read_bytes()
        if hashlib.sha256(data).hexdigest() != p["sha256"]:
            raise SystemExit(f"{name}: the cached copy does not match the lock")
        return data

    def text(self, name):
        return self.get(name).decode("utf-8").replace("\r\n", "\n")


# ------------------------------------------------------------------ Bulbapedia

class Bulbapedia:
    """Bulbapedia pages at pinned revisions: ``text(title)`` reads the wikitext the lock names.

    ``gen7_bulbapedia.lock.json`` maps each title to ``[revid, sha256]``. ``fetch(titles)``
    pins titles not yet in the lock to their current revision (50 a request, through the
    MediaWiki API), and caches every pinned revision under ``<cache>/remote/bulbapedia/``."""

    def __init__(self, offline=True, lock=PAGES_LOCK, fetcher="gen7.py"):
        self.offline = offline
        self.root = CACHE / "bulbapedia"
        self.lock_path, self.fetcher = lock, fetcher
        self.pins = json.loads(lock.read_text()) if lock.is_file() else {}
        self._last = 0.0

    def text(self, title):
        if title not in self.pins:
            raise KeyError(f"Bulbapedia page {title!r} is not pinned in {self.lock_path.name}; run {self.fetcher} with network")
        revid, sha = self.pins[title]
        f = self.root / f"{revid}.wiki"
        if not f.is_file():
            if self.offline:
                raise RuntimeError(f"Bulbapedia revision {revid} ({title}) is not cached; run {self.fetcher} with network")
            self._fetch_revids([revid])
        data = f.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise SystemExit(f"Bulbapedia {title} rev {revid}: sha256 does not match {self.lock_path.name}")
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
            batch = new[i:i + 50]
            d = self._get({"titles": "|".join(batch)})
            q = d["query"]
            norm = {x["to"]: x["from"] for x in q.get("normalized", [])}
            for p in q["pages"]:
                if p.get("missing"):
                    raise SystemExit(f"Bulbapedia has no page {p['title']!r}")
                title = norm.get(p["title"], p["title"])
                self.pins[title] = list(self._store(p))
        missing = [p for t, (p, _) in self.pins.items() if not (self.root / f"{p}.wiki").is_file()]
        self._fetch_revids(missing)
        self.lock_path.write_text("{\n" + ",\n".join(f"{json.dumps(t, ensure_ascii=False)}: {json.dumps(v)}"
                                                  for t, v in sorted(self.pins.items())) + "\n}\n")
        return len(new)


# ------------------------------------------------------------------ nuzlocke.data

NZ_FILES = ["leagues/sm.txt", "leagues/usum.txt", "routes/sun.txt", "routes/moon.txt", "routes/usun.txt", "routes/umoon.txt"]


def nzdata(offline=True):
    p = lock()["nuzlocke_data"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


def league(r, name):
    """nuzlocke.app's league file: ``[(id, name, [{species, level, moves, ability, item, nature}])]`` in file order."""
    out, cur = [], None
    for line in r.read_text(f"leagues/{name}.txt").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("--"):
            head = line[2:].split("|")
            cur = (head[0], head[1] if len(head) > 1 else head[0], [])
            out.append(cur)
            continue
        f = line.split("|") + [""] * 8
        cur[2].append({"species": f[0], "level": int(f[1]), "moves": [m for m in f[2].split(",") if m],
                       "ability": f[3] or None, "item": f[4] or None, "starter": f[5] or None, "nature": f[7] or None})
    return out


def route_list(r, name):
    """nuzlocke.app's route list: ``[(place, [species])]`` for the lines that list species."""
    out = []
    for line in r.read_text(f"routes/{name}.txt").splitlines():
        if line.startswith("--") or "|" not in line:
            continue
        place, species = line.split("|", 1)
        out.append((place.strip(), [s for s in species.strip().split(",") if s]))
    return out


# ------------------------------------------------------------------ PokeAPI, sprites, Smogon

def pokeapi(offline=True):
    return PokeAPI(lock()["pokeapi"]["commit"], offline=offline)


def sprites(offline=True):
    p = pin()["pokeapi_sprites"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


def sprite_paths(ids):
    out = []
    for i in ids:
        out += [f"sprites/pokemon/{i}.png", f"sprites/pokemon/versions/generation-vii/icons/{i}.png"]
    return out


def pokeapi_paths(api, form_ids):
    """Every PokeAPI file the build reads: moves, abilities, items, both version groups' learnsets."""
    paths = [api.path("item"), api.path("move"), api.path("pokemon")]
    paths += [api.path("pokemon", i) for i in list(range(1, 808)) + list(form_ids)]
    paths += [api.path("move", i) for i in range(1, MOVES + 1)]
    paths += [api.path("ability", i) for i in range(1, ABILITIES + 1)]
    return paths


def pokeapi_second_paths(api):
    """Files known only once the first ones are cached: machines and items."""
    paths = []
    for i in range(1, MOVES + 1):
        for m in api.repo.json(api.path("move", i)).get("machines", []):
            if m["version_group"]["name"] in VERSION_GROUPS.values():
                paths.append(api.path("machine", tail_id(m["machine"]["url"])))
    for r in api.repo.json(api.path("item"))["results"]:
        paths.append(api.path("item", tail_id(r["url"])))
    return paths


def smogon(offline=True):
    p = pin()["smogon_sets"]
    r = PinnedRepo("pkmn/smogon", p["commit"], offline=offline)
    data = r.get(p["path"])
    got = hashlib.sha256(data).hexdigest()
    if got != p["sha256"]:
        raise SystemExit(f"smogon gen7.json sha256 {got} does not match the lock")
    return json.loads(data)


def fetch(verbose=True):
    """Caches every file a build needs (resumable)."""
    from tgxdata import gen7_curated as C
    r = pkhex(offline=False)
    r.get_many([PKHEX_RES + p for p in PKHEX_FILES] + PKHEX_CODE, missing_ok=False)
    files = PinnedFiles(offline=False)
    for name in files.pins:
        files.get(name)
    nz = nzdata(offline=False)
    nz.get_many(NZ_FILES, missing_ok=False)
    bp = Bulbapedia(offline=False)
    n = bp.fetch(C.bulbapedia_pages())
    if verbose:
        print(f"Bulbapedia: {len(bp.pins)} pages pinned, {n} new", file=sys.stderr)
    api = PokeAPI(lock()["pokeapi"]["commit"], offline=False, verbose=verbose)
    api.repo.get_many(pokeapi_paths(api, C.POKEAPI_FORM_IDS))
    api.repo.get_many(pokeapi_second_paths(api))
    sp = sprites(offline=False)
    sp.get_many(sprite_paths(list(range(1, 808)) + list(C.POKEAPI_FORM_IDS)))
    smogon(offline=False)


if __name__ == "__main__":
    fetch()
