"""Summarize public launcher logs without retaining paths, addresses or raw log text."""
import argparse
import datetime as dt
import json
import re
from pathlib import Path

STAMP = re.compile(r"(\d{4}-\d\d-\d\dT[\d:.]+Z)")
BUILD = re.compile(r'vodka build version="([^"]+)" build="VODKA-BUILD-ID:([^;]+);"')
CONTEXT = re.compile(r'the title made its FidelityFX context upscaler="([^"]+)".*max_render=(\S+) max_upscale=(\S+)')
FIGURES = re.compile(r'Figures \{ budget: (\d+), system: (\d+), used: (\d+) \}')
FIELDS = re.compile(r'\b(card_mb|budget_mb|pc_ram_free_mb|pc_commit_free_mb|min_headroom_mb|budget_samples|at_budget_samples)=(-?\d+)')
ALIAS = re.compile(r'\bAliasPool (\d+)')
LAYOUT = re.compile(r'(\d+) MB in (\d+) heap\(s\) of placed resources')
MIB = 1 << 20


def parse(text):
    result = []
    for section in text.split("[launcher] Play •")[1:]:
        row = {"build": None, "contexts": [], "budget_summaries": [],
               "isolated_refusals": [], "placed_layouts": [], "exit": None}
        for line in section.splitlines():
            if line.startswith("[launcher] Game stopped"):
                row["exit"] = "Game stopped"
            elif line.startswith("[launcher] Play finished"):
                row["exit"] = "Play finished"
            stamp = STAMP.search(line)
            if stamp is None:
                continue
            t = stamp[1]
            if m := BUILD.search(line):
                row["build"] = list(m.groups())
            if m := CONTEXT.search(line):
                row["contexts"].append({"time": t, "backend": m[1], "render": m[2], "output": m[3]})
            if "card memory summary" in line:
                v = {k: int(n) for k, n in FIELDS.findall(line)}
                if "card_mb" in v and "budget_mb" in v:
                    if m := ALIAS.search(line):
                        v["alias_pool_mb"] = int(m[1])
                    row["budget_summaries"].append({"time": t, **v})
            if "isolated layout cannot confirm streaming headroom" in line:
                if m := FIGURES.search(line):
                    row["isolated_refusals"].append({"time": t, "budget_bytes": int(m[1]), "used_bytes": int(m[3])})
            if "laid out on the host" in line:
                if m := LAYOUT.search(line):
                    row["placed_layouts"].append({"time": t, "layout_mb": int(m[1]), "heaps": int(m[2])})
        result.append(row)
    return result


def seconds(t):
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()


def summary(row):
    ms = row["budget_summaries"]
    refs = row["isolated_refusals"]
    switches = []
    for c in row["contexts"][1:]:
        t = seconds(c["time"])
        nearby = [x for x in refs if 0 <= seconds(x["time"]) - t <= 2]
        switches.append({**c, "refusals_within_2s": nearby})
    return {"build": row["build"], "exit": row["exit"], "context_count": len(row["contexts"]),
            "summary_count": len(ms), "over_budget_summaries": sum(x["card_mb"] > x["budget_mb"] for x in ms),
            "largest_observed_summary": max(ms, key=lambda x: x["card_mb"], default=None),
            "worst_paired_headroom": min((x for x in ms if "min_headroom_mb" in x), key=lambda x: x["min_headroom_mb"], default=None),
            "largest_isolated_refusal": max(refs, key=lambda x: x["used_bytes"], default=None),
            "placed_layouts": row["placed_layouts"], "switches": switches}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("logs", nargs="+", type=Path)
    a = p.parse_args()
    print(json.dumps([{"file": path.name, "sessions": [summary(r) for r in parse(path.read_text(errors="replace"))]}
                      for path in a.logs], indent=2))


if __name__ == "__main__":
    main()
