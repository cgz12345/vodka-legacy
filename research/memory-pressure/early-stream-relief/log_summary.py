#!/usr/bin/env python3
"""Summarize real budget windows without imputing missing counters or matching runs."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re


def summarize(path):
    raw = path.read_bytes()
    text = (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode(errors="replace")
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    keys = ("card_mb", "budget_mb", "min_headroom_mb", "budget_samples",
            "over_target_samples", "at_budget_samples", "window_refused", "level")
    rows = []
    missing = 0
    transitions = []
    for line in text.splitlines():
        if "card memory summary" in line:
            values = {k: int(v) for k, v in re.findall(r"\b(\w+)=(-?\d+)(?=\s|$)", line)}
            if all(k in values for k in keys):
                rows.append(values)
            else:
                missing += 1
        if "streaming pressure: far streamed textures thinned to level" in line:
            time = re.search(r"\d{4}-\d\d-\d\dT[\d:.]+Z", line)
            level = re.search(r"\blevel=(\d+)", line)
            floor = re.search(r"\bcard_floor=Some\((\d+)\)", line)
            over = re.search(r"\bcard_over=(true|false)", line)
            if time and level:
                transitions.append({"time": time[0], "level": int(level[1]),
                                    "floor": int(floor[1]) if floor else None,
                                    "over_target": over[1] == "true" if over else None})
    return {"sha256": hashlib.sha256(raw).hexdigest(), "complete_windows": len(rows),
            "incomplete_windows": missing,
            "max_sampled_card_mib": max((r["card_mb"] for r in rows), default=None),
            "min_window_headroom_mib": min((r["min_headroom_mb"] for r in rows), default=None),
            "sample_count": sum(r["budget_samples"] for r in rows) if rows else None,
            "over_target_samples": sum(r["over_target_samples"] for r in rows) if rows else None,
            "at_budget_samples": sum(r["at_budget_samples"] for r in rows) if rows else None,
            "refusals": sum(r["window_refused"] for r in rows) if rows else None,
            "window_end_levels": sorted(set(r["level"] for r in rows)),
            "pressure_transitions": transitions}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("paths", nargs="+", type=Path)
    args = p.parse_args()
    print(json.dumps({path.name: summarize(path) for path in args.paths}, indent=2))
