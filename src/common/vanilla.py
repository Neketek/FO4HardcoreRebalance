"""On-demand readers for vanilla Fallout 4 ESM data with fingerprint-keyed local caching.

The game install (``FO4_DATA_DIR``) is required for building plugins that transform vanilla records (perks, body parts,
vehicles, chems, enchantments). Parsed records are cached under ``.cache/vanilla/`` (gitignored) keyed by a fingerprint
of the installed ESM headers and file sizes, so any game update (e.g. OG 1.10.163 -> Next-Gen / AE) automatically
invalidates stale caches and re-parses the new game files.
"""

from __future__ import annotations

from collections.abc import Iterator
from functools import cache
import hashlib
import mmap
import os
from pathlib import Path
import pickle
import shutil
import struct
from typing import Any
import zlib

from src.common.esp import iter_subs
from src.common.esp_constants import (
    COMPRESSED_FLAG,
    FORMID_LOCAL_MASK,
    FORMID_MASTER_MASK,
    FORMID_MASTER_SHIFT,
    RECORD_HEADER_SIZE,
)
from src.common.paths import REPO_ROOT

GAME_DATA_DIR = Path(os.environ.get("FO4_DATA_DIR", r"D:\Modding\StockGame\Fallout 4\Data"))
ESMS = ("Fallout4.esm", "DLCRobot.esm", "DLCCoast.esm", "DLCNukaWorld.esm")
CACHE_DIR = REPO_ROOT / ".cache" / "vanilla"

_GROUP_LABEL_OFFSET = 8
_GROUP_LABEL_END = 12
_RECORD_FLAGS_OFFSET = 8


@cache
def game_fingerprint() -> tuple[str, dict[str, tuple[int, float, int]]]:
    """Return ``(short_sha256, {esm_name: (file_size, hedr_ver, hedr_num_records)})`` for the installed game.

    Changes whenever any base/DLC ESM changes size or header record count (e.g. OG vs Next-Gen / AE).
    """
    hasher = hashlib.sha256()
    details: dict[str, tuple[int, float, int]] = {}
    for esm in ESMS:
        esm_path = GAME_DATA_DIR / esm
        if not esm_path.is_file():
            raise FileNotFoundError(f"{esm_path} not found - set FO4_DATA_DIR to your Fallout 4 Data folder")
        size = esm_path.stat().st_size
        with esm_path.open("rb") as fh:
            head = fh.read(RECORD_HEADER_SIZE + 64)
        assert head[:4] == b"TES4", f"{esm_path} is not an ESM/ESP"
        hedr_ver, hedr_count = 0.0, 0
        if head[RECORD_HEADER_SIZE : RECORD_HEADER_SIZE + 4] == b"HEDR":
            hedr_ver, hedr_count, _ = struct.unpack_from("<fII", head, RECORD_HEADER_SIZE + 6)
        details[esm] = (size, round(hedr_ver, 3), hedr_count)
        hasher.update(f"{esm}:{size}:{hedr_ver:.4f}:{hedr_count}\n".encode())
    return hasher.hexdigest()[:16], details


def clear_vanilla_cache() -> int:
    """Delete all cached vanilla pickles and clear in-memory caches. Returns count of removed files."""
    removed = 0
    if CACHE_DIR.is_dir():
        removed = sum(1 for p in CACHE_DIR.rglob("*") if p.is_file())
        shutil.rmtree(CACHE_DIR)
    game_fingerprint.cache_clear()
    vanilla_records.cache_clear()
    _vanilla_index.cache_clear()
    return removed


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
            if raw[pos + _GROUP_LABEL_OFFSET : pos + _GROUP_LABEL_END] == wanted:
                cursor, end = pos + RECORD_HEADER_SIZE, pos + size
                while cursor + RECORD_HEADER_SIZE <= end:
                    rsize = struct.unpack_from("<I", raw, cursor + 4)[0]
                    flags, fid, _, version, _ = struct.unpack_from("<IIIHH", raw, cursor + _RECORD_FLAGS_OFFSET)
                    body = bytes(raw[cursor + RECORD_HEADER_SIZE : cursor + RECORD_HEADER_SIZE + rsize])
                    if flags & COMPRESSED_FLAG:
                        body = zlib.decompress(body[4:])
                    yield flags & ~COMPRESSED_FLAG, fid, version, body
                    cursor += RECORD_HEADER_SIZE + rsize
            pos += size


def resolve_formid(raw_fid: int, esm_idx: int) -> int:
    """Map a record FormID to the plugin-index space used by NHWR/NHHR plugin masters."""
    top = (raw_fid >> FORMID_MASTER_SHIFT) & FORMID_MASTER_MASK
    local = raw_fid & FORMID_LOCAL_MASK
    return local if esm_idx == 0 or top == 0 else (esm_idx << FORMID_MASTER_SHIFT) | local


@cache
def vanilla_records(label: str) -> list[dict[str, Any]]:
    """All vanilla + DLC records of one signature (``PERK``, ``BPTD``, ``MSTT``, ``ALCH``, ``ENCH``, ``SPEL``...)."""
    fp, _ = game_fingerprint()
    cache_file = CACHE_DIR / f"{label}_{fp}.pkl"
    if cache_file.is_file():
        with cache_file.open("rb") as fh:
            return pickle.load(fh)

    out: list[dict[str, Any]] = []
    for esm_idx, esm in enumerate(ESMS):
        esm_path = GAME_DATA_DIR / esm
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

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for stale in CACHE_DIR.glob(f"{label}_*.pkl"):
        stale.unlink(missing_ok=True)
    with cache_file.open("wb") as fh:
        pickle.dump(out, fh, protocol=pickle.HIGHEST_PROTOCOL)
    return out


@cache
def _vanilla_index(label: str) -> dict[tuple[str, int], dict[str, Any]]:
    """Index ``(esm_name, local_24bit_fid) -> record`` (plus ``('*', resolved_fid)``) for O(1) lookups."""
    idx: dict[tuple[str, int], dict[str, Any]] = {}
    for rec in vanilla_records(label):
        idx[(rec["esm"], rec["fid"] & FORMID_LOCAL_MASK)] = rec
        idx[("*", rec["fid"])] = rec
    return idx


def vanilla_record(label: str, formid: int, *, plugin: str | None = None) -> dict[str, Any]:
    """Look up a single vanilla record by signature and FormID (optional plugin name or VanillaForm)."""
    target_plugin = plugin if plugin is not None else getattr(formid, "plugin", None)
    idx = _vanilla_index(label)
    if target_plugin is not None:
        key = (target_plugin, int(formid) & FORMID_LOCAL_MASK)
        if key in idx:
            return idx[key]
    key = ("*", int(formid))
    if key in idx:
        return idx[key]
    raise KeyError(f"Vanilla {label} 0x{int(formid):08X} ({target_plugin or '*'}) not found in {GAME_DATA_DIR}")


def vanilla_sub(rec: dict[str, Any], tag: str) -> bytes:
    """Return the first subrecord payload with the given 4-char tag from a vanilla record dict."""
    for st, data in rec["subs"]:
        if st == tag:
            return data
    raise KeyError(f"Subrecord {tag!r} missing on {rec['edid']} (0x{rec['fid']:08X})")
