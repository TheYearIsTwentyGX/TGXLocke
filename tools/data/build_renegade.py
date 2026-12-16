#!/usr/bin/env python3
"""Builds Renegade Platinum and its Classic variant (tgxdata/renegade_build.py) as overlays on Platinum.

Needs data/games/platinum and data/shared/platinum (build_platinum.py) and the cached docs and
PokeAPI files:

    python3 -I tools/data/tgxdata/renegade.py   # once, with network
    python3 -I tools/data/build_renegade.py     # offline; rewrites data/games/renegade_platinum*
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build as B  # noqa: E402
from tgxdata.renegade_build import build  # noqa: E402


def main():
    build(B, offline=True)


if __name__ == "__main__":
    main()
