#!/usr/bin/env python3
"""Format or check all C++ source files across mods/*/src/ using clang-format.

Uses `clang-format` from PATH if available, falling back to Visual Studio 2022's
bundled LLVM toolchain.

Usage:
  uv run scripts/format_cpp.py           # format in place
  uv run scripts/format_cpp.py --check   # verify formatting without modifying files
"""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from src.common.paths import MODS_DIR, REPO_ROOT

CPP_EXTENSIONS = {".h", ".hpp", ".c", ".cc", ".cpp"}

VS_FALLBACKS = [
    Path(r"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\Llvm\x64\bin\clang-format.exe"),
    Path(r"C:\Program Files\Microsoft Visual Studio\2022\Professional\VC\Tools\Llvm\x64\bin\clang-format.exe"),
    Path(r"C:\Program Files\Microsoft Visual Studio\2022\Enterprise\VC\Tools\Llvm\x64\bin\clang-format.exe"),
    Path(r"C:\Program Files\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\x64\bin\clang-format.exe"),
]


def find_clang_format() -> str:
    on_path = shutil.which("clang-format")
    if on_path:
        return on_path
    for candidate in VS_FALLBACKS:
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError("clang-format not found on PATH or in Visual Studio 2022 LLVM tools.")


def discover_cpp_files() -> list[Path]:
    files: list[Path] = []
    for mod_dir in sorted(MODS_DIR.iterdir()):
        src_dir = mod_dir / "src"
        if not src_dir.is_dir():
            continue
        for path in sorted(src_dir.rglob("*")):
            if path.is_file() and path.suffix.lower() in CPP_EXTENSIONS:
                files.append(path)
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description="Format or check C++ source files with clang-format.")
    parser.add_argument("--check", action="store_true", help="Check formatting without modifying files.")
    args = parser.parse_args()

    files = discover_cpp_files()
    if not files:
        print("No C++ source files found.")
        return

    try:
        exe = find_clang_format()
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    cmd = [exe, "--style=file"]
    if args.check:
        cmd.extend(["--dry-run", "--Werror"])
    else:
        cmd.append("-i")
    cmd.extend(str(p) for p in files)

    res = subprocess.run(cmd, cwd=REPO_ROOT, check=False)
    if res.returncode != 0:
        sys.exit(res.returncode)

    verb = "formatted properly" if args.check else "formatted"
    print(f"{len(files)} C++ file(s) {verb}.")


if __name__ == "__main__":
    main()
