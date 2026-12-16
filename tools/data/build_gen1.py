#!/usr/bin/env python3
"""Builds data/shared/gen1 and data/games/{red,blue,yellow} from pret/pokered and pret/pokeyellow (pinned).

    python3 -I tools/data/fetch.py        # once: downloads and extracts the pinned sources
    python3 -I tools/data/build.py        # Gens 2-3 first: Gen 1 borrows their species and move names
    python3 -I tools/data/build_gen1.py   # offline

The output is contract v2 (docs/data-schema.md). Standard library only.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build as B  # noqa: E402
from tgxdata.gen1_build import GAMES, SHARED, build_gen1  # noqa: E402


def main():
    lock = json.loads((HERE / "sources.lock.json").read_text())
    for d in [B.OUT / SHARED] + [B.OUT / "games" / g for g in GAMES]:
        if d.exists():
            shutil.rmtree(d)
    build_gen1(B, lock)


if __name__ == "__main__":
    main()
