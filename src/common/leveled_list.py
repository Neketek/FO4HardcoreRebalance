"""Shared config transform for RobCo Patcher leveledList INI templates."""

from __future__ import annotations

from typing import Any


def transform_leveled_list(cfg: dict[str, Any]) -> dict[str, Any]:
    """Expand YAML ``add`` entries into ``form~level~count~chance_none`` strings and tally totals."""
    sections = []
    total_rules = 0
    total_injections = 0
    for section in cfg["sections"]:
        rendered_rules = []
        for rule in section["rules"]:
            entries = [
                f"{item['form']}~{int(item['level'])}~{int(item['count'])}~{int(item['chance_none'])}"
                for item in rule["add"]
            ]
            total_rules += 1
            total_injections += len(entries)
            rendered_rules.append({**rule, "entries": entries})
        sections.append({**section, "rules": rendered_rules})
    return {
        **cfg,
        "sections": sections,
        "total_rules": total_rules,
        "total_injections": total_injections,
    }
