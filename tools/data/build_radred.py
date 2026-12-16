#!/usr/bin/env python3
"""Builds Radical Red and its Hardcore variant (tgxdata/radred_build.py) as overlays on FireRed.

Needs data/games/firered, data/shared/gen3 and the Emerald hacks (their expansion records), and
the cached Radical Red sources:

    python3 -I tools/data/tgxdata/radred.py   # once, with network
    python3 -I tools/data/build_radred.py     # offline; rewrites data/games/radical_red*
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build as B  # noqa: E402
from tgxdata.radred_build import build  # noqa: E402


def main():
    build(B, offline=True)


if __name__ == "__main__":
    main()
