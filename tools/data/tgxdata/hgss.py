"""HeartGold and SoulSilver from pret/pokeheartgold, pinned: the readers for build_hgss.py.

pokeheartgold keeps much of its data as JSON: ``files/fielddata/encountdata/gs_enc_data.json``
(wild tables with ``HEARTGOLD``/``SOULSILVER`` branches), ``files/poketool/personal/personal.json``
and ``evo.json`` (species), ``files/poketool/trainer/trainers.json`` (every trainer, in id order),
``files/arc/headbutt.json``, ``safari_enc.json``, ``files/data/mushi/mushi_encount.csv`` (the
Bug-Catching Contest), ``files/fielddata/wazaoshie/waza_oshie.json`` (tutors), the map events
(``files/fielddata/eventdata/zone_event/*.json``), the scripts (``files/fielddata/script/scr_seq/*.s``)
and the text banks (``files/msgdata/msg/*.json``). Move data, level-up learnsets and egg moves are
still binary NARCs (``waza_tbl.narc``, ``wotbl.narc``, ``kowaza.narc``); ``narc()`` reads them.

Files are read raw at the commit pinned in ``sources.lock.json`` through ``tgxdata/remote.py``
(rate-limited, cached), so a build is offline once ``fetch()`` has run. Standard library only.
"""

import json
import re
import struct
import sys
from pathlib import Path

if __package__:
    from .remote import PinnedRepo
else:  # run as a script: python3 -I tools/data/tgxdata/hgss.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tgxdata.remote import PinnedRepo

LOCK = Path(__file__).resolve().parent.parent / "sources.lock.json"

EXTRA = {
    "files/fielddata/encountdata/gs_enc_data.json", "files/poketool/personal/personal.json", "files/poketool/personal/evo.json",
    "files/poketool/trainer/trainers.json", "files/arc/headbutt.json", "files/arc/safari_enc.json", "files/data/mushi/mushi_encount.csv",
    "files/fielddata/wazaoshie/waza_oshie.json", "files/itemtool/itemdata/item_data.csv", "files/poketool/personal/wotbl.narc",
    "files/poketool/waza/waza_tbl.narc", "files/data/kowaza.narc", "src/data/map_headers.h", "include/encounter_tables_narc.h",
    "include/constants/maps.h", "include/constants/map_sections.h", "include/constants/items.h", "include/constants/moves.h",
    "include/constants/species.h", "include/constants/abilities.h", "include/constants/trainers.h", "include/constants/trainer_class.h",
    "include/constants/flags.h", "include/constants/vars.h", "src/field/encounter_check.c", "src/field/headbutt.c", "src/trainer_data.c",
    "src/roamer.c", "src/field_roamer.c", "include/constants/roamer.h", "src/npc_trade.c", "include/constants/npc_trade.h",
    "src/overlay_bug_contest.c", "src/safari_zone.c", "src/scrcmd_mart.c", "src/field/scrcmd_move_tutor.c",
    "src/data/fieldmap/hidden_items.h", "include/constants/radio_station.h", "src/field_move.c", "src/data/trainer_class_genders.h",
    "src/data/npc_trade.h", "src/data/mart_items.h", "src/scrcmd_dppl_prizes.c", "src/scrcmd_9.c", "src/scrcmd_20.c",
    "include/constants/pokewalker_courses.h", "src/pokewalker.c", "files/poketool/trainer/trdata.json.txt",
    "src/data/npc_trade.json", "files/application/zukanlist/zkn_data/zukan_data.json", "src/unk_02097F6C.c",
    "src/scrcmd_c.c", "src/data/map_sections.h", "src/item.c", "include/constants/hidden_items.h",
    "include/constants/std_script.h", "src/script_manager.c", "files/a/1/1/2", "include/npc_trade.h", "src/field/rock_smash_item.c",
}


def repo(offline=False, verbose=False):
    pin = json.loads(LOCK.read_text())["pokeheartgold"]
    return PinnedRepo("pret/pokeheartgold", pin["commit"], offline=offline, verbose=verbose)


def needed(paths):
    """The files a build reads, from the repository's file list."""
    out = []
    for p in paths:
        if p in EXTRA:
            out.append(p)
        elif p.startswith("files/msgdata/msg/") and p.endswith(".json"):
            out.append(p)
        elif p.startswith("files/fielddata/script/scr_seq/") and p.endswith(".s"):
            out.append(p)
        elif p.startswith("files/fielddata/eventdata/zone_event/") and p.endswith(".json"):
            out.append(p)
        elif re.fullmatch(r"files/poketool/pokegra/pokegra/\d{4}/(male|female)/front\.png", p):
            out.append(p)
        elif re.fullmatch(r"files/poketool/icongra/poke_icon/poke_icon_\d+\.png", p):
            out.append(p)
        elif p.startswith(("src/data/", "include/constants/")) and re.search(r"(mart|trade|prize|tutor|roam|walker|safari|headbutt|bug)", p):
            out.append(p)
    return out


def fetch(verbose=True):
    """Caches every file a build needs (about 5,000 small files; resumable)."""
    r = repo(verbose=verbose)
    paths = needed(r.tree())
    n = r.get_many(paths)
    if verbose:
        print(f"pokeheartgold: {len(paths)} files, {n} fetched", file=sys.stderr)
    return r, paths


def narc(data):
    """The member files of a Nitro archive (NARC): BTAF gives each file's span inside GMIF."""
    if data[:4] != b"NARC":
        raise ValueError("not a NARC")
    off = struct.unpack_from("<H", data, 12)[0]
    blocks = {}
    for _ in range(struct.unpack_from("<H", data, 14)[0]):
        tag, size = data[off:off + 4], struct.unpack_from("<I", data, off + 4)[0]
        blocks[tag] = (off, size)
        off += size
    btaf, _ = blocks[b"BTAF"]
    gmif, _ = blocks[b"GMIF"]
    n = struct.unpack_from("<H", data, btaf + 8)[0]
    out = []
    for i in range(n):
        start, end = struct.unpack_from("<II", data, btaf + 12 + 8 * i)
        out.append(data[gmif + 8 + start:gmif + 8 + end])
    return out


class Source:
    """Read access to the cached pokeheartgold files."""

    def __init__(self, offline=True):
        self.r = repo(offline=offline)
        self.paths = self.r.tree()
        self.path_set = set(self.paths)

    def has(self, path):
        return path in self.path_set

    def json(self, path):
        return self.r.json(path)

    def text(self, path):
        return self.r.read_text(path)

    def msg(self, bank):
        """The English strings of text bank ``bank`` (a number), in order."""
        name = next(p for p in self.paths if re.fullmatch(rf"files/msgdata/msg/msg_{bank:04d}(_\w+)?\.json", p))
        out = []
        for m in self.json(name)["messages"]:
            s = m.get("en_US")
            if isinstance(s, list):
                s = "".join(s)
            out.append(s)
        return out

    def narc(self, path):
        return narc(self.r.get(path))


if __name__ == "__main__":
    fetch()
