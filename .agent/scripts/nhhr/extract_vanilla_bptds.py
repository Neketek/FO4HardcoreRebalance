"""
Purpose: Extract all vanilla + DLC BPTD (BodyPartData) records from Fallout 4 ESMs into a local pickle cache.
Prereqs: Read access to FO4_DATA_DIR (default: D:\\Modding\\StockGame\\Fallout 4\\Data).
Outputs: .agent/scripts/.cache/vanilla_bptds.pkl (gitignored cache used by build_limbs_esp.py)
Usage:   python .agent/scripts/extract_vanilla_bptds.py
"""
from pathlib import Path
import struct, zlib, os, pickle

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("FO4_DATA_DIR", r"D:\Modding\StockGame\Fallout 4\Data"))
ESMS = ["Fallout4.esm", "DLCRobot.esm", "DLCCoast.esm", "DLCNukaWorld.esm"]
CACHE_DIR = SCRIPT_DIR.parent / ".cache"
CACHE_PATH = CACHE_DIR / "vanilla_bptds.pkl"

def read_subs(d):
    i, n, ns = 0, len(d), None
    while i + 6 <= n:
        st = d[i:i+4].decode('latin1'); sz = struct.unpack_from('<H', d, i+4)[0]; i += 6
        if st == 'XXXX': ns = struct.unpack_from('<I', d, i)[0]; i += sz; continue
        if ns is not None: sz, ns = ns, None
        yield st, d[i:i+sz]; i += sz

def extract_bptds_from_esm(path: Path, esm_idx: int, esm_name: str):
    raw = path.read_bytes()
    p = 0
    n = len(raw)
    out = []
    assert raw[:4] == b'TES4'
    sz = struct.unpack_from('<I', raw, 4)[0]
    p = 24 + sz
    while p + 24 <= n:
        rt = raw[p:p+4]
        sz = struct.unpack_from('<I', raw, p+4)[0]
        if rt == b'GRUP':
            lbl = raw[p+8:p+12]
            if lbl == b'BPTD':
                q = p + 24
                end = p + sz
                while q + 24 <= end:
                    rsz = struct.unpack_from('<I', raw, q+4)[0]
                    fl, fid, ts, ver, unk = struct.unpack_from('<IIIHH', raw, q+8)
                    body = raw[q+24:q+24+rsz]
                    if fl & 0x40000:
                        body = zlib.decompress(body[4:])
                    sl = list(read_subs(body))
                    edid = next((sd.rstrip(b'\0').decode('latin1') for st, sd in sl if st == 'EDID'), '')
                    top = (fid >> 24) & 0xFF
                    if esm_idx == 0:
                        resolved_fid = fid & 0xFFFFFF
                    else:
                        resolved_fid = (fid & 0xFFFFFF) if top == 0 else ((esm_idx << 24) | (fid & 0xFFFFFF))
                    out.append({
                        "esm": esm_name,
                        "esm_idx": esm_idx,
                        "fid": resolved_fid,
                        "flags": fl & ~0x40000,
                        "ver": ver,
                        "edid": edid,
                        "subs": sl,
                    })
                    q += 24 + rsz
            p += sz
        else:
            p += 24 + sz
    return out

if __name__ == "__main__":
    all_bptds = []
    for idx, esm in enumerate(ESMS):
        recs = extract_bptds_from_esm(DATA_DIR / esm, idx, esm)
        all_bptds.extend(recs)
        print(f"=== {esm}: {len(recs)} BPTD records ===")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    with open(CACHE_PATH, 'wb') as f:
        pickle.dump(all_bptds, f)
    print(f"Saved {len(all_bptds)} vanilla BPTDs to {CACHE_PATH}")
