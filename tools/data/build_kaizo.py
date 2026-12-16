#!/usr/bin/env python3
"""Builds Emerald Kaizo (tgxdata/kaizo_build.py) as an overlay on Emerald.

Needs data/games/emerald and data/shared/gen3 (build.py) and the cached sources:

    python3 -I tools/data/tgxdata/kaizo.py     # once, with network
    python3 -I tools/data/build_kaizo.py       # offline; cross-checks, then rewrites data/games/emerald_kaizo only
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build as B  # noqa: E402
from tgxdata.kaizo_build import build  # noqa: E402


def main():
    build(B)


if __name__ == "__main__":
    main()
