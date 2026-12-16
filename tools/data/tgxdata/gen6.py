"""X, Y, Omega Ruby and Alpha Sapphire: the pinned sources build_gen6.py reads.

There is no decompilation of a 3DS game, so the data comes from several pinned sources, each
fetched once into ``<cache>/remote/`` (rate-limited by ``remote.PinnedRepo``) and read offline after:

- **PokeAPI/api-data** (BSD-3), at the commit every other builder pins: species and their Gen 6
  stats, types and abilities (``past_*`` rewound to Generation VI), species records, evolution
  chains, moves (``past_values`` rewound), abilities, items, the TM and HM lists and learnsets of
  both version groups, and the wild tables of Kalos (complete for X and Y) and Hoenn (Omega Ruby
  and Alpha Sapphire: hordes everywhere, but land, water and rod tables for a few routes only).
- **Bulbapedia** (CC BY-NC-SA; facts only, with credit): each place's Generation VI wild
  table (``{{catch/entry6}}`` and ``{{catch/entryoras}}`` rows), and each boss's party
  (``{{Party}}`` and ``{{Pokémon}}`` templates). Every page is pinned by revision id and sha256
  in ``gen6_bulbapedia.lock.json``; the build reads only those revisions.
- **domtronn/nuzlocke.data** (no licence; facts with credit): nuzlocke.app's league files
  (``leagues/xy.txt``, ``leagues/oras.txt``), which name the boss battles, their order and
  nzsav ids, and its route lists, a third source for wild species.
- **PokeAPI/sprites** (pinned): the front sprites and Gen 7 box icons of the 72 species new in
  Generation VI, drawn in the Black and White style; species 1-649 reuse ``shared/gen5``'s.
- **pkmn/smogon** (MIT): the XY and ORAS sets, ``data/sets/gen6.json``.

Standard library only.
"""

import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

if __package__:
    from .remote import CACHE, UA, PinnedRepo
    from .pokeapi import PokeAPI, tail_id
else:  # run as a script: python3 -I tools/data/tgxdata/gen6.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tgxdata.remote import CACHE, UA, PinnedRepo
    from tgxdata.pokeapi import PokeAPI, tail_id

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"
PAGES_LOCK = HERE.parent / "gen6_bulbapedia.lock.json"
VERSIONS = {"x": "x", "y": "y", "omega_ruby": "omega-ruby", "alpha_sapphire": "alpha-sapphire"}
VERSION_GROUPS = {"x_y": "x-y", "omega_ruby_alpha_sapphire": "omega-ruby-alpha-sapphire"}
REGIONS = {"x_y": 6, "omega_ruby_alpha_sapphire": 3}
NATIONAL = 721
MOVES = 621
ABILITIES = 191
ITEM_MAX = 840
ITEM_EXTRA = {2279}  # roseli-berry
BULBAPEDIA_API = "https://bulbapedia.bulbagarden.net/w/api.php"


def lock():
    return json.loads(LOCK.read_text())


def pin():
    return lock()["gen6"]


def pokeapi(offline=True):
    return PokeAPI(lock()["pokeapi"]["commit"], offline=offline)


def nzdata(offline=True):
    p = lock()["nuzlocke_data"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


def sprites(offline=True):
    p = pin()["pokeapi_sprites"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


# ------------------------------------------------------------------ nuzlocke.data

NZ_FILES = ["leagues/xy.txt", "leagues/oras.txt", "routes/x.txt", "routes/y.txt", "routes/or.txt", "routes/as.txt"]


def league(r, name):
    """nuzlocke.app's league file: ``[(id, name, [{species, level, moves, ability, item, starter}])]`` in file order."""
    out, cur = [], None
    for line in r.read_text(f"leagues/{name}.txt").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("--"):
            head = line[2:].split("|")
            cur = (head[0], head[1], [])
            out.append(cur)
            continue
        f = line.split("|") + [""] * 6
        cur[2].append({"species": f[0], "level": int(f[1]), "moves": [m for m in f[2].split(",") if m],
                       "ability": f[3] or None, "item": f[4] or None, "starter": f[5] or None})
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


# ------------------------------------------------------------------ Bulbapedia

class Bulbapedia:
    """Bulbapedia pages at pinned revisions: ``text(title)`` reads the wikitext the lock names.

    ``gen6_bulbapedia.lock.json`` maps each title to ``[revid, sha256]``. ``fetch(titles)``
    pins titles not yet in the lock to their current revision (50 a request, through the
    MediaWiki API), and caches every pinned revision under ``<cache>/remote/bulbapedia/``."""

    def __init__(self, offline=True):
        self.offline = offline
        self.root = CACHE / "bulbapedia"
        self.pins = json.loads(PAGES_LOCK.read_text()) if PAGES_LOCK.is_file() else {}
        self._last = 0.0

    def text(self, title):
        if title not in self.pins:
            raise KeyError(f"Bulbapedia page {title!r} is not pinned in {PAGES_LOCK.name}; run gen6.py with network")
        revid, sha = self.pins[title]
        f = self.root / f"{revid}.wiki"
        if not f.is_file():
            if self.offline:
                raise RuntimeError(f"Bulbapedia revision {revid} ({title}) is not cached; run gen6.py with network")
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
            batch = new[i:i + 50]
            d = self._get({"titles": "|".join(batch), "redirects": 1})
            q = d["query"]
            back = {x["to"]: x["from"] for x in q.get("redirects", [])}
            norm = {x["to"]: x["from"] for x in q.get("normalized", [])}
            for p in q["pages"]:
                if p.get("missing"):
                    raise SystemExit(f"Bulbapedia has no page {p['title']!r}")
                title = p["title"]
                title = back.get(title, title)
                title = norm.get(title, title)
                self.pins[title] = list(self._store(p))
        missing = [p for t, (p, _) in self.pins.items() if not (self.root / f"{p}.wiki").is_file()]
        self._fetch_revids(missing)
        PAGES_LOCK.write_text("{\n" + ",\n".join(f"{json.dumps(t, ensure_ascii=False)}: {json.dumps(v)}" for t, v in sorted(self.pins.items())) + "\n}\n")
        return len(new)


# ------------------------------------------------------------------ PokeAPI

def pokeapi_paths(api):
    """Every PokeAPI file the build reads, in two passes (the second needs the first cached)."""
    first = [api.path("item"), api.path("version-group"), api.path("move"), api.path("pokemon")]
    for reg in REGIONS.values():
        first.append(api.path("region", reg))
    first += [api.path("pokemon", i) for i in range(1, NATIONAL + 1)]
    first += [api.path("pokemon-species", i) for i in range(1, NATIONAL + 1)]
    first += [api.path("move", i) for i in range(1, MOVES + 1)]
    first += [api.path("ability", i) for i in range(1, ABILITIES + 1)]
    return first


def pokeapi_second_paths(api):
    paths = [api.path("version-group", i) for i in api.index("version-group").values()]
    for reg in REGIONS.values():
        for loc in api.repo.json(api.path("region", reg))["locations"]:
            paths.append(api.path("location", tail_id(loc["url"])))
    chains = set()
    for i in range(1, NATIONAL + 1):
        chains.add(tail_id(api.repo.json(api.path("pokemon-species", i))["evolution_chain"]["url"]))
    paths += [api.path("evolution-chain", c) for c in sorted(chains)]
    for i in range(1, MOVES + 1):
        for m in api.repo.json(api.path("move", i)).get("machines", []):
            if m["version_group"]["name"] in VERSION_GROUPS.values():
                paths.append(api.path("machine", tail_id(m["machine"]["url"])))
    # Items through Generation VI have PokeAPI ids up to 840 (Roseli Berry was added later).
    paths += [api.path("item", i) for i in sorted(set(api.index("item").values())) if i <= ITEM_MAX or i in ITEM_EXTRA]
    return paths


def pokeapi_third_paths(api):
    paths = []
    for reg in REGIONS.values():
        for loc in api.repo.json(api.path("region", reg))["locations"]:
            for a in api.repo.json(api.path("location", tail_id(loc["url"])))["areas"]:
                paths.append(api.path("location-area", tail_id(a["url"])))
    return paths


# ------------------------------------------------------------------ sprites, Smogon

def sprite_paths():
    out = []
    for n in range(650, NATIONAL + 1):
        out += [f"sprites/pokemon/{n}.png", f"sprites/pokemon/versions/generation-vii/icons/{n}.png"]
    return out


def smogon(offline=True):
    p = pin()["smogon_sets"]
    r = PinnedRepo("pkmn/smogon", p["commit"], offline=offline)
    data = r.get(p["path"])
    got = hashlib.sha256(data).hexdigest()
    if got != p["sha256"]:
        raise SystemExit(f"smogon gen6.json sha256 {got} does not match the lock")
    return json.loads(data)


def fetch(verbose=True):
    """Caches every file a build needs (about 5,000 small files; resumable)."""
    z = nzdata(offline=False)
    z.get_many(NZ_FILES, missing_ok=False)
    api = PokeAPI(lock()["pokeapi"]["commit"], offline=False, verbose=verbose)
    for step in (pokeapi_paths, pokeapi_second_paths, pokeapi_third_paths):
        paths = step(api)
        n = api.repo.get_many(paths)
        if verbose:
            print(f"PokeAPI {step.__name__}: {len(paths)} files, {n} fetched", file=sys.stderr)
    s = sprites(offline=False)
    s.get_many(sprite_paths(), missing_ok=False)
    smogon(offline=False)
    from . import gen6_curated as C
    b = Bulbapedia(offline=False)
    n = b.fetch(C.bulbapedia_titles())
    if verbose:
        print(f"Bulbapedia: {len(b.pins)} pages pinned, {n} new", file=sys.stderr)


if __name__ == "__main__":
    if not __package__:
        import tgxdata.gen6 as _g
        _g.fetch()
    else:
        fetch()
