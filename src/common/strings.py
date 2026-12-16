"""Localized string tables (.STRINGS/.DLSTRINGS/.ILSTRINGS) read from the game install with fingerprint caching.

Tables are looked up in loose ``Data/Strings`` first, then inside the plugin's BA2 archives. Parsed tables are cached
under ``.cache/vanilla/`` (gitignored) keyed by ``game_fingerprint()`` so game updates regenerate them automatically.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path
import pickle
import struct
import zlib

from src.common.esp_constants import (
    BA2_ENTRY_OFFSET_POS,
    BA2_ENTRY_SIZE,
    BA2_HEADER_SIZE,
    STRINGS_ENTRY_SIZE,
    STRINGS_HEADER_SIZE,
)
from src.common.vanilla import CACHE_DIR, GAME_DATA_DIR, game_fingerprint

TABLES = {"strings": "STRINGS", "dlstrings": "DLSTRINGS", "ilstrings": "ILSTRINGS"}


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
        base = BA2_HEADER_SIZE + idx * BA2_ENTRY_SIZE
        offset, packed, unpacked = struct.unpack_from("<QII", raw, base + BA2_ENTRY_OFFSET_POS)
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
    base = STRINGS_HEADER_SIZE + count * STRINGS_ENTRY_SIZE
    out: dict[int, str] = {}
    for i in range(count):
        sid, offset = struct.unpack_from("<II", data, STRINGS_HEADER_SIZE + i * STRINGS_ENTRY_SIZE)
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
    fp, _ = game_fingerprint()
    cache_file = CACHE_DIR / f"strings_{plugin}_{lang}_{fp}.pkl"
    if cache_file.is_file():
        with cache_file.open("rb") as fh:
            return pickle.load(fh)

    merged: dict[int, str] = {}
    for table in TABLES:
        data = load_table(plugin, lang, table)
        if data is not None:
            merged.update(parse_table(data, table))

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for stale in CACHE_DIR.glob(f"strings_{plugin}_{lang}_*.pkl"):
        stale.unlink(missing_ok=True)
    with cache_file.open("wb") as fh:
        pickle.dump(merged, fh, protocol=pickle.HIGHEST_PROTOCOL)
    return merged


def localized_string(esm_name: str, string_id: int, lang: str = "en") -> str:
    """Resolve a localized string ID of a vanilla ESM (e.g. ``Fallout4.esm``) to text."""
    return string_tables(Path(esm_name).stem, lang)[string_id]
