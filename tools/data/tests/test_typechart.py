"""The pipeline's three type charts against PokeAPI's (golden/type_charts.json) and the Gen 3 decomp's.

    python3 -I -m unittest discover -s tools/data/tests -t tools/data
"""

import json
import unittest
from pathlib import Path

from tgxdata import typechart

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
GOLDEN = json.loads((HERE / "golden" / "type_charts.json").read_text())["charts"]


class TypeChartTest(unittest.TestCase):
    def test_each_era_matches_pokeapi(self):
        for era in typechart.ERAS:
            with self.subTest(era=era):
                self.assertEqual(GOLDEN[era], typechart.chart(era))

    def test_gen1_quirks(self):
        g1 = typechart.chart("gen1")
        self.assertEqual(0.0, g1["ghost"]["psychic"])
        self.assertEqual(2.0, g1["bug"]["poison"])
        self.assertEqual(1.0, g1["ice"]["fire"])
        self.assertNotIn("dark", g1)

    def test_gen2_5_matches_the_firered_decomp(self):
        lg = json.loads((REPO / "data" / "shared" / "gen3" / "types.json").read_text())["chart"]
        mine = typechart.chart("gen2_5")
        for a, row in mine.items():
            for d, mult in row.items():
                self.assertEqual(mult, lg.get(a, {}).get(d, 1.0), f"{a} -> {d}")


if __name__ == "__main__":
    unittest.main()
