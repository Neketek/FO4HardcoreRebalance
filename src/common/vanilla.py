"""On-demand readers for vanilla Fallout 4 ESM data.

The game install (``FO4_DATA_DIR``) is a hard requirement for building plugins that transform vanilla records
(perks, body parts, vehicles). Data is parsed in-process when requested and never written to disk.
"""

from __future__ import annotations

from collections.abc import Iterator
from functools import cache
import mmap
import os
from pathlib import Path
import struct
from typing import Any
import zlib

from src.common.esp import COMPRESSED_FLAG, RECORD_HEADER_SIZE, iter_subs

GAME_DATA_DIR = Path(os.environ.get("FO4_DATA_DIR", r"D:\Modding\StockGame\Fallout 4\Data"))
ESMS = ("Fallout4.esm", "DLCRobot.esm", "DLCCoast.esm", "DLCNukaWorld.esm")


def iter_group_records(esm_path: Path, label: str) -> Iterator[tuple[int, int, int, bytes]]:
    """Yield (flags, raw_formid, version, decompressed_body) for each record of a top-level GRUP."""
    wanted = label.encode("latin1")
    with esm_path.open("rb") as fh, mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as raw:
        assert raw[:4] == b"TES4", f"{esm_path} is not an ESM/ESP"
        pos = RECORD_HEADER_SIZE + struct.unpack_from("<I", raw, 4)[0]
        while pos + RECORD_HEADER_SIZE <= len(raw):
            size = struct.unpack_from("<I", raw, pos + 4)[0]
            if raw[pos : pos + 4] != b"GRUP":
                pos += RECORD_HEADER_SIZE + size
                continue
            if raw[pos + 8 : pos + 12] == wanted:
                cursor, end = pos + RECORD_HEADER_SIZE, pos + size
                while cursor + RECORD_HEADER_SIZE <= end:
                    rsize = struct.unpack_from("<I", raw, cursor + 4)[0]
                    flags, fid, _, version, _ = struct.unpack_from("<IIIHH", raw, cursor + 8)
                    body = bytes(raw[cursor + RECORD_HEADER_SIZE : cursor + RECORD_HEADER_SIZE + rsize])
                    if flags & COMPRESSED_FLAG:
                        body = zlib.decompress(body[4:])
                    yield flags & ~COMPRESSED_FLAG, fid, version, body
                    cursor += RECORD_HEADER_SIZE + rsize
            pos += size


def resolve_formid(raw_fid: int, esm_idx: int) -> int:
    """Map a record FormID to the plugin-index space used by NHWR/NHHR plugin masters."""
    top = (raw_fid >> 24) & 0xFF
    local = raw_fid & 0xFFFFFF
    return local if esm_idx == 0 or top == 0 else (esm_idx << 24) | local


@cache
def vanilla_records(label: str) -> list[dict[str, Any]]:
    """All vanilla + DLC records of one signature (``PERK``, ``BPTD``, ``MSTT``, ...), parsed on demand."""
    out: list[dict[str, Any]] = []
    for esm_idx, esm in enumerate(ESMS):
        esm_path = GAME_DATA_DIR / esm
        if not esm_path.is_file():
            raise FileNotFoundError(f"{esm_path} not found - set FO4_DATA_DIR to your Fallout 4 Data folder")
        for flags, raw_fid, version, body in iter_group_records(esm_path, label):
            subs = list(iter_subs(body))
            edid = next((d.rstrip(b"\x00").decode("latin1") for t, d in subs if t == "EDID"), "")
            out.append(
                {
                    "esm": esm,
                    "esm_idx": esm_idx,
                    "fid": resolve_formid(raw_fid, esm_idx),
                    "flags": flags,
                    "ver": version,
                    "edid": edid,
                    "subs": subs,
                }
            )
    return out
