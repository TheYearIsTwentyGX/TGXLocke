"""Emerald Kaizo's sources: pinned, sha-checked reads, and ``fetch()``.

Emerald Kaizo (SinisterHoodedFigure) is a binary hack of Emerald. Its latest version is 1.1.
Four public sources describe it:

- **CreamElDudJafar/Pokemon-Emerald-Kaizo**: a recompilation of the hack in pret's pokeemerald
  layout (from anastarawneh's recompilation). Version 1.0 and the 1.1 update sit side by side
  behind ``#ifdef UPDATE1_1``, and the community quality-of-life patches behind ``QOL``,
  ``PARTIAL_QOL``, ``AESTHETICS`` and ``BUG_FIXES``. The build reads it with ``EMERALD`` and
  ``UPDATE1_1`` defined and nothing else: the official 1.1, without the community patches.
  It is the primary source, read by the same Hoenn readers as Emerald.
- **Isotarge/emerald-kaizo-db** (MIT): a dump of the 1.0 ROM (species, learnsets, moves and
  trainers, from a ROM editor's files) and the wild tables as a spreadsheet export. The
  cross-check builds the recompilation without ``UPDATE1_1`` and compares it with this dump.
- **willhoop/kaizodex** (MIT, tag v1.1.1): 450 trainers of 1.1 with exact sets. The second source
  for 1.1's trainers and bosses.
- **domtronn/nuzlocke.data** ``emkaizo`` and nuzlocke.app's ``games.json``: the game key, the boss
  list with teams and the route species lists.

    python3 -I tools/data/tgxdata/kaizo.py          # once, with network: caches and checks everything
    python3 -I tools/data/tgxdata/kaizo.py --pin    # print the hashes for sources.lock.json instead

Standard library only.
"""

import hashlib
import io
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"
if __package__ in (None, ""):
    sys.path.insert(0, str(HERE.parent))
    from tgxdata.cachedir import CACHE  # noqa: E402
else:
    from .cachedir import CACHE
DOCS = CACHE / "emerald_kaizo"
UA = "Mozilla/5.0 (compatible; tgxlocke-data-pipeline/1.0)"


def lock():
    return json.loads(LOCK.read_text())["emerald_kaizo"]


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def decomp_root():
    """The recompilation's tree, unpacked under <cache>/src."""
    d = lock()["decomp"]
    root = CACHE / "src" / d["dir"]
    if not root.exists():
        raise SystemExit(f"missing {root}; run python3 -I tools/data/tgxdata/kaizo.py first")
    return root


def dump_root():
    """Isotarge/emerald-kaizo-db, unpacked under <cache>/emerald_kaizo."""
    d = lock()["rom_dump"]
    root = DOCS / d["dir"]
    if not root.exists():
        raise SystemExit(f"missing {root}; run python3 -I tools/data/tgxdata/kaizo.py first")
    return root


def _raw_path(group, path):
    return DOCS / group / path.replace("/", "__")


def read_raw(group, path):
    """A pinned single file (kaizodex, nuzlocke_data, nuzlocke_app), sha-checked on every read."""
    entry = lock()[group]
    p = _raw_path(group, path)
    if not p.exists():
        raise SystemExit(f"missing {p}; run python3 -I tools/data/tgxdata/kaizo.py first")
    data = p.read_bytes()
    want = entry["files"][path]
    if _sha(data) != want:
        raise SystemExit(f"{group}/{path}: sha256 {_sha(data)} does not match the lock ({want})")
    return data.decode("utf-8")


def read_json(group, path):
    return json.loads(read_raw(group, path))


def dump_json(name):
    """One of the dump's src/*.json files (pkmn, moves, trainers, encounters)."""
    return json.loads((dump_root() / "src" / f"{name}.json").read_text(encoding="utf-8"))


def _unpack(data, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
        t.extractall(dest.parent, filter="data")
    if not dest.exists():
        raise SystemExit(f"{dest} not found after unpacking")


def fetch(pin=False):
    L = lock()
    out = {}
    for key, dest in (("decomp", lambda e: CACHE / "src" / e["dir"]), ("rom_dump", lambda e: DOCS / e["dir"])):
        e = L[key]
        target = dest(e)
        if target.exists() and not pin:
            print(f"{key}: cached at {target}")
            continue
        data = _get(e["tarball"])
        out[f"{key}.tarball"] = _sha(data)
        if not pin:
            if _sha(data) != e["sha256"]:
                raise SystemExit(f"{key}: sha256 {_sha(data)} does not match the lock ({e['sha256']})")
            _unpack(data, target)
            print(f"{key}: {len(data)} bytes, unpacked to {target}")
    for group in ("kaizodex", "nuzlocke_data", "nuzlocke_app"):
        e = L[group]
        for path, want in e["files"].items():
            p = _raw_path(group, path)
            if p.exists() and not pin and _sha(p.read_bytes()) == want:
                continue
            data = _get(f"https://raw.githubusercontent.com/{e['repo']}/{e['commit']}/{path}")
            out[f"{group}/{path}"] = _sha(data)
            if not pin:
                if _sha(data) != want:
                    raise SystemExit(f"{group}/{path}: sha256 {_sha(data)} does not match the lock ({want})")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
                print(f"{group}/{path}: {len(data)} bytes")
    if pin:
        print(json.dumps(out, indent=1))


if __name__ == "__main__":
    fetch(pin="--pin" in sys.argv)
