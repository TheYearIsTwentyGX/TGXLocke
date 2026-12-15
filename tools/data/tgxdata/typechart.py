"""The three mainline type charts, for builders whose source has no chart of its own.

``chart(era)`` returns ``chart[attacker][defender]`` for every pair of the era's types:
- ``gen1``: Red, Blue and Yellow. 15 types, no Dark or Steel. Ghost does nothing to Psychic
  (the cartridge bug), Bug and Poison are super effective on each other, and Ice is neutral on Fire.
- ``gen2_5``: Gold to Black 2/White 2. Adds Dark and Steel.
- ``gen6_plus``: X/Y on. Adds Fairy; Steel no longer resists Ghost or Dark.

ROM hacks pick an era in their mechanics (a Gen 3 hack with Fairy is ``gen6_plus``) and may
patch single pairs on top. tests/test_typechart.py checks all three against PokeAPI's charts
(tests/golden/type_charts.json).
"""

ERAS = ("gen1", "gen2_5", "gen6_plus")

_TYPES = ["normal", "fire", "water", "electric", "grass", "ice", "fighting", "poison", "ground",
          "flying", "psychic", "bug", "rock", "ghost", "dragon", "dark", "steel", "fairy"]

# Gen 2-5: attacker -> (super effective, not very effective, no effect).
_GEN2_5 = {
    "normal": ([], ["rock", "steel"], ["ghost"]),
    "fire": (["grass", "ice", "bug", "steel"], ["fire", "water", "rock", "dragon"], []),
    "water": (["fire", "ground", "rock"], ["water", "grass", "dragon"], []),
    "electric": (["water", "flying"], ["electric", "grass", "dragon"], ["ground"]),
    "grass": (["water", "ground", "rock"], ["fire", "grass", "poison", "flying", "bug", "dragon", "steel"], []),
    "ice": (["grass", "ground", "flying", "dragon"], ["fire", "water", "ice", "steel"], []),
    "fighting": (["normal", "ice", "rock", "dark", "steel"], ["poison", "flying", "psychic", "bug"], ["ghost"]),
    "poison": (["grass"], ["poison", "ground", "rock", "ghost"], ["steel"]),
    "ground": (["fire", "electric", "poison", "rock", "steel"], ["grass", "bug"], ["flying"]),
    "flying": (["grass", "fighting", "bug"], ["electric", "rock", "steel"], []),
    "psychic": (["fighting", "poison"], ["psychic", "steel"], ["dark"]),
    "bug": (["grass", "psychic", "dark"], ["fire", "fighting", "poison", "flying", "ghost", "steel"], []),
    "rock": (["fire", "ice", "flying", "bug"], ["fighting", "ground", "steel"], []),
    "ghost": (["psychic", "ghost"], ["dark", "steel"], ["normal"]),
    "dragon": (["dragon"], ["steel"], []),
    "dark": (["psychic", "ghost"], ["fighting", "dark", "steel"], []),
    "steel": (["ice", "rock"], ["fire", "water", "electric", "steel"], []),
}

# Gen 1 differences from Gen 2-5 (over the 15 Gen 1 types).
_GEN1 = {("bug", "poison"): 2.0, ("poison", "bug"): 2.0, ("ice", "fire"): 1.0, ("ghost", "psychic"): 0.0}

# Gen 6 on: Fairy, and Steel's lost resistances.
_GEN6 = {
    ("ghost", "steel"): 1.0, ("dark", "steel"): 1.0,
    ("fairy", "fighting"): 2.0, ("fairy", "dragon"): 2.0, ("fairy", "dark"): 2.0,
    ("fairy", "fire"): 0.5, ("fairy", "poison"): 0.5, ("fairy", "steel"): 0.5,
    ("fighting", "fairy"): 0.5, ("bug", "fairy"): 0.5, ("dark", "fairy"): 0.5,
    ("poison", "fairy"): 2.0, ("steel", "fairy"): 2.0, ("dragon", "fairy"): 0.0,
}


def types(era):
    if era == "gen1":
        return [t for t in _TYPES if t not in ("dark", "steel", "fairy")]
    if era == "gen2_5":
        return [t for t in _TYPES if t != "fairy"]
    if era == "gen6_plus":
        return list(_TYPES)
    raise ValueError(f"unknown type chart era {era!r}; expected one of {ERAS}")


def chart(era):
    names = types(era)
    out = {a: {d: 1.0 for d in names} for a in names}
    for a, (se, nve, immune) in _GEN2_5.items():
        if a not in out:
            continue
        for mult, ds in ((2.0, se), (0.5, nve), (0.0, immune)):
            for d in ds:
                if d in out[a]:
                    out[a][d] = mult
    deltas = _GEN1 if era == "gen1" else _GEN6 if era == "gen6_plus" else {}
    for (a, d), mult in deltas.items():
        out[a][d] = mult
    return out
