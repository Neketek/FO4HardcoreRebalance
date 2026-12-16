"""Localized string tables (.STRINGS/.DLSTRINGS/.ILSTRINGS) read straight from the game install.

Tables are looked up in loose ``Data/Strings`` first, then inside the plugin's BA2 archives. Nothing is written to disk.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path
import struct
import zlib

from src.common.vanilla import GAME_DATA_DIR

TABLES = {"strings": "STRINGS", "dlstrings": "DLSTRINGS", "ilstrings": "ILSTRINGS"}
BA2_ENTRY_SIZE = 36


def read_ba2_file(ba2: Path, inner_name: str) -> bytes | None:
    """Extract one file (case-insensitive inner path) from a general (GNRL) BA2 archive."""
    raw = ba2.read_bytes()
    magic, _version, kind, count, name_table = struct.unpack_from("<4sI4sIQ", raw, 0)
    assert magic == b"BTDX" and kind == b"GNRL", f"{ba2.name}: not a GNRL BA2"
    names, pos = [], name_table
    for _ in range(count):
        (length,) = struct.unpack_from("<H", raw, pos)
        names.append(raw[pos + 2 : pos + 2 + length].decode("latin1").replace("/", "\\").lower())
        pos += 2 + length
    wanted = inner_name.replace("/", "\\").lower()
    for idx, name in enumerate(names):
        if name != wanted:
            continue
        base = 24 + idx * BA2_ENTRY_SIZE
        offset, packed, unpacked = struct.unpack_from("<QII", raw, base + 16)
        data = raw[offset : offset + (packed or unpacked)]
        return zlib.decompress(data) if packed else data
    return None


def load_table(plugin: str, lang: str, table: str, ba2: Path | None = None) -> bytes | None:
    """Raw string table bytes for ``<plugin>_<lang>.<TABLE>``; searches loose files, then the given/default BA2s."""
    file_name = f"{plugin}_{lang}.{TABLES[table]}"
    loose = GAME_DATA_DIR / "Strings" / file_name
    if loose.is_file():
        return loose.read_bytes()
    candidates = [ba2] if ba2 else [GAME_DATA_DIR / "Fallout4 - Interface.ba2", GAME_DATA_DIR / f"{plugin} - Main.ba2"]
    for archive in candidates:
        if archive.is_file() and (data := read_ba2_file(archive, f"Strings\\{file_name}")) is not None:
            return data
    return None


def parse_table(data: bytes, table: str) -> dict[int, str]:
    count, _data_size = struct.unpack_from("<II", data, 0)
    base = 8 + count * 8
    out: dict[int, str] = {}
    for i in range(count):
        sid, offset = struct.unpack_from("<II", data, 8 + i * 8)
        pos = base + offset
        if table == "strings":
            end = data.index(b"\x00", pos)
        else:
            (length,) = struct.unpack_from("<I", data, pos)
            pos += 4
            end = pos + length - 1
        out[sid] = data[pos:end].decode("utf-8", errors="replace")
    return out


@cache
def string_tables(plugin: str, lang: str = "en") -> dict[int, str]:
    """All localized strings of a plugin (e.g. ``Fallout4``, ``DLCCoast``) merged across the three tables."""
    merged: dict[int, str] = {}
    for table in TABLES:
        data = load_table(plugin, lang, table)
        if data is not None:
            merged.update(parse_table(data, table))
    return merged


def localized_string(esm_name: str, string_id: int, lang: str = "en") -> str:
    """Resolve a localized string ID of a vanilla ESM (e.g. ``Fallout4.esm``) to text."""
    return string_tables(Path(esm_name).stem, lang)[string_id]
