"""Shared binary ESP/ESL building blocks and the mirrored ESP builder framework.

Every shipped plugin ``<Name>.esp`` has a mirrored trio inside its mod:

  src/configs/esp/<Name>.yml   tunable values (numbers, descriptions, rank tables)
  src/esp/<Name>.py            structure only: a ``Builder(EspBuilder)`` subclass
  <Name>.esp                   generated output (ESL-flagged, tracked via Git LFS)
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
import importlib.util
from pathlib import Path
import struct
import sys
from typing import Any, ClassVar

from src.common.esp_constants import (
    COMPRESSED_FLAG,
    DEFAULT_NEXT_OBJECT_ID,
    ESL_FLAG,
    FN_HAS_KEYWORD,
    FN_HAS_PERK,
    HEDR_VERSION,
    MASTER_DATA,
    MAX_SUBRECORD_SIZE,
    OP_EQ,
    OP_EQ_OR,
    RECORD_HEADER_SIZE,
    SUBRECORD_HEADER_SIZE,
    TES4_RECORD_VERSION,
)
from src.common.paths import REPO_ROOT, ModInfo, mod_from_path
from src.common.robco import load_config


# --------------------------------------------------------------------------------------
# Packing helpers
# --------------------------------------------------------------------------------------
def pack_sub(tag: str, data: bytes) -> bytes:
    """Pack one subrecord, emitting an XXXX size override when the payload exceeds 64 KiB."""
    assert len(tag) == 4, tag
    if len(data) <= MAX_SUBRECORD_SIZE:
        return tag.encode("latin1") + struct.pack("<H", len(data)) + data
    return b"XXXX" + struct.pack("<HI", 4, len(data)) + tag.encode("latin1") + struct.pack("<H", 0) + data


def pack_subs(subs: list[tuple[str, bytes]]) -> bytes:
    return b"".join(pack_sub(tag, data) for tag, data in subs)


def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload


def pack_grup(label: str, body: bytes) -> bytes:
    return b"GRUP" + struct.pack("<I4sIIHH", RECORD_HEADER_SIZE + len(body), label.encode("latin1"), 0, 0, 0, 0) + body


def zstr(text: str) -> bytes:
    """Null-terminated ASCII string (unlocalized plugin strings)."""
    return text.encode("ascii") + b"\x00"


def ctda(
    op: int,
    comp: float,
    func: int,
    p1: int = 0,
    p2: int = 0,
    run_on: int = 0,
    ref: int = 0,
    p3: int = -1,
) -> bytes:
    """Fallout 4 CTDA condition payload (32 bytes)."""
    return struct.pack("<B3sfH2sIIIIi", op, b"\x00\x00\x00", comp, func, b"\x00\x00", p1, p2, run_on, ref, p3)


def ctda_has_perk(perk_fid: int, want: float = 1.0, *, is_or: bool = False) -> bytes:
    return ctda(OP_EQ_OR if is_or else OP_EQ, want, FN_HAS_PERK, perk_fid)


def ctda_has_keyword(kw_fid: int, want: float = 1.0, *, is_or: bool = False) -> bytes:
    return ctda(OP_EQ_OR if is_or else OP_EQ, want, FN_HAS_KEYWORD, kw_fid)


# --------------------------------------------------------------------------------------
# Parsing helpers (shared by builder self-verification and analysis/validate)
# --------------------------------------------------------------------------------------
@dataclass
class Record:
    sig: str
    flags: int
    fid: int
    version: int
    subs: list[tuple[str, bytes]]

    def first(self, tag: str) -> bytes | None:
        return next((data for t, data in self.subs if t == tag), None)

    def all(self, tag: str) -> list[bytes]:
        return [data for t, data in self.subs if t == tag]

    @property
    def edid(self) -> str:
        raw = self.first("EDID")
        return raw.rstrip(b"\x00").decode("latin1") if raw else ""


@dataclass
class Group:
    label: str
    records: list[Record]


@dataclass
class ParsedEsp:
    flags: int
    version: int
    hedr: tuple[float, int, int]
    masters: list[str]
    header_subs: list[tuple[str, bytes]]
    groups: list[Group] = field(default_factory=list)

    def records(self, sig: str | None = None) -> list[Record]:
        return [r for g in self.groups for r in g.records if sig is None or r.sig == sig]

    def by_fid(self, sig: str | None = None) -> dict[int, Record]:
        return {r.fid: r for r in self.records(sig)}


def iter_subs(data: bytes) -> Iterator[tuple[str, bytes]]:
    """Yield (tag, payload) pairs, honouring XXXX large-subrecord size overrides."""
    pos, size_override = 0, None
    while pos < len(data):
        tag = data[pos : pos + 4].decode("latin1")
        size = struct.unpack_from("<H", data, pos + 4)[0]
        pos += SUBRECORD_HEADER_SIZE
        if tag == "XXXX":
            size_override = struct.unpack_from("<I", data, pos)[0]
            pos += size
            continue
        if size_override is not None:
            size, size_override = size_override, None
        yield tag, data[pos : pos + size]
        pos += size
    assert pos == len(data), "subrecords did not consume the record payload exactly"


def parse_esp(raw: bytes) -> ParsedEsp:
    assert raw[:4] == b"TES4", "missing TES4 header"
    size, flags = struct.unpack_from("<II", raw, 4)
    version = struct.unpack_from("<H", raw, 20)[0]
    header_subs = list(iter_subs(raw[RECORD_HEADER_SIZE : RECORD_HEADER_SIZE + size]))
    hedr = next(struct.unpack("<fII", d) for t, d in header_subs if t == "HEDR")
    masters = [d.rstrip(b"\x00").decode("latin1") for t, d in header_subs if t == "MAST"]
    esp = ParsedEsp(flags=flags, version=version, hedr=hedr, masters=masters, header_subs=header_subs)

    pos = RECORD_HEADER_SIZE + size
    while pos < len(raw):
        assert raw[pos : pos + 4] == b"GRUP", f"expected GRUP at {pos}"
        grup_size = struct.unpack_from("<I", raw, pos + 4)[0]
        label = raw[pos + 8 : pos + 12].decode("latin1")
        end = pos + grup_size
        group = Group(label=label, records=[])
        cursor = pos + RECORD_HEADER_SIZE
        while cursor < end:
            sig = raw[cursor : cursor + 4].decode("latin1")
            assert sig == label, f"record {sig} inside GRUP {label}"
            rsize, rflags, rfid = struct.unpack_from("<III", raw, cursor + 4)
            rver = struct.unpack_from("<H", raw, cursor + 20)[0]
            assert not rflags & COMPRESSED_FLAG, f"compressed record 0x{rfid:08X} unsupported"
            body = raw[cursor + RECORD_HEADER_SIZE : cursor + RECORD_HEADER_SIZE + rsize]
            group.records.append(Record(sig, rflags, rfid, rver, list(iter_subs(body))))
            cursor += RECORD_HEADER_SIZE + rsize
        assert cursor == end, f"GRUP {label} size mismatch"
        esp.groups.append(group)
        pos = end
    return esp


def verify_structure(raw: bytes, *, require_esl: bool = True) -> ParsedEsp:
    """Parse the plugin and assert generic structural invariants (ESL flag, counts, GRUP bounds)."""
    esp = parse_esp(raw)
    if require_esl:
        assert esp.flags & ESL_FLAG, "missing ESL flag (0x0200)"
    assert esp.hedr[0] == struct.unpack("<f", struct.pack("<f", HEDR_VERSION))[0], f"HEDR version {esp.hedr[0]}"
    expected = len(esp.records()) + len(esp.groups)  # HEDR counts records plus GRUPs (not TES4)
    assert esp.hedr[1] == expected, f"HEDR numRecords {esp.hedr[1]} != {expected}"
    return esp


# --------------------------------------------------------------------------------------
# Builder framework (mirrors the RobCo renderer layout)
# --------------------------------------------------------------------------------------
@dataclass(frozen=True)
class EspPaths:
    mod: ModInfo
    name: str
    config_path: Path
    output_path: Path


def resolve_esp_paths(builder_file: str | Path) -> EspPaths:
    resolved = Path(builder_file).resolve()
    mod = mod_from_path(resolved)
    name = resolved.stem
    return EspPaths(
        mod=mod,
        name=name,
        config_path=mod.esp_configs_dir / f"{name}.yml",
        output_path=mod.root / f"{name}.esp",
    )


class EspBuilder:
    """Base class for ``src/esp/<Name>.py`` builders.

    Subclasses implement ``groups()`` (record bytes per GRUP label). Everything else (TES4 header,
    GRUP wrapping, structural verification, check/write) is handled here.
    """

    masters: ClassVar[tuple[str, ...]] = ("Fallout4.esm",)
    next_object_id: ClassVar[int] = DEFAULT_NEXT_OBJECT_ID
    include_intv: ClassVar[bool] = True
    hedr_counts_groups: ClassVar[bool] = False  # legacy plugins whose HEDR numRecords also counts each GRUP
    author: ClassVar[str] = "Neketek"

    def __init__(self, cfg: dict[str, Any], paths: EspPaths) -> None:
        self.cfg = cfg
        self.paths = paths

    def description_fields(self) -> dict[str, Any]:
        """Values available to ``{placeholders}`` in descriptions; builders extend this with derived values."""
        return {k: v for k, v in self.cfg.items() if isinstance(v, (int, float, str))}

    def fmt(self, text: str, **extra: Any) -> str:
        """Fill ``{placeholders}`` (config scalars + derived fields + ``extra``) in a config text."""
        return text.format_map({**self.description_fields(), **extra})

    @property
    def description(self) -> str:
        """Header SNAM text."""
        return self.fmt(str(self.cfg["description"]))

    def groups(self) -> list[tuple[str, list[bytes]]]:
        raise NotImplementedError

    def verify(self, esp: ParsedEsp) -> None:
        """Optional value-level assertions on the parsed output (structure is checked by the base)."""

    def header_record(self, num_records: int) -> bytes:
        subs = [
            ("HEDR", struct.pack("<fII", HEDR_VERSION, num_records, self.next_object_id)),
            ("CNAM", zstr(self.author)),
            ("SNAM", zstr(self.description)),
        ]
        for master in self.cfg.get("masters", self.masters):
            subs.append(("MAST", zstr(master)))
            subs.append(("DATA", MASTER_DATA))
        if self.include_intv:
            subs.append(("INTV", struct.pack("<I", 1)))
        return pack_rec("TES4", ESL_FLAG, 0, TES4_RECORD_VERSION, pack_subs(subs))

    def build_bytes(self) -> bytes:
        groups = self.groups()
        num_records = len(groups) + sum(len(records) for _, records in groups)
        body = b"".join(pack_grup(label, b"".join(records)) for label, records in groups)
        raw = self.header_record(num_records) + body
        self.verify(verify_structure(raw))
        return raw


def build_esp(
    builder_file: str | Path,
    builder_cls: type[EspBuilder],
    *,
    check: bool = False,
) -> tuple[EspPaths, bool]:
    """Build one ESP from its mirrored config. With check=True, compare against disk without writing.

    Configs with ``enabled: false`` are skipped and any existing output ESP is removed.
    """
    paths = resolve_esp_paths(builder_file)
    cfg = load_config(paths.config_path)
    if not cfg.get("enabled", True):
        if check:
            return paths, not paths.output_path.exists()
        if paths.output_path.is_file():
            paths.output_path.unlink()
        return paths, True
    raw = builder_cls(cfg, paths).build_bytes()
    if check:
        return paths, paths.output_path.is_file() and paths.output_path.read_bytes() == raw
    paths.output_path.write_bytes(raw)
    return paths, True


def discover_builders(mod: ModInfo) -> list[tuple[str, Path]]:
    if not mod.esp_dir.is_dir():
        return []
    return [(p.stem, p) for p in sorted(mod.esp_dir.glob("*.py")) if not p.name.startswith("_")]


def build_mods(
    mods: list[ModInfo],
    *,
    check: bool = False,
    only: list[str] | None = None,
) -> tuple[int, int]:
    """Run discovered ESP builders across the given mods. Returns (total, failed)."""
    tasks = [(mod, name, path) for mod in mods for name, path in discover_builders(mod)]
    if only:
        wanted = set(only)
        tasks = [t for t in tasks if t[1] in wanted or f"{t[0].slug}/{t[1]}" in wanted]
        if not tasks:
            raise ValueError(f"No ESP builders matched --only {only}")

    failed = 0
    for mod, name, path in tasks:
        spec = importlib.util.spec_from_file_location(f"_nhfo_esp_{mod.slug}_{name}", path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load ESP builder from {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        paths, ok = module.build(check=check)
        rel_out = paths.output_path.relative_to(REPO_ROOT).as_posix()
        if check:
            status = ("DISABLED" if not paths.output_path.is_file() else "OK") if ok else "OUT OF DATE"
            print(f"[{status}] {rel_out}")
            failed += 0 if ok else 1
        elif not paths.output_path.is_file():
            print(f"[DISABLED] {rel_out}")
        else:
            print(f"[BUILT] {rel_out} ({paths.output_path.stat().st_size:,} bytes)")
    return len(tasks), failed


def run_cli(build_fn: Callable[..., tuple[EspPaths, bool]]) -> None:
    parser = argparse.ArgumentParser(description="Build a single ESP from its mirrored config.")
    parser.add_argument("--check", action="store_true", help="Verify the ESP on disk matches a fresh build.")
    args = parser.parse_args()
    paths, ok = build_fn(check=args.check)
    rel_out = paths.output_path.relative_to(REPO_ROOT).as_posix()
    if args.check:
        status = ("DISABLED" if not paths.output_path.is_file() else "OK") if ok else "OUT OF DATE"
        print(f"[{status}] {rel_out}")
        if not ok:
            sys.exit(1)
    elif not paths.output_path.is_file():
        print(f"[DISABLED] {rel_out}")
    else:
        print(f"[BUILT] {rel_out}")
