"""Scarlet and Violet: the pinned sources build_gen9.py reads.

There is no decompilation of a Switch game and PokeAPI has no Paldea encounter tables, so the
data comes from several pinned sources, each fetched once into ``<cache>/remote/``
(tgxdata/cachedir.py) and read offline after:

- **kwsch/PKHeX** (GPL-3.0 for its code; only its data files are read), pinned to a commit. Its
  resources are dumps of the games' own tables: Scarlet and Violet's personal table
  (``personal_sv``: stats, types, abilities, gender, egg groups, TM compatibility, forms, the
  Paldea Pokédex numbers and which species are in the game), its level-up, egg-move, reminder
  and evolution tables, the wild slots of every place (``encounter_wild_paldea``: species, form,
  levels and the times of day each can't spawn), the fixed spawns (``encounter_fixed_paldea``),
  the Tera Raid Battles of Paldea (``encounter_gem_paldea``: star rating, level and each
  encounter's weight in Scarlet and in Violet), English names, and ``Encounters9.cs``: the gifts
  and static encounters with their levels and places.
- **Bulbapedia** (CC BY-NC-SA; facts only, with credit): every place's wild Pokémon
  (``{{Catch/entry9}}``: biome, terrain, spawn weight, times of day, version, levels) and fixed
  spawns, the boss teams with their Tera Types, and the TM list with each TM's places. Every page
  is pinned by revision id and sha256 in ``gen9_bulbapedia.lock.json``; the build reads only
  those revisions.
- **PokeAPI/api-data** (BSD-3), at the commit every builder pins: moves (``past_values`` rewound
  to Scarlet and Violet), ability and item text, the TM list, and the version group's learnsets,
  the second source for learnsets.
- **domtronn/nuzlocke.data** (no licence; facts with credit): nuzlocke.app's league file
  (``leagues/sv.txt``), which names the boss battles and their nzsav ids and gives every boss
  team (the second source), and its route lists, a check of wild species.
- **PokeAPI/sprites** (pinned): front sprites (``sprites/pokemon/<id>.png``) and Scarlet and
  Violet's box icons (``versions/generation-ix/scarlet-violet/icons/<id>.png``).
- **pkmn/smogon** (MIT): the SV sets, ``data/sets/gen9.json``.

    python3 -I tools/data/tgxdata/gen9.py   # once; needs network (resumable)

Standard library only.
"""

import hashlib
import json
import struct
import sys
from pathlib import Path

if __package__:
    from .remote import PinnedRepo
    from .pokeapi import PokeAPI, tail_id
    from . import gen7
else:  # run as a script: python3 -I tools/data/tgxdata/gen9.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tgxdata.remote import PinnedRepo
    from tgxdata.pokeapi import PokeAPI, tail_id
    from tgxdata import gen7

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"
PAGES_LOCK = HERE.parent / "gen9_bulbapedia.lock.json"
VERSION_GROUP = "scarlet_violet"
API_VG = "scarlet-violet"
NATIONAL = 1025
MOVES = 919  # Scarlet and Violet with both DLCs end at Blood Moon (901) … Malignant Chain (919)
ABILITIES = 310
TMS = 171  # the base game's TM001-TM171; the DLCs add TM172-TM229
DLC_LOCATION = 132  # PKHeX's met locations from Kitakami (132) on belong to the DLCs


def lock():
    return json.loads(LOCK.read_text())


def pin():
    return lock()["gen9"]


# ------------------------------------------------------------------ PKHeX

PKHEX_RES = "PKHeX.Core/Resources/"
PKHEX_FILES = [
    "byte/personal/personal_sv", "byte/levelup/lvlmove_sv.pkl", "byte/eggmove/eggmove_sv.pkl", "byte/evolve/evos_sv.pkl",
    "byte/personal/reminder_sv.pkl",
    "legality/wild/Gen9/encounter_wild_paldea.pkl", "legality/wild/Gen9/encounter_fixed_paldea.pkl",
    "legality/wild/Gen9/encounter_gem_paldea.pkl",
    "text/other/en/text_Species_en.txt", "text/other/en/text_Moves_en.txt", "text/other/en/text_Abilities_en.txt",
    "text/other/en/text_Forms_en.txt", "text/items/text_Items_en.txt", "text/other/en/text_Natures_en.txt",
    "text/locations/gen9/text_sv_00000_en.txt",
]
PKHEX_CODE = ["PKHeX.Core/Legality/Encounters/Data/Gen9/Encounters9.cs",
              "PKHeX.Core/PersonalInfo/Info/PersonalInfo9SV.cs",
              "PKHeX.Core/Moves/MoveInfo9.cs", "PKHeX.Core/Items/ItemStorage9SV.cs"]
PERSONAL_SIZE = 0x50
# GemType: 0 default (the species' own types), 1 random, then the types in the game's order.
GEM_TYPES = ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel", "fire", "water", "grass", "electric",
             "psychic", "ice", "dragon", "dark", "fairy"]


def pkhex(offline=True):
    p = pin()["pkhex"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


class PKHeX(gen7.PKHeX):
    """Read access to the pinned PKHeX resources, for Scarlet and Violet."""

    def __init__(self, offline=True):
        self.r = pkhex(offline)

    def personal(self):
        data = self.res("byte/personal/personal_sv")
        return [data[i:i + PERSONAL_SIZE] for i in range(0, len(data), PERSONAL_SIZE)]

    def learnsets(self):
        """Level-up moves per personal index: ``[[(level, move_num)]]``, in the game's order (n u16 moves, then n level bytes)."""
        out = []
        for e in self.linker16(self.res("byte/levelup/lvlmove_sv.pkl")):
            n = len(e) // 3
            moves = struct.unpack_from(f"<{n}H", e, 0)
            out.append(list(zip(e[2 * n:3 * n], moves)))
        return out

    def egg_moves(self):
        return [list(struct.unpack_from(f"<{len(e) // 2}H", e, 0)) for e in self.linker16(self.res("byte/eggmove/eggmove_sv.pkl"))]

    def reminder(self):
        return [list(struct.unpack_from(f"<{len(e) // 2}H", e, 0)) for e in self.linker16(self.res("byte/personal/reminder_sv.pkl"))]

    def evolutions(self):
        """The evolution table per personal index: ``[(type, arg, species, form, level)]``."""
        out = []
        for e in self.linker16(self.res("byte/evolve/evos_sv.pkl")):
            out.append([(e[i], struct.unpack_from("<H", e, i + 2)[0], struct.unpack_from("<H", e, i + 4)[0], e[i + 6], e[i + 7])
                        for i in range(0, len(e), 8)])
        return out

    def wild(self):
        """Every place's wild slots: ``{location: [(species, form, min, max, time_mask)]}``, the place's own and its sub-areas'.

        A slot's time mask has a bit set for each time of day it can't spawn at (bit 0 day, 1 night, 2 evening, 3 morning)."""
        data = self.res("legality/wild/Gen9/encounter_wild_paldea.pkl")
        if data[:2] != b"sv":
            raise SystemExit("encounter_wild_paldea: not an sv linker")
        n = struct.unpack_from("<H", data, 2)[0]
        offs = struct.unpack_from(f"<{n + 1}I", data, 4)
        out = {}
        for i in range(n):
            e = data[offs[i]:offs[i + 1]]
            if len(e) < 4:
                continue
            slots = out.setdefault(e[0], [])
            for o in range(4, len(e), 8):
                sp, form, _gender, lo, hi, tmask, _ = struct.unpack_from("<HBBBBBB", e, o)
                slots.append((sp, form, lo, hi, tmask))
        return out

    def fixed(self):
        """The fixed spawns: ``[(species, form, level, tera, [locations])]``."""
        data = self.res("legality/wild/Gen9/encounter_fixed_paldea.pkl")
        out = []
        for i in range(0, len(data), 0x14):
            sp, form, level, _iv, tera = struct.unpack_from("<HBBBB", data, i)
            out.append((sp, form, level, tera, [x for x in data[i + 0x10:i + 0x14] if x]))
        return out

    def tera_raids(self):
        """Paldea's Tera Raid Battles: ``[(species, form, level, stars, weight, scarlet, violet)]``, the base raids only (no events)."""
        data = self.res("legality/wild/Gen9/encounter_gem_paldea.pkl")
        out = []
        for i in range(0, len(data), 0x18):
            sp, form, _g, _a, _iv, _sh, level = struct.unpack_from("<HBBBBBB", data, i)
            index, stars, rate = data[i + 0x11], data[i + 0x12], data[i + 0x13]
            min_s, min_v = struct.unpack_from("<hh", data, i + 0x14)
            if index == 0:
                out.append((sp, form, level, stars, rate, min_s != -1, min_v != -1))
        return out


# ------------------------------------------------------------------ Bulbapedia and nuzlocke.data

def bulbapedia(offline=True):
    return gen7.Bulbapedia(offline=offline, lock=PAGES_LOCK, fetcher="gen9.py")


NZ_FILES = ["leagues/sv.txt", "routes/sc.txt", "routes/vi.txt"]


def nzdata(offline=True):
    p = lock()["nuzlocke_data"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


league = gen7.league
route_list = gen7.route_list


# ------------------------------------------------------------------ PokeAPI, sprites, Smogon

def pokeapi(offline=True, verbose=False):
    return PokeAPI(lock()["pokeapi"]["commit"], offline=offline, verbose=verbose)


def sprites(offline=True):
    p = pin()["pokeapi_sprites"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


def sprite_paths(ids):
    out = []
    for i in ids:
        out += [f"sprites/pokemon/{i}.png", f"sprites/pokemon/versions/generation-ix/scarlet-violet/icons/{i}.png"]
    return out


def pokeapi_paths(api):
    """The PokeAPI files the build reads, as far as they are known without reading any first."""
    paths = [api.path("item"), api.path("move"), api.path("pokemon"), api.path("version-group")]
    paths += [api.path("move", i) for i in range(1, MOVES + 1)]
    paths += [api.path("ability", i) for i in range(1, ABILITIES + 1)]
    paths += [api.path("pokemon", i) for i in range(1, NATIONAL + 1)]
    return paths


def pokeapi_second_paths(api, form_ids):
    """Files known once the first are cached: version groups, machines, items and form records."""
    paths = [api.path("version-group", tail_id(r["url"])) for r in api.repo.json(api.path("version-group"))["results"]]
    for i in range(1, MOVES + 1):
        for m in api.repo.json(api.path("move", i)).get("machines", []):
            if m["version_group"]["name"] == API_VG:
                paths.append(api.path("machine", tail_id(m["machine"]["url"])))
    for r in api.repo.json(api.path("item"))["results"]:
        paths.append(api.path("item", tail_id(r["url"])))
    paths += [api.path("pokemon", i) for i in form_ids]
    return paths


def smogon(offline=True):
    p = pin()["smogon_sets"]
    r = PinnedRepo("pkmn/smogon", p["commit"], offline=offline)
    data = r.get(p["path"])
    got = hashlib.sha256(data).hexdigest()
    if got != p["sha256"]:
        raise SystemExit(f"smogon gen9.json sha256 {got} does not match the lock")
    return json.loads(data)


def fetch(verbose=True):
    """Caches every file a build needs (resumable)."""
    from tgxdata import gen9_curated as C
    r = pkhex(offline=False)
    r.get_many([PKHEX_RES + p for p in PKHEX_FILES] + PKHEX_CODE, missing_ok=False)
    nz = nzdata(offline=False)
    nz.get_many(NZ_FILES, missing_ok=False)
    bp = bulbapedia(offline=False)
    n = bp.fetch(C.bulbapedia_pages())
    if verbose:
        print(f"Bulbapedia: {len(bp.pins)} pages pinned, {n} new", file=sys.stderr)
    api = pokeapi(offline=False, verbose=verbose)
    api.repo.get_many(pokeapi_paths(api))
    form_ids = [api.id_of("pokemon", name) for name in C.POKEAPI_FORMS.values()]
    api.repo.get_many(pokeapi_second_paths(api, form_ids))
    sp = sprites(offline=False)
    sp.get_many(sprite_paths(list(range(1, NATIONAL + 1)) + form_ids), missing_ok=True)
    smogon(offline=False)


if __name__ == "__main__":
    fetch()
