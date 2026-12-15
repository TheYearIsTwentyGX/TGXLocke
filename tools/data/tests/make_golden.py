#!/usr/bin/env python3
"""Regenerate the golden type charts in tools/data/tests/golden/ from PokeAPI (needs network once).

    python3 -I tools/data/tests/make_golden.py

The charts come from PokeAPI/api-data at the commit pinned in sources.lock.json
(``pokeapi``): each type's current and past damage relations. They are an independent
check on the charts the pipeline writes and on the Gen 3 decomp's chart.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from tgxdata.pokeapi import PokeAPI  # noqa: E402


def main():
    lock = json.loads((HERE.parent / "sources.lock.json").read_text())
    pin = lock["pokeapi"]
    api = PokeAPI(pin["commit"])
    out = {
        "source": {"name": "PokeAPI/api-data", "url": pin["url"], "commit": pin["commit"], "license": "BSD-3-Clause"},
        "notes": "chart[attacker][defender], every pair listed. gen1 is Red/Blue/Yellow, gen2_5 is Gold to Black 2/White 2, gen6_plus is X/Y on.",
        "charts": {
            "gen1": api.type_chart(1),
            "gen2_5": api.type_chart(2),
            "gen6_plus": api.type_chart(6),
        },
    }
    # Sanity: Gen 2-5 is one chart.
    for g in (3, 4, 5):
        assert api.type_chart(g) == out["charts"]["gen2_5"], f"gen {g} differs from gen 2"
    path = HERE / "golden" / "type_charts.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=1, sort_keys=False) + "\n")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
