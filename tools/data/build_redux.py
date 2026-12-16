#!/usr/bin/env python3
"""Builds Blaze Black 2 Redux and Volt White 2 Redux, each with its Challenge Mode (tgxdata/redux_build.py), as
overlays on Black 2 and White 2.

Needs data/games/black_2, data/games/white_2 and data/shared/gen5 (build_gen5.py) and the cached docs and PokeAPI
files:

    python3 -I tools/data/tgxdata/redux.py   # once, with network
    python3 -I tools/data/build_redux.py     # offline; rewrites data/games/*_redux*
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build as B  # noqa: E402
from tgxdata.redux_build import build  # noqa: E402


def main():
    build(B, offline=True)


if __name__ == "__main__":
    main()
