"""Pokémon Platinum from pret/pokeplatinum, pinned: the readers for build_platinum.py.

pokeplatinum keeps most game data as JSON: ``res/pokemon/<species>/data.json`` (stats, learnsets,
evolutions), ``res/moves/<move>/data.json`` (with the Gen 4 per-move ``class``),
``res/field/maps/<map>/{header,encounters}.json``, ``res/trainers/data/<trainer>.json`` and
``res/text/*.json``. Files are read raw at the commit pinned in ``sources.lock.json`` through
``tgxdata/remote.py`` (rate-limited, cached), so a build is offline once ``fetch()`` has run.

Standard library only.
"""

import json
import sys
from pathlib import Path

try:
    from .remote import PinnedRepo
except ImportError:  # run as a script (python3 -I tools/data/tgxdata/platinum.py)
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tgxdata.remote import PinnedRepo

LOCK = Path(__file__).resolve().parent.parent / "sources.lock.json"

# Boss trainers (res/trainers/data/<id>.json); the full trainer list is a documented gap.
BOSS_TRAINER_PREFIXES = ("leader_", "elite_four_", "champion_", "rival_", "commander_", "galactic_boss_", "dawn_", "lucas_")
TEXT_BANKS = ("location_names", "ability_names", "ability_descriptions", "nature_names", "pokemon_type_names",
              "item_names", "move_names", "species_name")


# Single files the Platinum build reads (tables in C headers and sources, generated lists).
EXTRA = {
    "generated/trainers.txt", "generated/trainer_classes.txt", "include/data/trainer_class_genders.h",
    "res/text/trainer_class_names.json", "res/pokemon/move_tutors.json",
    "include/data/mart_items.h", "include/data/field/hidden_items.h", "include/constants/honey_tree.h",
    "src/overlay005/honey_tree.c", "src/overlay006/feebas_fishing.c", "src/overlay006/great_marsh_daily_encounters.c",
    "src/overlay006/trophy_garden_daily_encounters.c", "src/overlay006/swarm.c", "src/roaming_pokemon.c",
    "src/scrcmd_game_corner_prize.c", "src/scrcmd_fossil.c", "src/overlay005/scrcmd_move_tutor.c", "src/trainer_data.c",
    "generated/roaming_slots.txt", "src/underground/mining.c", "src/map_header.c", "src/overlay006/dual_slot_encounters.c", "include/constants/npc_trades.h", "src/overlay006/npc_trade.c", "src/scrcmd_shop.c",
}


def repo(offline=False, verbose=False):
    pin = json.loads(LOCK.read_text())["pokeplatinum"]
    return PinnedRepo("pret/pokeplatinum", pin["commit"], offline=offline, verbose=verbose)


def needed(paths):
    """The files a build reads, from the repository's file list."""
    out = []
    for p in paths:
        parts = p.split("/")
        if p.startswith("res/pokemon/") and len(parts) == 4 and parts[3] in ("data.json", "male_front.png", "female_front.png", "icon.png"):
            out.append(p)
        elif p.startswith("res/moves/") and len(parts) == 4 and parts[3] == "data.json":
            out.append(p)
        elif p.startswith("res/field/maps/") and len(parts) == 5 and parts[4] in ("header.json", "encounters.json", "scripts.s", "events.json"):
            out.append(p)
        elif p.startswith("res/items/data/") and p.endswith(".json"):
            out.append(p)
        elif p.startswith("res/trainers/data/"):
            out.append(p)
        elif p.startswith("res/text/") and parts[-1][:-5] in TEXT_BANKS:
            out.append(p)
        elif p.startswith(("res/npc_trades/", "res/field/maps/encounters_")) or p in EXTRA:
            out.append(p)
        elif p in ("src/field_move_tasks.c", "generated/species.txt", "generated/tutor_locations.txt",
                   "res/field/scripts/visible_items.s", "res/field/scripts/hidden_items.s"):
            out.append(p)
    return out


def fetch(verbose=True):
    """Caches every file a build needs (about 5,500 small files; resumable)."""
    r = repo(verbose=verbose)
    paths = needed(r.tree())
    n = r.get_many(paths)
    if verbose:
        print(f"pokeplatinum: {len(paths)} files, {n} fetched", file=sys.stderr)
    return r, paths


class Source:
    """Read access to the cached pokeplatinum files."""

    def __init__(self, offline=True):
        self.r = repo(offline=offline)
        self.paths = self.r.tree()

    def json(self, path):
        return self.r.json(path)

    def dirs(self, prefix, leaf):
        """Folder names under ``prefix`` that hold ``leaf``: ``dirs('res/pokemon/', 'data.json')``."""
        return sorted(p[len(prefix):-len(leaf) - 1] for p in self.paths if p.startswith(prefix) and p.endswith("/" + leaf)
                      and p.count("/") == prefix.count("/") + 1)

    def text(self, bank):
        """id → English string of a text bank (``LocationNames_Text_Route201`` → ``Route 201``)."""
        doc = self.json(f"res/text/{bank}.json")
        out = {}
        for m in doc["messages"]:
            s = m.get("en_US")
            if isinstance(s, list):
                s = "".join(s)
            out[m["id"]] = s
        return out


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    fetch()
