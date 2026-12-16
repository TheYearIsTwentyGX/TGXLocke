#!/usr/bin/env python3
"""Rebuild only Run & Bun (tgxdata/runbun_build.py) over an already built data/ folder.

build.py builds it with the other Emerald hacks; this is the quick loop. Needs data/games/emerald
and data/shared/gen3 from a full build, and the cached sources:

    python3 -I tools/data/tgxdata/runbun.py    # once, with network: caches and checks every source
    python3 -I tools/data/build_runbun.py      # offline; rewrites data/games/run_and_bun
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build as B  # noqa: E402
from tgxdata.hack_build import overlay  # noqa: E402
from tgxdata.runbun_build import GID, build_runbun  # noqa: E402
from tgxdata.sprite_store import dedupe_sprites  # noqa: E402


def main():
    lock = json.loads((HERE / "sources.lock.json").read_text())
    if (B.OUT / "games" / GID).exists():
        shutil.rmtree(B.OUT / "games" / GID)
    build_runbun(B, lock)
    before, after = dedupe_sprites(B.OUT, B.dump)
    print(f"sprites: {before} files -> {after} in the shared stores")
    ops = overlay(B, GID)
    print(f"{GID}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))


if __name__ == "__main__":
    main()
