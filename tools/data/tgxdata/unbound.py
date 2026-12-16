"""Pokémon Unbound's sources: what is pinned, how it is fetched, and readers for each.

Unbound (Skeli, v2.1.1.1, a FireRed ROM hack on the Complete Fire Red Upgrade engine with the
Dynamic Pokémon Expansion) has a closed game but an open engine. Every source is pinned in
``sources.lock.json`` (``unbound``) and cached under ``tools/data/.cache/remote/``:

- ``dpe``: Skeli789/Dynamic-Pokemon-Expansion, branch ``Unbound``, at "Changes for 2.1.1"
  (2022-11-08). Unbound's own species data: base stats, types, abilities, learnsets, egg moves,
  evolutions, TM and tutor compatibility, names, sprites. WTFPL.
- ``cfru``: Skeli789/Complete-Fire-Red-Upgrade at "Hooray! Bug Fixes" (2022-11-08, the 2.1.1
  release day). Moves (battle data, names, descriptions, flags), abilities, the type chart,
  Unbound's night wild tables and swarm table (``#ifdef UNBOUND`` in
  ``src/Tables/wild_encounter_tables.c``), raid dens. No licence.
- ``dex``: ydarissep/Unbound-Pokedex, whose ``encounters.json`` is Unbound's wild data read from
  the ROM (the day tables, which the engine's source does not carry). No licence.
- ``sheets``: the community documentation linked from Unbound's thread, read as CSV exports
  (byte-stable, sha-pinned): "Pokémon Unbound 2.1.1.1 Trainers Documentation" (level caps) and its
  boss sheets for Insane, Expert and Difficult; "Pokémon Unbound Location Guide v2.1.1.1".
- ``pastes``: the trainer documentation's Showdown imports (2.0.3.2), one per difficulty. Used only
  to cross-check the boss sheets.
- ``nuzlocke_data``: domtronn/nuzlocke.data's ``unbound`` route and league lists (nuzlocke.app's
  default mode is Difficult, ``_exp`` Expert): story order and a second source for boss teams.

Nothing but the DPE carries a licence: only facts are extracted, with credit, and the sprites are
the DPE's (WTFPL) or the ones the expansion data already ships.

    python3 -I tools/data/tgxdata/unbound.py   # once, with network: caches every pinned file

Standard library only. Nothing from the sources is executed.
"""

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
else:
    from .remote import PinnedRepo, UA


def lock():
    return json.loads(LOCK.read_text())["unbound"]


def _check(name, data, want):
    got = hashlib.sha256(data).hexdigest()
    if got != want:
        raise SystemExit(f"{name}: sha256 {got} does not match sources.lock.json ({want})")
    return data


def _repo(key, offline):
    src = lock()[key]
    return PinnedRepo(src["repo"], src["commit"], offline=offline)


def text(key, path, offline=True):
    """One pinned file of a git source (dpe, cfru, dex, nuzlocke_data), sha-checked, as text."""
    src = lock()[key]
    if path not in src["files"]:
        raise SystemExit(f"{key}: {path} is not pinned in sources.lock.json")
    data = _check(f"{key} {path}", _repo(key, offline).get(path), src["files"][path])
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252")  # a few of the engine's files are Windows-encoded


def encounters(offline=True):
    return json.loads(text("dex", "src/locations/encounters.json", offline))


def dpe_file(path, offline=True):
    """A DPE file that is pinned by the commit only (sprites, compatibility lists): bytes."""
    return _repo("dpe", offline).get(path)


def compat_lists(kind, offline=True):
    """{number: (move name, [SPECIES_X, ...])} from the DPE's tm_compatibility or tutor_compatibility."""
    src = lock()["dpe"]
    out = {}
    for name in src[kind]:
        num, move = name[: -len(".txt")].split(" - ", 1)
        body = dpe_file(f"src/{kind}/{name}", offline).decode("utf-8", "replace")
        # A header line ("TM10: Hidden Power"), then one species constant a line, without SPECIES_.
        lines = [l.strip() for l in body.splitlines() if l.strip()]
        if not lines or ":" not in lines[0]:
            raise SystemExit(f"{kind}/{name}: no header line")
        out[int(num)] = (move, [l if l.startswith("SPECIES_") else "SPECIES_" + l for l in lines[1:]])
    return out


def pastes(offline=True):
    """{difficulty: Showdown import text} (2.0.3.2)."""
    out = {}
    for diff, (pid, sha) in lock()["pastes"]["files"].items():
        path = CACHE / "pastebin" / f"{pid}.txt"
        if not path.is_file():
            if offline:
                raise SystemExit(f"paste {pid} is not cached; run python3 -I tools/data/tgxdata/unbound.py")
            req = urllib.request.Request(f"https://pastebin.com/raw/{pid}", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            time.sleep(0.5)
        out[diff] = _check(f"paste {pid}", path.read_bytes(), sha).decode("utf-8")
    return out


# --------------------------------------------------------------------------- the community sheets

def sheet(doc, tab, offline=True):
    """One tab of a documentation spreadsheet as rows of cells (the CSV export, verified by sha256)."""
    d = lock()["sheets"][doc]
    gid, sha = d["tabs"][tab]
    path = CACHE / "gsheets" / d["id"] / f"{gid}.csv"
    if not path.is_file():
        if offline:
            raise SystemExit(f"{doc} / {tab} is not cached; run python3 -I tools/data/tgxdata/unbound.py")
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
    for key in ("dpe", "cfru", "dex", "nuzlocke_data"):
        for path in src[key]["files"]:
            text(key, path, offline=False)
    for kind in ("tm_compatibility", "tutor_compatibility"):
        compat_lists(kind, offline=False)
    print("DPE, CFRU, the Unbound dex and nuzlocke.data: ok")
    for doc, d in src["sheets"].items():
        for tab in d["tabs"]:
            sheet(doc, tab, offline=False)
    print("documentation sheets: ok")
    pastes(offline=False)
    print("Showdown pastes: ok")


if __name__ == "__main__":
    fetch()
