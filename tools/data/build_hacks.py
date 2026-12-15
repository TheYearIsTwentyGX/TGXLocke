"""Rebuild only the Emerald ROM hacks (tgxdata/hack_build.py) over an already built data/ folder.

build.py builds everything, the hacks included; this is the quick loop while working on a hack.
It needs data/games/emerald and data/shared/gen3 from a full build. Run: python3 -I tools/data/build_hacks.py
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build as B  # noqa: E402
from tgxdata.hack_build import HACKS, build_hacks, overlay_hacks  # noqa: E402
from tgxdata.sprite_store import dedupe_sprites  # noqa: E402


def main():
    _, lock = B.decomp_root()
    for gid, cfg in HACKS.items():
        for g in [gid, *cfg["variants"]]:
            if (B.OUT / "games" / g).exists():
                shutil.rmtree(B.OUT / "games" / g)
    builds = build_hacks(B, lock)
    dedupe_sprites(B.OUT, B.dump)
    overlay_hacks(B, builds)


if __name__ == "__main__":
    main()
