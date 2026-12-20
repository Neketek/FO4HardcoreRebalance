"""Formatting helpers and Jinja2 presentation filters for mod documentation.

Keeps numeric and tabular data pure in configs and context builders while handling
inline Markdown -> plain text / Nexus BBCode conversion, word wrapping, column-aligned
ASCII tables, and numeric progression formatting.
"""

from __future__ import annotations

import re
import textwrap
from typing import Any

_CODE_RE = re.compile(r"`([^`]+)`")
_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
_BOLD_RE = re.compile(r"\*\*([^\n*]+?)\*\*")
_ITALIC_RE = re.compile(r"(?<![\w*])\*(?!\s)([^\n*]+?)(?<!\s)\*(?![\w*])")


def _replace_inline(text: str, *, mode: str) -> str:
    """Convert lightweight Markdown inline markup to plain text or Nexus BBCode.

    Supported inline forms:
      - `` `code` `` -> plain ``code`` | BBCode ``[font=Courier New]code[/font]`` (Nexus ``[code]`` is block-level)
      - ``[label](https://...)`` -> plain ``label`` | BBCode ``[url=...]label[/url]``
      - ``**bold**`` -> plain ``bold`` | BBCode ``[b]bold[/b]``
      - ``*italic*`` -> plain ``italic`` | BBCode ``[i]italic[/i]`` (leaves math ``a * b`` intact)
    """
    code_tokens: list[str] = []

    def _stash_code(match: re.Match[str]) -> str:
        inner = match.group(1)
        idx = len(code_tokens)
        code_tokens.append(f"[font=Courier New]{inner}[/font]" if mode == "bbcode" else inner)
        return f"\x00CODE{idx}\x00"

    out = _CODE_RE.sub(_stash_code, str(text))
    if mode == "bbcode":
        out = _LINK_RE.sub(r"[url=\2]\1[/url]", out)
        out = _BOLD_RE.sub(r"[b]\1[/b]", out)
        out = _ITALIC_RE.sub(r"[i]\1[/i]", out)
    else:
        out = _LINK_RE.sub(r"\1", out)
        out = _BOLD_RE.sub(r"\1", out)
        out = _ITALIC_RE.sub(r"\1", out)

    for idx, token in enumerate(code_tokens):
        out = out.replace(f"\x00CODE{idx}\x00", token)
    return out


def format_plain(text: str) -> str:
    """Render inline Markdown to clean plain text for README.txt."""
    return _replace_inline(text, mode="plain")


def format_bbcode(text: str) -> str:
    """Render inline Markdown to Nexus Mods BBCode."""
    return _replace_inline(text, mode="bbcode")


def wrap_plain(
    text: str,
    width: int = 100,
    *,
    initial_indent: str = "",
    subsequent_indent: str = "",
) -> str:
    """Format inline Markdown to plain text and word-wrap while preserving explicit newlines."""
    plain = format_plain(text)
    paragraphs = plain.split("\n")
    wrapped: list[str] = []
    for idx, para in enumerate(paragraphs):
        cur_initial = initial_indent if idx == 0 else subsequent_indent
        if not para.strip():
            wrapped.append("")
            continue
        wrapped.append(
            textwrap.fill(
                para,
                width=width,
                initial_indent=cur_initial,
                subsequent_indent=subsequent_indent,
                break_long_words=False,
                break_on_hyphens=False,
            )
        )
    return "\n".join(wrapped)


def format_ascii_table(table: dict[str, Any]) -> str:
    """Format a structured table dict into a column-aligned ASCII pipe table."""
    columns = [format_plain(str(c)) for c in table["columns"]]
    rows = [[format_plain(str(cell)) for cell in row] for row in table["rows"]]
    aligns = list(table.get("align", [])) + ["l"] * len(columns)

    widths = [len(col) for col in columns]
    for row in rows:
        for idx, cell in enumerate(row):
            if idx < len(widths):
                widths[idx] = max(widths[idx], len(cell))

    def _pad(val: str, width: int, align: str) -> str:
        return val.rjust(width) if align == "r" else val.ljust(width)

    header = "| " + " | ".join(_pad(col, widths[i], "l") for i, col in enumerate(columns)) + " |"
    sep_cells = ["-" * (w + 1) + ":" if aligns[i] == "r" else "-" * (w + 2) for i, w in enumerate(widths)]
    separator = "|" + "|".join(sep_cells) + "|"
    body = ["| " + " | ".join(_pad(row[i], widths[i], aligns[i]) for i in range(len(columns))) + " |" for row in rows]
    return "\n".join([header, separator, *body])


def format_table_list_items(table: dict[str, Any]) -> list[str]:
    """Convert a structured table into concise Markdown bullet strings for Nexus BBCode lists.

    Supports either an explicit ``bbcode_row`` format string (e.g. ``"**{0}:** {1} J -> **{2}** dmg"``)
    or change-list formatting using ``list_labels`` (omitting unchanged ``"-"`` cells).
    """
    columns = [str(c) for c in table["columns"]]
    row_fmt = table.get("bbcode_row")
    labels = table.get("list_labels")
    items: list[str] = []

    for raw_row in table["rows"]:
        cells = [str(cell) for cell in raw_row]
        if row_fmt:
            items.append(str(row_fmt).format(*cells))
            continue

        key = cells[0]
        parts: list[str] = []
        for idx in range(1, len(cells)):
            val = cells[idx].strip()
            if not val or val == "-":
                continue
            label = labels[idx] if labels and idx < len(labels) else columns[idx]
            parts.append(f"{label} {val}" if label else val)
        items.append(f"**{key}:** {' | '.join(parts)}" if parts else f"**{key}**")

    return items


def fmt_num(val: int | float) -> str:
    """Format an integer-valued float as '160' and fractional floats cleanly as '2.5'."""
    if isinstance(val, int) or float(val).is_integer():
        return str(int(val))
    return f"{float(val):g}"


def fmt_comma(val: int | float) -> str:
    """Format an integer with thousands separators (e.g. 1200 -> '1,200')."""
    return f"{int(round(float(val))):,}"


def fmt_fixed(val: int | float, decimals: int = 1) -> str:
    """Format a number to a fixed decimal width (e.g. 3 -> '3.0')."""
    return f"{float(val):.{decimals}f}"


def fmt_mult(val: int | float, decimals: int | None = None) -> str:
    """Format a multiplier (e.g. 2.5 -> '2.5x'; pass decimals=1 to force '1.0x')."""
    if decimals is not None:
        return f"{float(val):.{decimals}f}x"
    return f"{fmt_num(val)}x"


def fmt_series(
    values: list[int | float],
    prefix: str = "",
    sep: str = "/",
    suffix: str = "",
    item_suffix: str = "",
) -> str:
    """Join a numeric progression into a formatted string (e.g. [20, 40, 60] -> '+20 / +40 / +60')."""
    return sep.join(f"{prefix}{fmt_num(v)}{item_suffix}" for v in values) + suffix


def fmt_span(
    values: list[int | float],
    prefix: str = "",
    sep: str = "-",
    suffix: str = "",
    second_prefix: str = "",
) -> str:
    """Format first..last bounds of a numeric list (e.g. [100..200] -> '+100-200%')."""
    lo, hi = values[0], values[-1]
    return f"{prefix}{fmt_num(lo)}{sep}{second_prefix}{fmt_num(hi)}{suffix}"


DOC_FILTERS: dict[str, Any] = {
    "plain": format_plain,
    "bbcode": format_bbcode,
    "wrap_plain": wrap_plain,
    "ascii_table": format_ascii_table,
    "table_list_items": format_table_list_items,
    "num": fmt_num,
    "comma": fmt_comma,
    "fixed": fmt_fixed,
    "mult": fmt_mult,
    "series": fmt_series,
    "span": fmt_span,
}
