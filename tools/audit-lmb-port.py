#!/usr/bin/env python3
"""Audit pinned LMB against the verified Vodka Legacy reference without applying any changes."""
import argparse
import collections
import json
import subprocess
from pathlib import Path

PINS = {
    "lmb": ("eb5ba05611369b495a6cdffde0dd7fe9fd794485", "52cc80ae81eef6891def36861bb824ea835d0864"),
    "vodka": ("330ec3044bb28214297d22537148ecd81efd78fd", "f298391192a514a1f11ae6a69754fc774bd2d2e1"),
    "legacy": ("23a0dce8b38aed665926beb3491b249218bfcde9", "212ae65ba8a76632a19e78897ca7087b0a120441"),
}

def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])

def inventory(repo, name):
    commit, tree = PINS[name]
    if name != "legacy" and git(repo, "rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError(f"{name}: expected commit {commit}")
    # Synthetic Legacy reconstruction has deterministic source tree, not necessarily a deterministic commit.
    if git(repo, "rev-parse", "HEAD^{tree}").decode().strip() != tree:
        raise ValueError(f"{name}: expected source tree {tree}")
    files = {}
    for record in git(repo, "ls-tree", "-rz", "HEAD").split(b"\0"):
        if record:
            metadata, path = record.split(b"\t", 1)
            mode, kind, oid = metadata.decode().split()
            if kind == "blob":
                files[path.decode("utf-8", errors="surrogateescape")] = (mode, oid)
    return files

def report(lmb, vodka, legacy):
    common = lmb.keys() & vodka.keys()
    baseline = dict(lmb_files=len(lmb), vodka_files=len(vodka),
                    identical=sum(lmb[x] == vodka[x] for x in common),
                    diverged=sum(lmb[x] != vodka[x] for x in common),
                    lmb_only=len(lmb.keys()-vodka.keys()), vodka_only=len(vodka.keys()-lmb.keys()))
    rows = []
    for path in sorted(vodka.keys() | legacy.keys()):
        before, after, target = vodka.get(path), legacy.get(path), lmb.get(path)
        if before == after:
            continue
        if target is None:
            relation = "new_in_both" if before is None else "missing_in_lmb"
        elif target == before:
            relation = "same_baseline"
        else:
            relation = "diverged_lmb"
        action = "manual_semantic_review"
        # A byte match is merely a review hint; dependencies and API contracts still need testing.
        rows.append(dict(path=path, relation=relation, action=action,
                         lmb=target, vodka=before, legacy=after))
    return {"source_pins": PINS, "baseline": baseline, "legacy_changed_paths": len(rows),
            "relations": dict(sorted(collections.Counter(x["relation"] for x in rows).items())),
            "paths": rows}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in PINS:
        p.add_argument("--"+name, type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    result = report(*(inventory(getattr(a, name), name) for name in PINS))
    a.out.write_text(json.dumps(result, indent=2, ensure_ascii=True)+"\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k != "paths"}, indent=2))

if __name__ == "__main__":
    main()
