#!/usr/bin/env python3
"""Builds Sacred Gold and Storm Silver, each with its Classic variant (tgxdata/sgss_build.py), as
overlays on HeartGold and SoulSilver.

Needs data/games/heartgold, data/games/soulsilver and data/shared/heartgold_soulsilver
(build_hgss.py) and the cached docs and PokeAPI files:

    python3 -I tools/data/tgxdata/sgss.py   # once, with network
    python3 -I tools/data/build_sgss.py     # offline; rewrites data/games/sacred_gold*, storm_silver*
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build as B  # noqa: E402
from tgxdata.sgss_build import build  # noqa: E402


def main():
    build(B, offline=True)


if __name__ == "__main__":
    main()
