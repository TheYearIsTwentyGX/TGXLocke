#!/usr/bin/env python3
"""Golden damage rolls per formula, from a line-by-line port of Smogon's damage calculator.

    python3 -I tools/data/tests/golden/damage_reference.py   # rewrites damage_cases.json

Source: smogon/damage-calc (MIT), ``calc/src/mechanics/gen12.ts`` (``calculateRBYGSC``),
``gen4.ts`` (``calculateDPP``) and ``gen56.ts`` / ``util.ts`` (``getBaseDamage``,
``getFinalDamage``, ``pokeRound``), read at master on 2026-12-15. Only what these cases
need is ported: no items, weather, screens, stat stages or abilities. The Gen 3 formula is
the FireRed decomp's and already has its own tests (DamageCalcTest).

Stats use Smogon's ``calcStat`` for the generation. For Gen 1-2 the stat experience here
stays below 65535, where Smogon's ``floor((sqrt(e - 1) + 1) / 4)`` and the cartridge's
``min(255, ceil(sqrt(e))) / 4`` agree.

DamageFormulaTest (app) reads damage_cases.json and checks the app's DamageCalc against it.
"""

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHARTS = json.loads((HERE / "type_charts.json").read_text())["charts"]


def stat_rby(base, dv, statexp, level, hp=False):
    bonus = math.floor((math.sqrt(statexp - 1) + 1) / 4) if statexp > 0 else 0
    core = math.floor((((base + dv) * 2 + bonus) * level) / 100)
    return core + (level + 10 if hp else 5)


def stat_modern(base, iv, ev, level, hp=False):
    core = math.floor(((2 * base + iv + math.floor(ev / 4)) * level) / 100)
    return core + (level + 10 if hp else 5)


def poke_round(x):
    return math.ceil(x) if x % 1 > 0.5 else math.floor(x)


def effectiveness(chart, move_type, defender_types):
    return [CHARTS[chart][move_type][t] for t in defender_types]


def rby_gsc(gen, c):
    """calculateRBYGSC, for a damaging move with no boosts, items or weather."""
    # Gen 9: a Terastallized defender has its Tera Type alone (gen789.ts, calculateSMSSSV).
    eff = effectiveness(c["chart"], c["move_type"], [c["defender_tera"]] if c.get("defender_tera") else c["defender_types"])
    if eff[0] * (eff[1] if len(eff) > 1 else 1) == 0:
        return [0] * 39
    physical = c["category"] == "physical"
    a_key, d_key = ("atk", "def") if physical else ("spa", "spd")
    at = stat_rby(c["attacker_base"][a_key], c["dv"], c["statexp"], c["level"])
    df = stat_rby(c["defender_base"][d_key], c["dv"], c["statexp"], c["defender_level"])
    lv = c["level"]
    ignore_mods = c["crit"]  # gen 1 always; gen 2 when attack stage <= defense stage (both 0 here)
    if ignore_mods:
        if gen == 1:
            lv *= 2
    elif physical and c["burned"]:
        at = math.floor(at / 2)
    if at > 255 or df > 255:
        at = math.floor(at / 4) % 256
        df = math.floor(df / 4) % 256
    base = math.floor(math.floor((math.floor((2 * lv) / 5 + 2) * max(1, at) * c["power"]) / max(1, df)) / 50)
    if gen == 2 and c["crit"]:
        base *= 2
    base = min(997, base) + 2
    if c["move_type"] in c["attacker_types"]:
        base = math.floor(base * 1.5)
    if gen == 1:
        for e in eff:
            base = math.floor(base * e)
    else:
        total = 1.0
        for e in eff:
            total *= e
        base = math.floor(base * total)
    out = []
    for r in range(217, 256):
        if gen == 2:
            out.append(max(1, math.floor((base * r) / 255)))
        else:
            out.append(1 if base == 1 else math.floor((base * r) / 255))
    return out


def dpp(c):
    """calculateDPP, no items or abilities."""
    # Gen 9: a Terastallized defender has its Tera Type alone (gen789.ts, calculateSMSSSV).
    eff = effectiveness(c["chart"], c["move_type"], [c["defender_tera"]] if c.get("defender_tera") else c["defender_types"])
    if 0.0 in eff:
        return [0] * 16
    physical = c["category"] == "physical"
    a_key, d_key = ("atk", "def") if physical else ("spa", "spd")
    attack = stat_modern(c["attacker_base"][a_key], c["iv"], c["ev"], c["level"])
    defense = stat_modern(c["defender_base"][d_key], c["iv"], c["ev"], c["defender_level"])
    base = math.floor(math.floor((math.floor((2 * c["level"]) / 5 + 2) * c["power"] * attack) / 50) / defense)
    if c["burned"] and physical:
        base = math.floor(base * 0.5)
    base += 2
    if c["crit"]:
        base *= 2
    stab = 1.5 if c["move_type"] in c["attacker_types"] else 1
    out = []
    for i in range(16):
        d = math.floor((base * (85 + i)) / 100)
        d = math.floor(d * stab)
        for e in eff:
            d = math.floor(d * e)
        out.append(max(1, d))
    return out


def bwxy(gen, c):
    """calculateBWXY / calculateSMSSSV core: getBaseDamage, crit, getFinalDamage."""
    # Gen 9: a Terastallized defender has its Tera Type alone (gen789.ts, calculateSMSSSV).
    eff = effectiveness(c["chart"], c["move_type"], [c["defender_tera"]] if c.get("defender_tera") else c["defender_types"])
    total = 1.0
    for e in eff:
        total *= e
    if total == 0:
        return [0] * 16
    physical = c["category"] == "physical"
    a_key, d_key = ("atk", "def") if physical else ("spa", "spd")
    attack = stat_modern(c["attacker_base"][a_key], c["iv"], c["ev"], c["level"])
    defense = stat_modern(c["defender_base"][d_key], c["iv"], c["ev"], c["defender_level"])
    base = math.floor(math.floor(math.floor(math.floor((2 * c["level"]) / 5 + 2) * c["power"]) * attack / defense) / 50 + 2)
    if c["crit"]:
        base = math.floor(base * (1.5 if gen > 5 else 2))
    # util.ts getStabMod: +2048 for an original type, +2048 more when the Tera Type is the move's.
    stab = 4096 + (2048 if c["move_type"] in c["attacker_types"] else 0) + (2048 if c.get("attacker_tera") == c["move_type"] else 0)
    burned = c["burned"] and physical
    out = []
    for i in range(16):
        d = math.floor(base * (85 + i) / 100)
        if stab != 4096:
            d = d * stab / 4096
        d = math.floor(poke_round(d) * total)
        if burned:
            d = math.floor(d / 2)
        out.append(poke_round(max(1, d * 4096 / 4096)))
    return out


def rolls(c):
    f = c["formula"]
    if f in ("gen1", "gen2"):
        return rby_gsc(int(f[-1]), c)
    if f == "gen4":
        return dpp(c)
    return bwxy(5 if f == "gen5" else 6, c)  # gen6_plus and gen9 share the formula


# Base stats as each generation has them. Gen 1 Special is both spa and spd.
TAUROS_1 = {"hp": 75, "atk": 100, "def": 95, "spa": 70, "spd": 70, "spe": 110}
CHANSEY_1 = {"hp": 250, "atk": 5, "def": 5, "spa": 105, "spd": 105, "spe": 50}
LAPRAS_1 = {"hp": 130, "atk": 85, "def": 80, "spa": 95, "spd": 95, "spe": 60}
CHARIZARD_1 = {"hp": 78, "atk": 84, "def": 78, "spa": 85, "spd": 85, "spe": 100}
SNORLAX = {"hp": 160, "atk": 110, "def": 65, "spa": 65, "spd": 110, "spe": 30}
SKARMORY = {"hp": 65, "atk": 80, "def": 140, "spa": 40, "spd": 70, "spe": 70}
GARCHOMP = {"hp": 108, "atk": 130, "def": 95, "spa": 80, "spd": 85, "spe": 102}
LUCARIO = {"hp": 70, "atk": 110, "def": 70, "spa": 115, "spd": 70, "spe": 90}
TYRANITAR = {"hp": 100, "atk": 134, "def": 110, "spa": 95, "spd": 100, "spe": 61}
GENGAR = {"hp": 60, "atk": 65, "def": 60, "spa": 130, "spd": 75, "spe": 110}
SALAMENCE = {"hp": 95, "atk": 135, "def": 80, "spa": 110, "spd": 80, "spe": 100}
AZUMARILL = {"hp": 100, "atk": 50, "def": 80, "spa": 60, "spd": 80, "spe": 50}


def case(name, formula, chart, attacker, a_types, defender, d_types, move_type, category, power, level=100,
         defender_level=None, crit=False, burned=False, dv=15, statexp=10000, iv=31, ev=0, attacker_tera=None, defender_tera=None):
    c = {
        "name": name, "formula": formula, "chart": chart,
        "attacker_base": attacker, "attacker_types": a_types,
        "defender_base": defender, "defender_types": d_types,
        "move_type": move_type, "category": category, "power": power,
        "level": level, "defender_level": defender_level or level,
        "crit": crit, "burned": burned,
    }
    if attacker_tera:
        c["attacker_tera"] = attacker_tera
    if defender_tera:
        c["defender_tera"] = defender_tera
    if formula in ("gen1", "gen2"):
        c.update(dv=dv, statexp=statexp)
    else:
        c.update(iv=iv, ev=ev)
    c["rolls"] = rolls(c)
    return c


CASES = [
    case("Gen 1 Tauros Body Slam on Chansey", "gen1", "gen1", TAUROS_1, ["normal"], CHANSEY_1, ["normal"], "normal", "physical", 85),
    case("Gen 1 crit doubles the level", "gen1", "gen1", TAUROS_1, ["normal"], CHANSEY_1, ["normal"], "normal", "physical", 85, crit=True),
    case("Gen 1 Ice Beam is neutral on Fire, super effective on Flying", "gen1", "gen1", LAPRAS_1, ["water", "ice"], CHARIZARD_1,
         ["fire", "flying"], "ice", "special", 95),
    case("Gen 1 low level, burned", "gen1", "gen1", TAUROS_1, ["normal"], CHARIZARD_1, ["fire", "flying"], "normal", "physical", 85,
         level=20, burned=True, dv=8, statexp=0),
    case("Gen 2 Snorlax Body Slam on Skarmory", "gen2", "gen2_5", SNORLAX, ["normal"], SKARMORY, ["steel", "flying"], "normal", "physical", 85),
    case("Gen 2 crit ignores the burn", "gen2", "gen2_5", SNORLAX, ["normal"], SKARMORY, ["steel", "flying"], "normal", "physical", 85,
         crit=True, burned=True),
    case("Gen 2 Ghost cannot touch Normal", "gen2", "gen2_5", GENGAR, ["ghost", "poison"], SNORLAX, ["normal"], "ghost", "physical", 80),
    case("Gen 4 Garchomp Earthquake on Lucario", "gen4", "gen2_5", GARCHOMP, ["dragon", "ground"], LUCARIO, ["fighting", "steel"],
         "ground", "physical", 100, level=50),
    case("Gen 4 Crunch is physical, burned", "gen4", "gen2_5", TYRANITAR, ["rock", "dark"], GENGAR, ["ghost", "poison"], "dark", "physical", 80,
         level=50, burned=True, ev=252),
    case("Gen 4 crit", "gen4", "gen2_5", TYRANITAR, ["rock", "dark"], GENGAR, ["ghost", "poison"], "dark", "physical", 80, level=50, crit=True),
    case("Gen 5 Garchomp Earthquake on Lucario", "gen5", "gen2_5", GARCHOMP, ["dragon", "ground"], LUCARIO, ["fighting", "steel"],
         "ground", "physical", 100, level=50),
    case("Gen 5 crit is double", "gen5", "gen2_5", GARCHOMP, ["dragon", "ground"], SALAMENCE, ["dragon", "flying"], "dragon", "physical", 80,
         level=50, crit=True),
    case("Gen 6 crit is 1.5x", "gen6_plus", "gen6_plus", GARCHOMP, ["dragon", "ground"], SALAMENCE, ["dragon", "flying"], "dragon",
         "physical", 80, level=50, crit=True),
    case("Gen 6 Fairy Play Rough on Garchomp", "gen6_plus", "gen6_plus", AZUMARILL, ["water", "fairy"], GARCHOMP, ["dragon", "ground"],
         "fairy", "physical", 90, level=50, ev=252),
    case("Gen 6 Dragon cannot touch Fairy", "gen6_plus", "gen6_plus", GARCHOMP, ["dragon", "ground"], AZUMARILL, ["water", "fairy"],
         "dragon", "physical", 80, level=50),
    case("Gen 6 burn halves after the roll", "gen6_plus", "gen6_plus", TYRANITAR, ["rock", "dark"], GENGAR, ["ghost", "poison"], "dark",
         "physical", 80, level=50, burned=True),
    # Gen 9 Terastallization; checked against @smogon/calc 0.12.0 (npm) with the same species, levels and spreads.
    case("Gen 9 Tera into its own type: Ground STAB x2", "gen9", "gen6_plus", GARCHOMP, ["dragon", "ground"], LUCARIO,
         ["fighting", "steel"], "ground", "physical", 100, level=50, attacker_tera="ground"),
    case("Gen 9 Tera into a new type: Fairy STAB x1.5", "gen9", "gen6_plus", GARCHOMP, ["dragon", "ground"], SALAMENCE,
         ["dragon", "flying"], "fairy", "physical", 90, level=50, attacker_tera="fairy"),
    case("Gen 9 a Tera Water defender takes Dragon neutrally", "gen9", "gen6_plus", GARCHOMP, ["dragon", "ground"], SALAMENCE,
         ["dragon", "flying"], "dragon", "physical", 80, level=50, ev=252, defender_tera="water"),
]


def main():
    out = {
        "source": "Port of smogon/damage-calc (MIT) in damage_reference.py; see its docstring.",
        "cases": CASES,
    }
    path = HERE / "damage_cases.json"
    lines = ["{", f'"source":{json.dumps(out["source"])},', '"cases":[']
    lines += [json.dumps(c, separators=(",", ":")) + ("," if i < len(CASES) - 1 else "") for i, c in enumerate(CASES)]
    lines += ["]", "}"]
    path.write_text("\n".join(lines) + "\n")
    print(f"wrote {len(CASES)} cases to {path}")


if __name__ == "__main__":
    main()
