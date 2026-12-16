"""Sword and Shield: the pinned sources build_gen8.py reads.

There is no decompilation of a Switch game, so the data comes from several pinned sources, each
fetched once into ``<cache>/remote/`` (tgxdata/cachedir.py) and read offline after:

- **kwsch/PKHeX** (GPL-3.0 for its code; only its data files are read), pinned to a commit. Its
  resources are dumps of the games' own tables: Sword and Shield's personal table
  (``personal_swsh``: stats, types, abilities, items, gender, egg groups, TM, TR and type-tutor
  compatibility, forms, the Galar Pokédex numbers and which species are in the game), its level-up
  and egg-move tables and its evolution table, the wild slots of each version (``encounter_sw_symbol``,
  ``_hidden`` and the Shield ones: species, form, levels and weather per place; read as a
  cross-check of PokeAPI's tables), English names, and ``Encounters8.cs``: the gifts, static
  encounters and the Wild Area's strong wanderers with their levels, places and weather.
- **PokeAPI/api-data** (BSD-3), at the commit every builder pins: each Galar place's wild tables
  for both versions, with their method (overworld, random grass encounter, wanderer, water, flying,
  fishing, berry tree), weather and rate; the Max Raid dens' pools by star rating and rarity; the
  gifts, statics and in-game trades; moves (``past_values`` rewound to Sword and Shield), ability
  and item text, the TM and TR lists, and the version group's learnsets, the second source for
  learnsets.
- **Bulbapedia** (CC BY-NC-SA; facts only, with credit): the boss teams (gym leaders, Hop, Bede,
  Marnie, the Champion Cup, Rose, Oleana, Leon), the TM and TR lists with their places, and the
  pages that state the gates (Wild Area, Rotom Bike, Fishing Rod, Max Raid Battle). Every page is
  pinned by revision id and sha256 in ``gen8_bulbapedia.lock.json``; the build reads only those
  revisions.
- **domtronn/nuzlocke.data** (no licence; facts with credit): nuzlocke.app's league file
  (``leagues/swsh.txt``), which names the boss battles, their order and nzsav ids and gives every
  boss team (the second source), and its route lists, a further check of wild species.
- **PokeAPI/sprites** (pinned): front sprites (``sprites/pokemon/<id>.png``) and Sword and Shield's
  box icons (``versions/generation-viii/sword-shield/icons/<id>.png``).
- **pkmn/smogon** (MIT): the SS sets, ``data/sets/gen8.json``.

    python3 -I tools/data/tgxdata/gen8.py   # once; needs network (resumable)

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
else:  # run as a script: python3 -I tools/data/tgxdata/gen8.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tgxdata.remote import PinnedRepo
    from tgxdata.pokeapi import PokeAPI, tail_id
    from tgxdata import gen7

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent / "sources.lock.json"
PAGES_LOCK = HERE.parent / "gen8_bulbapedia.lock.json"
VERSIONS = {"sword": "sword", "shield": "shield"}
VERSION_GROUP = "sword_shield"
API_VG = "sword-shield"
REGION = 8  # PokeAPI's region id for Galar
NATIONAL = 898
MOVES = 826
ABILITIES = 267
MAX_ITEM = 1607  # the last item of Sword and Shield (version 1.3); PKHeX's list goes on into later games


def lock():
    return json.loads(LOCK.read_text())


def pin():
    return lock()["gen8"]


# ------------------------------------------------------------------ PKHeX

PKHEX_RES = "PKHeX.Core/Resources/"
PKHEX_FILES = [
    "byte/personal/personal_swsh", "byte/levelup/lvlmove_swsh.pkl", "byte/eggmove/eggmove_swsh.pkl", "byte/evolve/evos_ss.pkl",
    "legality/wild/Gen8/encounter_sw_symbol.pkl", "legality/wild/Gen8/encounter_sw_hidden.pkl",
    "legality/wild/Gen8/encounter_sh_symbol.pkl", "legality/wild/Gen8/encounter_sh_hidden.pkl",
    "text/other/en/text_Species_en.txt", "text/other/en/text_Moves_en.txt", "text/other/en/text_Abilities_en.txt",
    "text/other/en/text_Forms_en.txt", "text/items/text_Items_en.txt", "text/other/en/text_Natures_en.txt",
    "text/locations/gen8/text_swsh_00000_en.txt", "legality/gen8/text_tradeswsh_en.txt",
]
PKHEX_CODE = ["PKHeX.Core/Legality/Encounters/Data/Gen8/Encounters8.cs",
              "PKHeX.Core/PersonalInfo/Info/PersonalInfo8SWSH.cs",
              "PKHeX.Core/Legality/Encounters/Templates/Gen8/AreaWeather8.cs",
              "PKHeX.Core/Legality/Encounters/Templates/Gen8/SlotType8.cs"]
PERSONAL_SIZE = 0xB0
# AreaWeather8's flags, in bit order, as the contract's weather ids.
WEATHER_BITS = ["normal", "overcast", "raining", "thunderstorm", "intense_sun", "snowing", "snowstorm", "sandstorm", "fog"]
# SlotType8, as the contract's methods (the hidden tables are the grass, the symbol ones the overworld).
SLOT_TYPES = ["overworld", "overworld", "overworld", "land", "land", "overworld_water", "overworld_water", "overworld_flying",
              "overworld_flying", "overworld_ground", "overworld_ground", "overworld_water", "fishing", "inaccessible"]


def pkhex(offline=True):
    p = pin()["pkhex"]
    return PinnedRepo(p["repo"], p["commit"], offline=offline)


class PKHeX(gen7.PKHeX):
    """Read access to the pinned PKHeX resources, for Sword and Shield."""

    def __init__(self, offline=True):
        self.r = pkhex(offline)

    def personal(self):
        data = self.res("byte/personal/personal_swsh")
        return [data[i:i + PERSONAL_SIZE] for i in range(0, len(data), PERSONAL_SIZE)]

    def learnsets(self):
        """Level-up moves per personal index: ``[[(level, move_num)]]``, in the game's order."""
        out = []
        for e in self.linker16(self.res("byte/levelup/lvlmove_swsh.pkl")):
            n = len(e) // 3
            moves = struct.unpack_from(f"<{n}H", e, 0)
            out.append(list(zip(e[2 * n:3 * n], moves)))
        return out

    def egg_moves(self):
        return [list(struct.unpack_from(f"<{len(e) // 2}H", e, 0)) for e in self.linker16(self.res("byte/eggmove/eggmove_swsh.pkl"))]

    def evolutions(self):
        """The evolution table per personal index: ``[(type, arg, species, form, level)]``."""
        out = []
        for e in self.linker16(self.res("byte/evolve/evos_ss.pkl")):
            out.append([(e[i], struct.unpack_from("<H", e, i + 2)[0], struct.unpack_from("<H", e, i + 4)[0], e[i + 6], e[i + 7])
                        for i in range(0, len(e), 8)])
        return out

    def wild(self, version):
        """A version's wild slots: ``[(location, method, [weather], [(species, form, min, max)])]``, symbol tables then hidden."""
        code = {"sword": "sw", "shield": "sh"}[version]
        out = []
        for kind in ("symbol", "hidden"):
            for e in self.linker32(self.res(f"legality/wild/Gen8/encounter_{code}_{kind}.pkl")):
                if not e:  # an empty entry in the linker
                    continue
                loc, count = e[0], e[1]
                ofs, read = 2, 0
                while read < count:
                    flags, lo, hi, n, typ = struct.unpack_from("<HBBBB", e, ofs)
                    ofs += 6
                    slots = []
                    for _ in range(n):
                        sp = struct.unpack_from("<H", e, ofs)[0]
                        slots.append((sp & 0x3FF, sp >> 11, lo, hi))
                        ofs += 2
                    read += n
                    weather = [w for i, w in enumerate(WEATHER_BITS) if flags & (1 << i)]
                    if flags & (1 << 9):
                        weather.append("berry_tree")
                    if flags & (1 << 10):
                        weather.append("fishing")
                    out.append((loc, SLOT_TYPES[typ], weather, slots))
        return out


# ------------------------------------------------------------------ Bulbapedia and nuzlocke.data

def bulbapedia(offline=True):
    return gen7.Bulbapedia(offline=offline, lock=PAGES_LOCK, fetcher="gen8.py")


NZ_FILES = ["leagues/swsh.txt"]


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
        out += [f"sprites/pokemon/{i}.png", f"sprites/pokemon/versions/generation-viii/sword-shield/icons/{i}.png"]
    return out


def places(api):
    """Galar's PokeAPI locations and their areas: ``[(location id, location record, [area records])]``."""
    out = []
    for l in api.resource("region", REGION)["locations"]:
        loc = api.resource("location", tail_id(l["url"]))
        out.append((tail_id(l["url"]), loc, [api.resource("location-area", tail_id(a["url"])) for a in loc["areas"]]))
    return out


def pokeapi_paths(api):
    """The PokeAPI files the build reads, as far as they are known without reading any first."""
    paths = [api.path("item"), api.path("move"), api.path("pokemon"), api.path("version-group"), api.path("region", REGION)]
    paths += [api.path("move", i) for i in range(1, MOVES + 1)]
    paths += [api.path("ability", i) for i in range(1, ABILITIES + 1)]
    paths += [api.path("pokemon", i) for i in range(1, NATIONAL + 1)]
    return paths


def pokeapi_second_paths(api, form_ids):
    """Files known once the first are cached: places, version groups, machines, items and form records."""
    paths = [api.path("version-group", tail_id(r["url"])) for r in api.repo.json(api.path("version-group"))["results"]]
    for l in api.resource("region", REGION)["locations"]:
        paths.append(api.path("location", tail_id(l["url"])))
    for i in range(1, MOVES + 1):
        for m in api.repo.json(api.path("move", i)).get("machines", []):
            if m["version_group"]["name"] == API_VG:
                paths.append(api.path("machine", tail_id(m["machine"]["url"])))
    for r in api.repo.json(api.path("item"))["results"]:
        paths.append(api.path("item", tail_id(r["url"])))
    paths += [api.path("pokemon", i) for i in form_ids]
    return paths


def pokeapi_area_paths(api):
    paths = []
    for l in api.resource("region", REGION)["locations"]:
        for a in api.resource("location", tail_id(l["url"]))["areas"]:
            paths.append(api.path("location-area", tail_id(a["url"])))
    return paths


def smogon(offline=True):
    p = pin()["smogon_sets"]
    r = PinnedRepo("pkmn/smogon", p["commit"], offline=offline)
    data = r.get(p["path"])
    got = hashlib.sha256(data).hexdigest()
    if got != p["sha256"]:
        raise SystemExit(f"smogon gen8.json sha256 {got} does not match the lock")
    return json.loads(data)


def fetch(verbose=True):
    """Caches every file a build needs (resumable)."""
    from tgxdata import gen8_curated as C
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
    api.repo.get_many(pokeapi_area_paths(api))
    sp = sprites(offline=False)
    sp.get_many(sprite_paths(list(range(1, NATIONAL + 1)) + form_ids))
    smogon(offline=False)


if __name__ == "__main__":
    fetch()
