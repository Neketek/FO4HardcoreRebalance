"""Shared armored-outfit tagging transform for NHWR and NHWRP."""

from __future__ import annotations

from typing import Any


def transform_armored_outfits(cfg: dict[str, Any]) -> dict[str, Any]:
    """Add total_armors count across all armor groups."""
    total = sum(len(g["armors"]) for g in cfg["groups"])
    return {**cfg, "total_armors": total}
