#!/usr/bin/env python3
"""Builds Pokémon Unbound (Expert) and its Difficult and Insane variants (tgxdata/unbound_build.py)
as overlays on FireRed.

Needs data/games/firered, data/shared/gen3 and the other hacks (their expansion records), and the
cached Unbound sources:

    python3 -I tools/data/tgxdata/unbound.py   # once, with network
    python3 -I tools/data/build_unbound.py     # offline; rewrites data/games/unbound*
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build as B  # noqa: E402
from tgxdata.unbound_build import build  # noqa: E402


def main():
    build(B, offline=True)


if __name__ == "__main__":
    main()
