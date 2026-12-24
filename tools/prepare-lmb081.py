#!/usr/bin/env python3
"""Reconstruct an independent and unpublished LMB candidate from pinned source."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OVERLAY = HERE / "lmb081_candidate"
UPSTREAM = "82a3657af3d76bd4daaa305663344a59ff32d8b5"
UPSTREAM_TREE = "52cc80ae81eef6891def36861bb824ea835d0864"


def git(repo, *args, env=None):
    return subprocess.check_output(
        ["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true",
         "-C", str(repo), *map(str, args)], encoding="utf-8", env=env
    ).strip()


def prepare(repo, output, ledger):
    manifest = json.loads((OVERLAY / "manifest.json").read_text(encoding="utf-8"))
    if output.exists():
        raise ValueError(f"destination already exists: {output}")
    if manifest["upstream_commit"] != UPSTREAM or manifest["upstream_tree"] != UPSTREAM_TREE:
        raise ValueError("unexpected LMB upstream pin")
    if git(repo, "rev-parse", f"{UPSTREAM}^{{tree}}") != UPSTREAM_TREE:
        raise ValueError("LMB upstream tree mismatch")
    # Verify all patch identities before touching a worktree.
    patches = []
    seen = set()
    for entry in manifest["post_patches"]:
        name = entry["name"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.patch", name) or name in seen:
            raise ValueError(f"invalid or duplicate patch name: {name}")
        seen.add(name)
        path = OVERLAY / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"patch digest mismatch: {name}")
        patches.append((path, entry["source_tree"]))
    git(repo, "worktree", "add", "--detach", output, UPSTREAM)
    try:
        for path, expected in patches:
            git(output, "apply", "--index", "--check", path)
            git(output, "apply", "--index", path)
            if git(output, "write-tree") != expected:
                raise ValueError(f"patch tree mismatch: {path.name}")
        tree = git(output, "write-tree")
        if tree != manifest["source_tree"]:
            raise ValueError(f"candidate source tree mismatch: {tree}")
        env = dict(os.environ, GIT_AUTHOR_NAME="LMB Legacy CI",
                   GIT_AUTHOR_EMAIL="build@localhost", GIT_COMMITTER_NAME="LMB Legacy CI",
                   GIT_COMMITTER_EMAIL="build@localhost", GIT_AUTHOR_DATE="2026-12-24T00:00:00Z",
                   GIT_COMMITTER_DATE="2026-12-24T00:00:00Z")
        commit = git(output, "commit-tree", tree, "-p", UPSTREAM,
                     "-m", "Reconstructed LMB Legacy 0.8.1 candidate", env=env)
        git(output, "reset", "--hard", commit)
        if git(output, "status", "--porcelain", "--untracked-files=all"):
            raise ValueError("candidate checkout is not clean")
        ledger.write_text(json.dumps(dict(manifest, source_commit=commit,
                                          candidate=True, production_ready=False), indent=2)+"\n",
                          encoding="utf-8")
        print(f"LMB candidate source {commit}, tree {tree}")
    except Exception:
        git(repo, "worktree", "remove", "--force", output)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lmb", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    args = parser.parse_args()
    prepare(args.lmb.resolve(), args.out.resolve(), args.ledger.resolve())
