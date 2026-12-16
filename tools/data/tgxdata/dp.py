"""Diamond and Pearl: the pinned sources build_dp.py reads.

Diamond and Pearl have no usable decompilation (pret/pokediamond keeps its data in binary NARCs), so
the data comes from pinned public sources, each fetched once into ``<cache>/remote/`` and read offline
after. Everything the games share with Platinum (species stats and types, move text, abilities,
natures, the 1,160-item catalogue's names, sprites, the map's areas and their ids) is read from the
*built* Platinum data (``data/games/platinum``), which ``build_platinum.py`` writes from pokeplatinum.
What differs is read here:

- **PokeAPI/api-data** (BSD-3), at the commit every other builder pins: the wild tables of Sinnoh's
  location areas for the ``diamond`` and ``pearl`` versions (with time, swarm, Poke Radar and GBA-slot
  conditions), the ``diamond-pearl`` learnsets, the TM and HM list, the moves' ``past_values``, and each
  species' held items per version.
- **Bulbapedia** (CC BY-NC-SA; facts only, with credit): every place's item list (``{{Itemlist}}`` rows
  that carry a ``D=``/``P=``/``Pt=`` flag per version), its Generation IV wild tables (``{{catch/entry4}}``
  rows, a second source for the wild species), and each boss's Diamond and Pearl party (``{{Party}}``).
  Every page is pinned by revision id and sha256 in ``dp_bulbapedia.lock.json``.
- **domtronn/nuzlocke.data** (no licence; facts with credit): nuzlocke.app's ``leagues/dp.txt`` (boss
  battles, order, and teams with moves, ability and item) and ``routes/dp.txt``.
- **pokemondb.net** ``/moves/4``: the second learnset source (``validate.py``'s cross-check, not read here).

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
else:  # run as a script: python3 -I tools/data/tgxdata/dp.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tgxdata.remote import CACHE, UA, PinnedRepo
    from tgxdata.pokeapi import PokeAPI, tail_id

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"
PAGES_LOCK = HERE.parent / "dp_bulbapedia.lock.json"
VERSION_GROUP = "diamond-pearl"
VERSIONS = {"diamond": "diamond", "pearl": "pearl"}
REGION = 4  # PokeAPI's Sinnoh
NATIONAL = 493
MOVES = 467
ABILITIES = 123
BULBAPEDIA_API = "https://bulbapedia.bulbagarden.net/w/api.php"
NZ_FILES = ["leagues/dp.txt", "routes/dp.txt"]


def lock():
    return json.loads(LOCK.read_text())


def pokeapi(offline=True):
    return PokeAPI(lock()["pokeapi"]["commit"], offline=offline)


def nzdata(offline=True):
    p = lock()["nuzlocke_data"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


# ------------------------------------------------------------------ nuzlocke.data

def league(r, name="dp"):
    """nuzlocke.app's league file: ``[(id, name, [{species, level, moves, ability, item, starter}])]`` in file order.

    ``starter`` is the player's starter *type* this team answers (``grass``, ``fire``, ``water``), or None."""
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


def route_list(r, name="dp"):
    """nuzlocke.app's route list in order: ``[(place, [species])]``, with boss markers as ``("--Place", [id])``."""
    out = []
    for line in r.read_text(f"routes/{name}.txt").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("--"):
            f = line[2:].split("|")
            out.append(("--" + f[0], f[1:]))
            continue
        place, _, species = line.partition("|")
        out.append((place.strip(), [s for s in species.strip().split(",") if s]))
    return out


# ------------------------------------------------------------------ Bulbapedia

class Bulbapedia:
    """Bulbapedia pages at pinned revisions: ``text(title)`` reads the wikitext the lock names.

    ``dp_bulbapedia.lock.json`` maps each title to ``[revid, sha256]``. ``fetch(titles)`` pins titles
    not yet in the lock to their current revision (50 a request, through the MediaWiki API), and
    caches every pinned revision under ``<cache>/remote/bulbapedia/``."""

    def __init__(self, offline=True):
        self.offline = offline
        self.root = CACHE / "bulbapedia"
        self.pins = json.loads(PAGES_LOCK.read_text()) if PAGES_LOCK.is_file() else {}
        self._last = 0.0

    def text(self, title):
        if title not in self.pins:
            raise KeyError(f"Bulbapedia page {title!r} is not pinned in {PAGES_LOCK.name}; run dp.py with network")
        revid, sha = self.pins[title]
        f = self.root / f"{revid}.wiki"
        if not f.is_file():
            if self.offline:
                raise RuntimeError(f"Bulbapedia revision {revid} ({title}) is not cached; run dp.py with network")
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
        titles = list(dict.fromkeys(titles))
        new = [t for t in titles if t not in self.pins]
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
        self.pins = {t: v for t, v in self.pins.items() if t in set(titles)}   # the lock lists the pages the build reads
        missing = [p for t, (p, _) in self.pins.items() if not (self.root / f"{p}.wiki").is_file()]
        self._fetch_revids(missing)
        PAGES_LOCK.write_text("{\n" + ",\n".join(f"{json.dumps(t, ensure_ascii=False)}: {json.dumps(v)}" for t, v in sorted(self.pins.items())) + "\n}\n")
        return len(new)


# ------------------------------------------------------------------ PokeAPI

def pokeapi_paths(api):
    """Every PokeAPI file the build reads, in passes (each needs the one before cached)."""
    first = [api.path("version-group"), api.path("move"), api.path("pokemon"), api.path("region", REGION)]
    first += [api.path("pokemon", i) for i in range(1, NATIONAL + 1)]
    first += [api.path("pokemon-species", i) for i in range(1, NATIONAL + 1)]
    first += [api.path("move", i) for i in range(1, MOVES + 1)]
    first += [api.path("ability", i) for i in range(1, ABILITIES + 1)]
    return first


def pokeapi_second_paths(api):
    paths = [api.path("version-group", i) for i in api.index("version-group").values()]
    for loc in api.repo.json(api.path("region", REGION))["locations"]:
        paths.append(api.path("location", tail_id(loc["url"])))
    for i in range(1, MOVES + 1):
        for m in api.repo.json(api.path("move", i)).get("machines", []):
            if m["version_group"]["name"] == VERSION_GROUP:
                paths.append(api.path("machine", tail_id(m["machine"]["url"])))
    return paths


def pokeapi_third_paths(api):
    paths = []
    for loc in api.repo.json(api.path("region", REGION))["locations"]:
        for a in api.repo.json(api.path("location", tail_id(loc["url"])))["areas"]:
            paths.append(api.path("location-area", tail_id(a["url"])))
    return paths


def fetch(verbose=True):
    """Caches every file a build needs (about 2,000 small files; resumable)."""
    z = nzdata(offline=False)
    z.get_many(NZ_FILES, missing_ok=False)
    api = PokeAPI(lock()["pokeapi"]["commit"], offline=False, verbose=verbose)
    for step in (pokeapi_paths, pokeapi_second_paths, pokeapi_third_paths):
        paths = step(api)
        n = api.repo.get_many(paths)
        if verbose:
            print(f"PokeAPI {step.__name__}: {len(paths)} files, {n} fetched", file=sys.stderr)
    try:
        from . import dp_curated as C
    except ImportError:
        import tgxdata.dp_curated as C
    b = Bulbapedia(offline=False)
    n = b.fetch(C.bulbapedia_titles())
    if verbose:
        print(f"Bulbapedia: {len(b.pins)} pages pinned, {n} new", file=sys.stderr)


if __name__ == "__main__":
    if not __package__:
        import tgxdata.dp as _d
        _d.fetch()
    else:
        fetch()
