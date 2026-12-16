"""Radical Red's sources: what is pinned, how it is fetched, and readers for each.

Radical Red (soupercell, v4.1, a FireRed ROM hack on the Complete Fire Red Upgrade engine) has no
public source. Its data is built from four kinds of sources, each pinned in ``sources.lock.json``
(``radical_red``) and cached under ``tools/data/.cache/remote/``:

- ``dex``: the Radical Red Pokédex at dex.radicalred.net, whose one data file (``data.js``,
  JwowSquared/Radical-Red-Pokedex, "updated to RR 4.1") carries every species, move, ability,
  item, learnset, TM and tutor table, wild table, gift, trade, static, trainer (Normal and
  Hardcore teams) and level cap, with each area's content keyed by the level-cap stage at which
  it opens. It is the build's primary source.
- ``rom_extract``: mbro2010/RadicalRed, JSON read straight out of the 4.1 ROM (its tools check the
  ROM's SHA-1): species stats, types and abilities, moves, the Hardcore boss records and both
  level-cap tables. Used to verify the dex.
- ``sheets``: the official v4.1 documentation (Google Sheets linked from the hack's thread):
  "Pokémon Locations & Raid Dens", "Default Mode Bosses", "Restricted/Hardcore Mode Info &
  Hardcore Bosses" and "Item, TM, and Move Tutor Locations". Each tab is read as its CSV export,
  which is byte-stable, and pinned by sha256: a live document that changes stops the build.
- ``wiki``: LinHW-Work/radical-red-wiki, a community wiki whose per-species files carry 4.1
  learnsets (move names in Chinese, matched through PokeAPI's names). Used to cross-check the
  dex's learnsets.

Nothing carries a licence: only facts are extracted, with credit, and no asset of the ROM is
shipped (the sprites are pokeemerald-expansion's, as for the Emerald hacks).

    python3 -I tools/data/tgxdata/radred.py   # once, with network: caches every pinned file

Standard library only. ``data.js`` is a JavaScript object literal; ``ast.literal_eval`` reads it
(it has no code, only literals), so nothing from it is executed.
"""

import ast
import csv
import hashlib
import io
import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"
CACHE = HERE.parent / ".cache" / "remote"

if __package__ in (None, ""):
    sys.path.insert(0, str(HERE.parent))
    from tgxdata.remote import PinnedRepo, UA  # noqa: E402
    from tgxdata.pokeapi import PokeAPI  # noqa: E402
else:
    from .remote import PinnedRepo, UA
    from .pokeapi import PokeAPI


def lock():
    return json.loads(LOCK.read_text())["radical_red"]


def _check(name, data, want):
    got = hashlib.sha256(data).hexdigest()
    if got != want:
        raise SystemExit(f"{name}: sha256 {got} does not match sources.lock.json ({want})")
    return data


# --------------------------------------------------------------------------- git sources

def dex(offline=True):
    """dex.radicalred.net's data.js as a dict (top-level keys: species, moves, tmMoves, tutorMoves,
    types, abilities, items, areas, trainers, natures, eggGroups, splits, evolutions, scaledLevels,
    caps, sprites)."""
    src = lock()["dex"]
    data = _check("dex data.js", PinnedRepo(src["repo"], src["commit"], offline=offline).get(src["path"]), src["sha256"])
    return ast.literal_eval(data.decode("utf-8"))


def rom_extract(offline=True):
    """{file stem: parsed JSON} from mbro2010/RadicalRed's data folder."""
    src = lock()["rom_extract"]
    repo = PinnedRepo(src["repo"], src["commit"], offline=offline)
    return {Path(p).stem: json.loads(_check(p, repo.get(p), sha)) for p, sha in src["files"].items()}


def engine_config(offline=True):
    src = lock()["engine_config"]
    return _check(src["path"], PinnedRepo(src["repo"], src["commit"], offline=offline).get(src["path"]), src["sha256"]).decode("utf-8")


def nuzlocke_data(offline=True):
    src = lock()["nuzlocke_data"]
    repo = PinnedRepo(src["repo"], src["commit"], offline=offline)
    return {p: _check(p, repo.get(p), sha).decode("utf-8") for p, sha in src["files"].items()}


def wiki_repo(offline=True, **kw):
    src = lock()["wiki"]
    return PinnedRepo(src["repo"], src["commit"], offline=offline, **kw)


def wiki_species(offline=True):
    """The wiki's per-species files, {dex number: record}. Absent files are skipped (the cross-check
    reports what it could compare)."""
    src, repo = lock()["wiki"], wiki_repo(offline)
    out = {}
    for n in range(1, src["species_files"] + 1):
        data = repo.get(f"{src['path']}/{n:04d}.json", missing_ok=True)
        if data:
            out[n] = json.loads(data)
    return out


def wiki_file(name, offline=True):
    src = lock()["wiki"]
    return json.loads(wiki_repo(offline).get(f"data/{name}"))


# --------------------------------------------------------------------------- the official sheets

def _sheet_path(doc_id, gid):
    return CACHE / "gsheets" / doc_id / f"{gid}.csv"


def sheet(doc, tab, offline=True):
    """One tab of an official document as rows of cells (the CSV export, verified by sha256)."""
    d = lock()["sheets"][doc]
    gid, sha = d["tabs"][tab]
    path = _sheet_path(d["id"], gid)
    if not path.is_file():
        if offline:
            raise SystemExit(f"{doc} / {tab} is not cached; run python3 -I tools/data/tgxdata/radred.py")
        url = f"https://docs.google.com/spreadsheets/d/{d['id']}/export?format=csv&gid={gid}"
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        time.sleep(0.5)
    data = _check(f"{doc} / {tab}", path.read_bytes(), sha)
    return list(csv.reader(io.StringIO(data.decode("utf-8"))))


# --------------------------------------------------------------------------- fetch

def fetch():
    src = lock()
    dex(offline=False)
    rom_extract(offline=False)
    engine_config(offline=False)
    nuzlocke_data(offline=False)
    for doc, d in src["sheets"].items():
        for tab in d["tabs"]:
            sheet(doc, tab, offline=False)
    print("dex, ROM extract, engine config, nuzlocke.data and official sheets: ok")
    repo = wiki_repo(offline=False, verbose=False)
    for name in ("tms.json", "tutors.json", "original-moves.json"):
        repo.get(f"data/{name}")
    paths = [f"{src['wiki']['path']}/{n:04d}.json" for n in range(1, src["wiki"]["species_files"] + 1)]
    n = repo.get_many(paths)
    print(f"wiki: {n} species files fetched")
    api = PokeAPI(json.loads(LOCK.read_text())["pokeapi"]["commit"], verbose=False)
    idx = api.index("move")
    n = api.repo.get_many([api.path("move", i) for i in idx.values()])
    print(f"PokeAPI moves (Chinese names for the wiki cross-check): {n} files fetched")


if __name__ == "__main__":
    if __package__ in (None, ""):
        import tgxdata.radred as _r
        _r.fetch()
    else:
        fetch()
