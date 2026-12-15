#!/usr/bin/env python3
"""Download the raw sources into tools/data/.cache/ (gitignored).

    python3 tools/data/fetch.py              # decomp tarballs and Smogon ADV sets (pinned in sources.lock.json)
    python3 tools/data/fetch.py --pokemondb  # also the pokemondb.net pages validate.py cross-checks

After this, build.py and validate.py run fully offline.
"""

import argparse
import hashlib
import json
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE / ".cache"
UA = "Mozilla/5.0 (compatible; tgxlocke-data-pipeline/1.0)"

# Species whose learnsets validate.py compares with pokemondb.net (every Gen 3 game's tab).
POKEMONDB_SAMPLE = ["bulbasaur", "charmander", "squirtle", "pidgey", "pikachu", "sandshrew", "vulpix", "nidoran-f",
                    "abra", "geodude", "gastly", "onix", "slowpoke", "magikarp", "lapras", "eevee", "snorlax",
                    "dratini", "mewtwo", "dugtrio", "chansey", "pinsir", "hitmonlee", "deoxys",
                    # Hoenn (Ruby/Sapphire and Emerald tabs): starters, early routes, tutor-heavy and Emerald-changed species.
                    "treecko", "torchic", "mudkip", "zigzagoon", "wurmple", "ralts", "shroomish", "slakoth", "makuhita",
                    "aron", "electrike", "roselia", "carvanha", "wailmer", "numel", "trapinch", "swablu", "feebas",
                    "castform", "absol", "bagon", "beldum", "kecleon", "spheal", "mew", "gengar"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


# Decomp tarballs in sources.lock.json: FRLG, and the Hoenn games (Emerald; Ruby and Sapphire).
DECOMPS = ["pokefirered", "pokeemerald", "pokeruby"]


def fetch_decomp(lock, allow_mismatch, name="pokefirered"):
    src = lock[name]
    tar = CACHE / f"{name}.tar.gz"
    dest = CACHE / "src" / f"{name}-{src['commit']}"
    if dest.exists():
        print(f"decomp already extracted at {dest}")
        return
    if not tar.exists():
        print(f"downloading {src['tarball']}")
        tar.write_bytes(get(src["tarball"]))
    digest = hashlib.sha256(tar.read_bytes()).hexdigest()
    if digest != src["sha256"]:
        msg = f"sha256 mismatch for {tar}: {digest} != {src['sha256']}"
        if not allow_mismatch:
            sys.exit(msg + " (re-run with --allow-hash-mismatch if GitHub re-packed the archive)")
        print("warning:", msg)
    (CACHE / "src").mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar) as tf:
        tf.extractall(CACHE / "src", filter="data")
    print(f"extracted to {dest}")


def smogon_path(lock):
    return CACHE / "smogon" / f"gen3-{lock['smogon_sets']['commit']}.json"


def fetch_smogon(lock, allow_mismatch):
    """Smogon's ADV (Gen 3) sets from the pkmn/smogon repo, pinned to a commit."""
    src = lock["smogon_sets"]
    dest = smogon_path(lock)
    if not dest.exists():
        print(f"downloading {src['raw']}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(get(src["raw"]))
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    if digest != src["sha256"]:
        msg = f"sha256 mismatch for {dest}: {digest} != {src['sha256']}"
        if not allow_mismatch:
            dest.unlink()
            sys.exit(msg)
        print("warning:", msg)


def fetch_pokemondb(delay):
    out = CACHE / "pokemondb"
    out.mkdir(parents=True, exist_ok=True)
    for slug in POKEMONDB_SAMPLE:
        f = out / f"{slug}-moves-3.html"
        if f.exists():
            continue
        url = f"https://pokemondb.net/pokedex/{slug}/moves/3"
        print("fetching", url)
        f.write_bytes(get(url))
        time.sleep(delay)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pokemondb", action="store_true", help="also fetch pokemondb.net learnset pages for validation")
    ap.add_argument("--delay", type=float, default=2.0, help="seconds between pokemondb requests")
    ap.add_argument("--allow-hash-mismatch", action="store_true")
    a = ap.parse_args()
    CACHE.mkdir(exist_ok=True)
    lock = json.loads((HERE / "sources.lock.json").read_text())
    for name in DECOMPS:
        fetch_decomp(lock, a.allow_hash_mismatch, name)
    fetch_smogon(lock, a.allow_hash_mismatch)
    if a.pokemondb:
        fetch_pokemondb(a.delay)


if __name__ == "__main__":
    main()
