"""
Purpose: Extract all destructible vanilla + DLC MSTT records (with DEST/DAMC subrecords) into a local pickle cache.
Prereqs: Read access to FO4_DATA_DIR (default: D:\\Modding\\StockGame\\Fallout 4\\Data).
Outputs: .agent/scripts/.cache/vanilla_vehicles.pkl (gitignored cache used by build_vehicles_esp.py)
Usage:   python .agent/scripts/extract_vanilla_vehicles.py
"""
from pathlib import Path
import os, struct, zlib, pickle

SCRIPT_DIR = Path(__file__).resolve().parent
GAME_DATA  = Path(os.environ.get("FO4_DATA_DIR", r"D:\Modding\StockGame\Fallout 4\Data"))
ESMS       = ["Fallout4.esm", "DLCRobot.esm", "DLCCoast.esm", "DLCNukaWorld.esm"]
CACHE_DIR  = SCRIPT_DIR.parent / ".cache"
OUT_PKL    = CACHE_DIR / "vanilla_vehicles.pkl"

def load_strings(esm_name: str):
    base = Path(esm_name).stem
    strings_map = {}
    for ext in (".STRINGS", ".DLSTRINGS", ".ILSTRINGS"):
        p = GAME_DATA / "Strings" / f"{base}_en{ext}"
        if not p.exists():
            continue
        b = p.read_bytes()
        cnt, _ = struct.unpack_from("<II", b, 0)
        data_start = 8 + cnt * 8
        for i in range(cnt):
            sid, off = struct.unpack_from("<II", b, 8 + i * 8)
            pos = data_start + off
            if ext == ".STRINGS":
                end = b.find(b"\x00", pos)
                s = b[pos:end].decode("utf-8", errors="replace")
            else:
                l = struct.unpack_from("<I", b, pos)[0]
                s = b[pos+4:pos+4+l].rstrip(b"\x00").decode("utf-8", errors="replace")
            strings_map[sid] = s
    return strings_map

def parse_mstts(esm_name: str):
    path = GAME_DATA / esm_name
    if not path.exists():
        return []
    strings = load_strings(esm_name)
    b = path.read_bytes()
    tes4_flags = struct.unpack_from("<I", b, 8)[0]
    localized = bool(tes4_flags & 0x80)
    pos = 24 + struct.unpack_from("<I", b, 4)[0]
    masters = []
    tes4 = b[24:pos]
    q = 0
    while q < len(tes4):
        ss = tes4[q:q+4].decode("ascii", errors="replace")
        sl = struct.unpack_from("<H", tes4, q+4)[0]
        if ss == "MAST":
            masters.append(tes4[q+6:q+6+sl].rstrip(b"\x00").decode("utf-8", errors="replace"))
        q += 6 + sl

    out = []
    def walk(s, e):
        p = s
        while p < e:
            sig = b[p:p+4].decode("ascii", errors="replace")
            sz = struct.unpack_from("<I", b, p+4)[0]
            if sig == "GRUP":
                lbl = b[p+8:p+12]
                gt = struct.unpack_from("<I", b, p+12)[0]
                if lbl == b"MSTT" or gt != 0:
                    walk(p+24, p+sz)
                p += sz
            else:
                if sig == "MSTT":
                    fl = struct.unpack_from("<I", b, p+8)[0]
                    fid = struct.unpack_from("<I", b, p+12)[0]
                    ver = struct.unpack_from("<H", b, p+20)[0]
                    rec = b[p+24:p+24+sz]
                    if fl & 0x40000:
                        rec = zlib.decompress(rec[4:])
                    subs = []
                    r = 0
                    has_dest = False
                    while r < len(rec):
                        ss = rec[r:r+4].decode("ascii", errors="replace")
                        sl = struct.unpack_from("<H", rec, r+4)[0]
                        if ss == "XXXX":
                            sl = struct.unpack_from("<I", rec, r+6)[0]; r += 10
                            ss = rec[r:r+4].decode("ascii", errors="replace"); r += 6
                        else:
                            r += 6
                        val = rec[r:r+sl]; r += sl
                        if ss == "DEST":
                            has_dest = True
                        if ss == "FULL" and localized and len(val) == 4:
                            sid = struct.unpack("<I", val)[0]
                            val = strings.get(sid, "").encode("utf-8") + b"\x00"
                        subs.append((ss, val))
                    if has_dest:
                        edid = next((v.rstrip(b"\x00").decode("utf-8", errors="replace") for k, v in subs if k == "EDID"), "")
                        full = next((v.rstrip(b"\x00").decode("utf-8", errors="replace") for k, v in subs if k == "FULL"), "")
                        dest = next((v for k, v in subs if k == "DEST"), b"")
                        damc = next((v for k, v in subs if k == "DAMC"), b"")
                        hp = struct.unpack_from("<i", dest, 0)[0] if len(dest) >= 4 else 0
                        out.append({
                            "esm": esm_name,
                            "masters": masters,
                            "fid": fid,
                            "flags": fl & ~0x40000,
                            "ver": ver,
                            "edid": edid,
                            "full": full,
                            "hp": hp,
                            "dest_hex": dest.hex(),
                            "damc_hex": damc.hex(),
                            "subs": subs,
                        })
                p += 24 + sz
    walk(pos, len(b))
    return out

if __name__ == "__main__":
    all_mstts = []
    for esm in ESMS:
        items = parse_mstts(esm)
        print(f"{esm}: {len(items)} destructible MSTT records")
        all_mstts.extend(items)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_PKL, "wb") as f:
        pickle.dump(all_mstts, f)
    print(f"Saved {len(all_mstts)} destructible MSTT records to {OUT_PKL}")
