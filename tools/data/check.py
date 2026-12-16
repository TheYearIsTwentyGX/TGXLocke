#!/usr/bin/env python3
"""Rebuild all of data/ into a temporary directory and diff it against the committed data/.

    python3 -I tools/data/check.py            # offline: needs the source caches (see below)
    python3 -I tools/data/check.py --fetch    # fetch every pinned source first (network, resumable)
    python3 -I tools/data/check.py --keep     # leave the rebuilt tree in place and print its path

The point is reproducibility: every file under data/ except data/registry.json (hand-maintained) must be
what the builders write, so a change to a builder, a curated table or a patch script shows up as a diff
of the committed data, and a hand-edited data file is caught. The check copies tools/data into a temp
directory (the source cache is shared, see tgxdata/cachedir.py), so the builders write there and never
touch the repo, and it runs them from an empty data/ in the order each one needs the last:

    build.py          Gen 1-3 bases (FireRed, LeafGreen, Ruby, Sapphire, Emerald, Gold, Silver, Crystal), the Emerald
                      hacks and Run & Bun (it builds those too, so build_hacks.py and build_runbun.py are not repeated)
    build_platinum.py Platinum
    build_dp.py       Diamond, Pearl (derived from the built Platinum data, so it runs right after it)
    build_gen1.py     Red, Blue, Yellow
    build_hgss.py     HeartGold, SoulSilver
    build_sgss.py     Sacred Gold, Storm Silver and their Classic variants (over HeartGold and SoulSilver, so right after them)
    build_gen5.py     Black, White, Black 2, White 2 and the Challenge Mode overlays
    build_redux.py    Blaze Black 2 and Volt White 2 Redux, with Challenge Mode (over Black 2 and White 2)
    build_gen6.py     X, Y, Omega Ruby, Alpha Sapphire (reuses Black 2's species records and Generation V's sprites)
    build_gen7.py     Sun, Moon, Ultra Sun, Ultra Moon (reuses X's species and item ids and X and Y's moves)
    build_bdsp.py     Brilliant Diamond, Shining Pearl (reuses Diamond and Pearl's places and bosses, Ultra Sun's sprites)
    build_gen8.py     Sword, Shield (reuses Ultra Sun's species, move, ability and item ids)
    build_gen9.py     Scarlet, Violet (reuses Sword's and Ultra Sun's species, move, ability and item ids)
    build_renegade.py Renegade Platinum (over Platinum)
    build_radred.py   Radical Red (over FireRed)
    build_unbound.py  Unbound (over FireRed)
    build_kaizo.py    Emerald Kaizo (over Emerald)

Exit status: 0 when the rebuild is byte-identical, 1 when files differ, 2 when a builder or a fetch fails.
Standard library only.
"""

import argparse
import difflib
import filecmp
import shutil
import subprocess
import sys
import tempfile
import time
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
from tgxdata.cachedir import CACHE, ENV  # noqa: E402

# Fetchers first (network), each run like its docstring says.
FETCHERS = ["fetch.py", "tgxdata/platinum.py", "tgxdata/hgss.py", "tgxdata/sgss.py", "tgxdata/gen5.py", "tgxdata/renegade.py",
            "tgxdata/radred.py", "tgxdata/runbun.py", "tgxdata/unbound.py", "tgxdata/kaizo.py", "tgxdata/redux.py", "tgxdata/gen6.py",
            "tgxdata/gen7.py", "tgxdata/dp.py", "tgxdata/bdsp.py", "tgxdata/gen8.py", "tgxdata/gen9.py"]
# Builders, in dependency order.
BUILDERS = ["build.py", "build_platinum.py", "build_dp.py", "build_gen1.py", "build_hgss.py", "build_sgss.py", "build_gen5.py", "build_redux.py", "build_gen6.py", "build_gen7.py",
            "build_bdsp.py", "build_gen8.py", "build_gen9.py",
            "build_renegade.py", "build_radred.py", "build_unbound.py", "build_kaizo.py"]
# Committed files no builder writes.
HAND_MAINTAINED = {"registry.json"}


def run(script, root, quiet):
    started = time.time()
    # The builders run from the temp copy, so pin the cache to an absolute path (a relative $TGX_DATA_CACHE would move).
    proc = subprocess.run([sys.executable, "-I", str(root / "tools" / "data" / script)], cwd=root,
                          env={**os.environ, ENV: str(CACHE)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    took = time.time() - started
    if proc.returncode != 0:
        print(f"FAILED  {script} (exit {proc.returncode}, {took:.0f}s)\n{proc.stdout[-3000:]}")
        sys.exit(2)
    if not quiet:
        print(f"ok      {script} ({took:.0f}s)")


def files(root):
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def compare(committed, rebuilt):
    """(missing from the rebuild, extra in the rebuild, differing), as sorted relative paths."""
    a = files(committed) - HAND_MAINTAINED
    b = files(rebuilt) - HAND_MAINTAINED
    both = sorted(a & b)
    differing = [f for f in both if not filecmp.cmp(committed / f, rebuilt / f, shallow=False)]
    return sorted(a - b), sorted(b - a), differing


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fetch", action="store_true", help=f"fetch every pinned source into the source cache ({CACHE}) first")
    ap.add_argument("--keep", action="store_true", help="keep the rebuilt tree and print where it is")
    ap.add_argument("--diff", type=int, default=3, metavar="N", help="show the first N lines of change for up to 5 differing text files (default 3)")
    args = ap.parse_args()

    if args.fetch:
        for script in FETCHERS:
            run(script, REPO, quiet=False)
    if not CACHE.is_dir():
        print(f"no source cache at {CACHE}: run with --fetch (needs network) first, or point ${ENV} at one")
        return 2

    tmp = Path(tempfile.mkdtemp(prefix="tgx-data-check-"))
    try:
        shutil.copytree(HERE, tmp / "tools" / "data", ignore=shutil.ignore_patterns(".cache", "__pycache__"))
        (tmp / "data").mkdir()
        for name in HAND_MAINTAINED:
            shutil.copyfile(REPO / "data" / name, tmp / "data" / name)
        for script in BUILDERS:
            run(script, tmp, quiet=False)
        missing, extra, differing = compare(REPO / "data", tmp / "data")
        if not (missing or extra or differing):
            print(f"data/ is byte-identical to a rebuild ({len(files(tmp / 'data'))} files built; registry.json is hand-maintained)")
            if args.keep:
                print(f"rebuilt tree kept at {tmp / 'data'}")
            return 0
        for label, names in (("committed but not rebuilt", missing), ("rebuilt but not committed", extra), ("different", differing)):
            if names:
                print(f"{len(names)} file(s) {label}:")
                for n in names[:40]:
                    print(f"  {n}")
                if len(names) > 40:
                    print(f"  ... and {len(names) - 40} more")
        for n in [d for d in differing if d.endswith(".json")][:5]:
            old = (REPO / "data" / n).read_text(encoding="utf-8").splitlines()
            new = (tmp / "data" / n).read_text(encoding="utf-8").splitlines()
            shown = [l[:200] for l in difflib.unified_diff(old, new, "committed/" + n, "rebuilt/" + n, n=0, lineterm="")][: args.diff + 2]
            print("\n".join(shown))
        print("\nFix the builder (or run it and commit its output) so the committed data is what it writes.")
        if args.keep:
            print(f"rebuilt tree kept at {tmp / 'data'}")
            tmp = None
        return 1
    finally:
        if tmp is not None and not args.keep:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
