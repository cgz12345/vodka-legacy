"""Reconstruct an unpublished Legacy candidate from pinned upstream and verified overlay."""
import argparse
import gzip
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OVERLAY = HERE / "vodka092_candidate"
UPSTREAM = "330ec3044bb28214297d22537148ecd81efd78fd"
UPSTREAM_TREE = "f298391192a514a1f11ae6a69754fc774bd2d2e1"
LEGACY_TREE = "3ec96f22c9cd5a36cf7ef46d810ba8e80e87e78f"


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true",
         "-C", str(repo), *map(str, args)], text=True, encoding="utf-8"
    ).strip()


def prepare(repo, output, ledger):
    manifest = json.loads((OVERLAY / "manifest.json").read_text(encoding="utf-8"))
    if output.exists():
        raise ValueError(f"destination already exists: {output}")
    if manifest["upstream_commit"] != UPSTREAM or manifest["upstream_tree"] != UPSTREAM_TREE:
        raise ValueError("unexpected upstream pin")
    if git(repo, "rev-parse", f"{UPSTREAM}^{{tree}}") != UPSTREAM_TREE:
        raise ValueError("upstream tree mismatch")
    parts = manifest["parts"]
    if not isinstance(parts, int) or not 1 <= parts <= 64:
        raise ValueError("invalid overlay part count")
    data = b"".join((OVERLAY / f"legacy-overlay.patch.gz.{n:02d}").read_bytes() for n in range(parts))
    if hashlib.sha256(data).hexdigest() != manifest["overlay_sha256"]:
        raise ValueError("overlay digest mismatch")
    patch = gzip.decompress(data)
    if hashlib.sha256(patch).hexdigest() != manifest["uncompressed_sha256"]:
        raise ValueError("decompressed patch digest mismatch")
    # Reuse the already committed, verified Legacy overlay for the voluminous
    # generated shader variants. The pinned 0.9.2 delta then contains only
    # actual changes; it is not a duplicate of every generated HLSL file.
    import sys
    with tempfile.TemporaryDirectory(dir=output.parent, prefix="legacy0811-base-") as tmp:
        tmp = Path(tmp)
        subprocess.run([sys.executable, str(HERE / "prepare-vodka081.py"),
                        "--vodka", str(repo), "--out", str(tmp / "legacy"),
                        "--ledger", str(tmp / "ledger.json")], check=True)
        if json.loads((tmp / "ledger.json").read_text(encoding="utf-8"))["source_tree"] != LEGACY_TREE:
            raise ValueError("previous Legacy source tree mismatch")
    git(repo, "worktree", "add", "--detach", output, UPSTREAM)
    try:
        git(output, "checkout", LEGACY_TREE, "--", "shaders/nomesh-variants")
        if git(output, "write-tree") != manifest["composite_tree"]:
            raise ValueError("composite base tree mismatch")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "legacy.patch"
            path.write_bytes(patch)
            git(output, "apply", "--index", "--check", path)
            git(output, "apply", "--index", path)
        tree = git(output, "write-tree")
        if tree != manifest.get("base_source_tree", manifest["source_tree"]):
            raise ValueError(f"base candidate tree mismatch: {tree}")
        seen = set()
        for entry in manifest.get("post_patches", []):
            name = entry["name"]
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.patch", name) or name in seen:
                raise ValueError(f"invalid or duplicate follow-up patch: {name}")
            seen.add(name)
            followup = OVERLAY / name
            if hashlib.sha256(followup.read_bytes()).hexdigest() != entry["sha256"]:
                raise ValueError(f"follow-up patch mismatch: {name}")
            git(output, "apply", "--index", "--check", followup)
            git(output, "apply", "--index", followup)
            tree = git(output, "write-tree")
            if tree != entry["source_tree"]:
                raise ValueError(f"follow-up tree mismatch: {name}: {tree}")
        if tree != manifest["source_tree"]:
            raise ValueError(f"candidate tree mismatch: {tree}")
        # The package script requires a clean source checkout. A deterministic
        # synthetic commit binds both binaries to the reconstructed source.
        import os
        env = dict(os.environ,
                   GIT_AUTHOR_NAME="Vodka Legacy CI", GIT_AUTHOR_EMAIL="build@localhost",
                   GIT_COMMITTER_NAME="Vodka Legacy CI", GIT_COMMITTER_EMAIL="build@localhost",
                   GIT_AUTHOR_DATE="2026-12-24T00:00:00Z", GIT_COMMITTER_DATE="2026-12-24T00:00:00Z")
        commit = subprocess.check_output(
            ["git", "-C", str(output), "commit-tree", tree, "-p", UPSTREAM,
             "-m", "Reconstructed Vodka Legacy 0.9.2 candidate"],
            env=env, text=True).strip()
        git(output, "reset", "--hard", commit)
        if git(output, "status", "--porcelain", "--untracked-files=all"):
            raise ValueError("candidate checkout is not clean")
        ledger.write_text(json.dumps(dict(manifest, candidate=True, production_ready=False,
                                          source_commit=commit), indent=2) + "\n", encoding="utf-8")
        print(f"Candidate source {commit}, tree {tree}")
    except Exception:
        git(repo, "worktree", "remove", "--force", output)
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--vodka", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--ledger", required=True, type=Path)
    args = p.parse_args()
    prepare(args.vodka.resolve(), args.out.resolve(), args.ledger.resolve())
