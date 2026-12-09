"""FRLG front sprites and menu icons, re-encoded as small indexed PNGs.

The decomp's graphics/pokemon/<name>/front.png are 64x64 4-bit indexed PNGs whose
palette index 0 is the transparent background. icon.png is two stacked 32x32
animation frames using one of three shared icon palettes. We output:

  front/<species>.png  64x64, the species' normal palette, index 0 transparent
  icon/<species>.png   32x32 (first frame), its icon palette, index 0 transparent

stdlib only (zlib + struct).
"""

import re
import struct
import zlib
from pathlib import Path


def _chunks(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    i = 8
    while i < len(data):
        n, t = struct.unpack(">I4s", data[i:i + 8])
        yield t, data[i + 8:i + 8 + n]
        i += 12 + n


def read_indexed(path):
    data = Path(path).read_bytes()
    idat = b""
    plte = None
    for t, body in _chunks(data):
        if t == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
        elif t == b"PLTE":
            plte = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif t == b"IDAT":
            idat += body
    assert ctype == 3, f"{path}: not indexed"
    raw = zlib.decompress(idat)
    stride = (w * depth + 7) // 8
    bpp = 1
    rows, prev = [], bytearray(stride)
    pos = 0
    for _ in range(h):
        f = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 0xFF
            elif f == 2:
                line[x] = (line[x] + b) & 0xFF
            elif f == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 0xFF
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 0xFF
        rows.append(bytes(line))
        prev = line
    # unpack to one index per pixel
    px = []
    for r in rows:
        out = []
        for byte in r:
            if depth == 4:
                out += [byte >> 4, byte & 0xF]
            elif depth == 8:
                out.append(byte)
            else:
                raise ValueError(depth)
        px.append(out[:w])
    return w, h, px, plte


def write_indexed(path, w, h, px, palette):
    """Write a 4-bit indexed PNG with index 0 transparent."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        row = px[y]
        for x in range(0, w, 2):
            raw.append((row[x] << 4) | (row[x + 1] if x + 1 < w else 0))

    def chunk(t, body):
        return struct.pack(">I", len(body)) + t + body + struct.pack(">I", zlib.crc32(t + body) & 0xFFFFFFFF)

    pal = palette[:16] + [(0, 0, 0)] * (16 - len(palette[:16]))
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 4, 3, 0, 0, 0))
    data += chunk(b"PLTE", b"".join(bytes(c) for c in pal))
    data += chunk(b"tRNS", b"\x00")
    data += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += chunk(b"IEND", b"")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(data)


def read_jasc(path):
    lines = Path(path).read_text().split()
    # JASC-PAL\n0100\n16\nR G B ...
    n = int(lines[2])
    vals = [int(x) for x in lines[3:3 + n * 3]]
    return [tuple(vals[i:i + 3]) for i in range(0, n * 3, 3)]


def _resolve(root, rel, ext):
    """'graphics/pokemon/x/front.4bpp.lz' -> existing .png/.pal path."""
    base = re.sub(r"\.(4bpp|gbapal)(\.lz)?$", "", rel)
    p = Path(root) / f"{base}.{ext}"
    if p.exists():
        return p
    alt = Path(root) / Path(base).parent / "normal" / f"{Path(base).name}.{ext}"   # castform
    if alt.exists():
        return alt
    raise FileNotFoundError(p)


def build_sprites(d, species_consts, out_dir):
    """Write front + icon PNGs for every species. Returns {species_id: {front, icon}} relative to out_dir.

    Paths are resolved through the decomp's own tables (front_pic_table.h,
    palette_table.h, gMonIconTable) after version preprocessing, so
    version-specific art (LeafGreen's Defense Forme Deoxys) is picked up.
    """
    root = d.root
    gfx = d.read("src/data/graphics/pokemon.h")
    sym_path = {m.group(1): m.group(2) for m in re.finditer(r"const u\d+ (\w+)\[\]\s*=\s*INCBIN_U\d+\(\s*\"([^\"]+)\"", gfx)}
    # Deoxys: the game shows the version's forme, stored as the 2nd frame / 2nd icon file.
    last_path = {m.group(1): m.group(2) for m in re.finditer(r"const u\d+ (\w+)\[\]\s*=\s*INCBIN_U\d+\([^)]*\"([^\"]+)\"\s*\)", gfx)}
    front_tbl = dict(re.findall(r"SPECIES_SPRITE\((\w+),\s*(\w+)\)", d.read("src/data/pokemon_graphics/front_pic_table.h")))
    pal_tbl = dict(re.findall(r"SPECIES_PAL\((\w+),\s*(\w+)\)", d.read("src/data/pokemon_graphics/palette_table.h")))
    icon_text = d.read("src/pokemon_icon.c")
    icon_tbl = dict(re.findall(r"\[SPECIES_(\w+)\]\s*=\s*(gMonIcon_\w+)", icon_text))
    icon_idx = {}
    for m in re.finditer(r"\[(SPECIES_\w+)\]\s*=\s*(\d+)", icon_text[icon_text.index("gMonIconPaletteIndices"):]):
        icon_idx.setdefault(m.group(1), int(m.group(2)))
    icon_pals = [read_jasc(root / f"graphics/pokemon/icon_palettes/icon_palette_{i}.pal") for i in range(3)]
    out = {}
    for const in species_consts:
        name = const[len("SPECIES_"):]
        sid = name.lower()
        w, h, px, _ = read_indexed(_resolve(root, sym_path[front_tbl[name]], "png"))
        pal = read_jasc(_resolve(root, sym_path[pal_tbl[name]], "pal"))
        # castform's sheet stacks 4 forms; keep the first 64x64 frame
        frame = px[64:128] if name == "DEOXYS" else px[:64]
        write_indexed(Path(out_dir) / "front" / f"{sid}.png", 64, 64, frame, pal)
        icon_src = last_path if name == "DEOXYS" else sym_path
        iw, ih, ipx, _ = read_indexed(_resolve(root, icon_src[icon_tbl[name]], "png"))
        write_indexed(Path(out_dir) / "icon" / f"{sid}.png", 32, 32, ipx[:32], icon_pals[icon_idx.get(const, 0)])
        out[sid] = {"front": f"front/{sid}.png", "icon": f"icon/{sid}.png"}
    return out
