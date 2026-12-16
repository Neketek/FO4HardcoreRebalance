"""
Purpose: Dump any record (by FormID or EditorID, optionally restricted by signature) from any ESM/ESP: header fields,
         decoded well-known subrecords (strings, FormIDs, CTDA conditions) and hex for everything else.
Prereqs: Fallout 4 install for vanilla files (FO4_DATA_DIR, default D:\\Modding\\StockGame\\Fallout 4\\Data); plugin
         names that do not exist as paths are resolved against that Data folder. Nothing is written to disk.
Outputs: Decoded records to stdout.
Usage:   uv run analysis/decompile/dump_record.py Fallout4.esm --formid 0001F669
         uv run analysis/decompile/dump_record.py mods/NeketekHardcoreWeaponRebalance/NHWR_Core_Perks_Melee.esp -t PERK
         uv run analysis/decompile/dump_record.py DLCRobot.esm --edid Robot --type PERK --limit 5
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator
import mmap
from pathlib import Path
import struct
import sys
import zlib

from src.common.esp import COMPRESSED_FLAG, RECORD_HEADER_SIZE, iter_subs
from src.common.paths import REPO_ROOT
from src.common.vanilla import GAME_DATA_DIR

STRING_TAGS = {"EDID", "MODL", "ICON", "MICO", "MAST"}
LOCALIZABLE_TAGS = {"FULL", "DESC", "SHRT"}
FORMID_TAGS = {"EITM", "INAM", "YNAM", "ZNAM", "SPLO", "NNAM", "EFID"}
FORMID_ARRAY_TAGS = {"KWDA"}
LOCALIZED_FLAG = 0x80
NESTED_LABELS = {b"CELL", b"WRLD", b"DIAL", b"QUST", b"SCEN"}


def resolve_plugin(arg: str) -> Path:
    for candidate in (Path(arg), REPO_ROOT / arg, GAME_DATA_DIR / arg):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"{arg} not found (looked in cwd, repo root and {GAME_DATA_DIR})")


def iter_records(raw: mmap.mmap, sig_filter: bytes | None) -> Iterator[tuple[bytes, int, int, int, bytes]]:
    """Yield (sig, flags, formid, version, decompressed_body) for every record, descending into nested GRUPs."""
    stack = [(RECORD_HEADER_SIZE + struct.unpack_from("<I", raw, 4)[0], len(raw), None)]
    while stack:
        pos, end, top_label = stack.pop()
        while pos + RECORD_HEADER_SIZE <= end:
            sig = bytes(raw[pos : pos + 4])
            size = struct.unpack_from("<I", raw, pos + 4)[0]
            if sig == b"GRUP":
                label = bytes(raw[pos + 8 : pos + 12])
                group_type = struct.unpack_from("<I", raw, pos + 12)[0]
                if group_type == 0 and sig_filter and label != sig_filter and label not in NESTED_LABELS:
                    pos += size
                    continue
                stack.append((pos + size, end, top_label))
                pos, end, top_label = pos + RECORD_HEADER_SIZE, pos + size, top_label or label
                continue
            flags, fid, _, version, _ = struct.unpack_from("<IIIHH", raw, pos + 8)
            if sig_filter is None or sig == sig_filter:
                body = bytes(raw[pos + RECORD_HEADER_SIZE : pos + RECORD_HEADER_SIZE + size])
                if flags & COMPRESSED_FLAG:
                    body = zlib.decompress(body[4:])
                yield sig, flags, fid, version, body
            pos += RECORD_HEADER_SIZE + size


def zstring(data: bytes) -> str:
    return data.rstrip(b"\x00").decode("latin1")


def decode_ctda(data: bytes) -> str:
    if len(data) < 28:
        return f"hex {data.hex()}"
    op, comp, func, p1, p2, run_on, ref = struct.unpack_from("<B3xfH2xIIII", data, 0)
    return f"op=0x{op:02X} value={comp:g} func={func} p1={p1:08X} p2={p2:08X} runOn={run_on} ref={ref:08X}"


def decode_sub(tag: str, data: bytes, localized: bool) -> str:
    if tag == "CTDA":
        return decode_ctda(data)
    if tag in LOCALIZABLE_TAGS:
        if localized and len(data) == 4:
            return f"string id {int.from_bytes(data, 'little'):08X}"
        return repr(zstring(data))
    if tag in STRING_TAGS:
        return repr(zstring(data))
    if tag in FORMID_TAGS and len(data) == 4:
        return f"formid {struct.unpack('<I', data)[0]:08X}"
    if tag in FORMID_ARRAY_TAGS and len(data) % 4 == 0:
        return "formids " + " ".join(f"{v:08X}" for v in struct.unpack(f"<{len(data) // 4}I", data))
    if tag == "KSIZ" and len(data) == 4:
        return f"count {struct.unpack('<I', data)[0]}"
    return f"hex {data.hex(' ')}" if len(data) <= 64 else f"hex[{len(data)}] {data[:64].hex(' ')} ..."


def format_record(sig: bytes, flags: int, fid: int, version: int, body: bytes, localized: bool) -> str:
    subs = list(iter_subs(body))
    edid = next((zstring(d) for t, d in subs if t == "EDID"), "")
    lines = [f"{sig.decode('latin1')} {fid:08X} '{edid}' flags=0x{flags:08X} version={version} size={len(body)}"]
    lines += [f"  {tag} [{len(data):4d}] {decode_sub(tag, data, localized)}" for tag, data in subs]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1].strip())
    parser.add_argument("plugin", help="ESM/ESP path, or file name inside the game Data folder")
    parser.add_argument("--formid", help="Hex FormID; compared on the low 24 bits (load-order byte ignored)")
    parser.add_argument("--edid", help="EditorID substring (case-insensitive)")
    parser.add_argument("-t", "--type", dest="sig", help="Record signature filter (PERK, SPEL, ENCH, ALCH, ...)")
    parser.add_argument("--limit", type=int, default=20, help="Max records to print (default 20, 0 = unlimited)")
    args = parser.parse_args()
    if not (args.formid or args.edid or args.sig):
        parser.error("give at least one of --formid, --edid, --type")

    want_fid = int(args.formid, 16) & 0xFFFFFF if args.formid else None
    want_edid = args.edid.lower() if args.edid else None
    sig_filter = args.sig.upper().encode("latin1") if args.sig else None

    path = resolve_plugin(args.plugin)
    shown = 0
    with path.open("rb") as fh, mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as raw:
        assert raw[:4] == b"TES4", f"{path} is not an ESM/ESP"
        localized = bool(struct.unpack_from("<I", raw, 8)[0] & LOCALIZED_FLAG)
        for sig, flags, fid, version, body in iter_records(raw, sig_filter):
            if want_fid is not None and (fid & 0xFFFFFF) != want_fid:
                continue
            if want_edid is not None:
                edid = next((zstring(d) for t, d in iter_subs(body) if t == "EDID"), "")
                if want_edid not in edid.lower():
                    continue
            print(format_record(sig, flags, fid, version, body, localized))
            print()
            shown += 1
            if args.limit and shown >= args.limit:
                print(f"# stopped after --limit {args.limit}", file=sys.stderr)
                break
    print(f"# {shown} record(s) from {path.name}", file=sys.stderr)
    return 0 if shown else 1


if __name__ == "__main__":
    sys.exit(main())
