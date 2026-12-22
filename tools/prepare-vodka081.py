"""Replay the checked Legacy overlay on the exact Vodka 0.8.1 source."""
import argparse
import gzip
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

from prepare_vodka_shaders import prepare

HERE = Path(__file__).resolve().parent
OVERLAY = HERE / "vodka081_candidate"
UPSTREAM = "da4549a766325faecbd58d7c0b830b1614d2b44b"
UPSTREAM_TREE = "204f8129ac662a9edfa45b92cbc3151420365c88"
LEGACY_BASE = "5df866d324069c4991508f8d14d1492eebae852e"


def git(repo, *args, capture=False):
    import subprocess
    return subprocess.run(
        ["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true",
         "-C", str(repo), *map(str, args)],
        check=True, stdout=subprocess.PIPE if capture else None,
        text=True, encoding="utf-8",
    ).stdout


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vodka", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    repo, out, ledger = (p.resolve() for p in (args.vodka, args.out, args.ledger))
    if out.exists():
        raise SystemExit(f"destination already exists: {out}")
    tree = git(repo, "rev-parse", f"{UPSTREAM}^{{tree}}", capture=True).strip()
    if tree != UPSTREAM_TREE:
        raise SystemExit(f"pinned upstream 0.8.1 tree mismatch: {tree}")
    manifest = json.loads((OVERLAY / "manifest.json").read_text(encoding="utf-8"))
    packed = b"".join(
        (OVERLAY / f"legacy-overlay.patch.gz.{i:02d}").read_bytes()
        for i in range(manifest["parts"])
    )
    if digest(packed) != manifest["overlay_sha256"]:
        raise SystemExit("Legacy 0.8.1 overlay digest mismatch")
    post_patches = manifest.get("post_patches", [])
    allowed = ("legacy-gpu-followup.patch", "arc-compute-startup.patch", "memory-exposure-diagnostics.patch", "vega-compat-locales.patch", "intel-lazy-ambient.patch", "ambient-local-spikes.patch", "underwater-wave64-arc.patch", "vega-legacy-sparse-alias.patch", "material-shadow-guards.patch", "mesh-indirect-coverage.patch", "wide-mesh-tinted-fill.patch", "legacy-08100.patch", "nvidia-wine-compute-run.patch", "mesh-eight-chunks.patch", "release-0810.patch", "mesh-wide-vertex-recompute.patch", "mesh-wide-fast-capacity.patch", "mesh-counted-uma.patch", "mesh-baseline-indexed-prep.patch", "release-0811.patch", "mesh-arena-adaptive-wide.patch", "mvfg-six-x.patch")
    names = [entry["name"] for entry in post_patches]
    if names != [name for name in allowed if name in names]:
        raise SystemExit("unexpected or out-of-order 0.8.1 follow-up patches")
    for entry in post_patches:
        if digest((OVERLAY / entry["name"]).read_bytes()) != entry["sha256"]:
            raise SystemExit(f"0.8.1 follow-up digest mismatch: {entry['name']}")
    with tempfile.TemporaryDirectory(prefix="vodka081-") as tmp:
        stage = Path(tmp) / "source"
        patch = Path(tmp) / "legacy-overlay.patch"
        patch.write_bytes(gzip.decompress(packed))
        git(repo, "worktree", "add", "--detach", stage, UPSTREAM)
        try:
            git(stage, "apply", "--index", "--check", patch)
            git(stage, "apply", "--index", patch)
            prepare(stage, HERE.parent / "larp" / "shaders" / "replace")
            git(stage, "add", "-A", "--", "shaders/nomesh-variants")
            sync_tree = git(stage, "write-tree", capture=True).strip()
            if sync_tree != manifest["sync_source_tree"]:
                raise RuntimeError(f"synchronized tree differs: {sync_tree}, expected {manifest['sync_source_tree']}")
            for entry in post_patches:
                followup = OVERLAY / entry["name"]
                git(stage, "apply", "--index", "--check", "--whitespace=error-all", followup)
                git(stage, "apply", "--index", "--whitespace=error-all", followup)
                followup_tree = git(stage, "write-tree", capture=True).strip()
                if followup_tree != entry["source_tree"]:
                    raise RuntimeError(f"follow-up tree differs for {entry['name']}: {followup_tree}")
            upstream_lock = git(repo, "show", f"{UPSTREAM}:launcher/src-tauri/Cargo.lock", capture=True)
            expected_lock = upstream_lock.replace(
                'name = "larp-launcher"\nversion = "0.8.1"',
                f'name = "larp-launcher"\nversion = "{manifest["release_version"]}"', 1,
            )
            if (stage / "launcher/src-tauri/Cargo.lock").read_text(encoding="utf-8") != expected_lock:
                raise RuntimeError("launcher dependency lock differs from upstream 0.8.1 beyond our package version")
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != manifest["source_tree"]:
                raise RuntimeError(f"candidate tree differs: {tree}, expected {manifest['source_tree']}")
            names = git(stage, "ls-files", "-z", capture=True).rstrip("\0").split("\0")
            hashes = {name: digest((stage / name).read_bytes()) for name in names}
            shutil.copytree(stage, out, ignore=shutil.ignore_patterns(".git"))
            ledger.parent.mkdir(parents=True, exist_ok=True)
            ledger.write_text(json.dumps(dict(
                vodka_commit=UPSTREAM, vodka_release_commit=UPSTREAM, upstream_tree=UPSTREAM_TREE,
                legacy_base_commit=LEGACY_BASE, integration_patch_sha256=manifest["overlay_sha256"],
                sync_source_tree=sync_tree, post_patches=post_patches,
                source_tree=tree, source_files_sha256=hashes, release_version=manifest["release_version"],
                candidate=True, production_ready=False,
            ), indent=2) + "\n", encoding="utf-8")
            print(f"Vodka 0.8.1 Legacy sync candidate: {tree} ({len(names)} tracked source files)")
        finally:
            git(repo, "worktree", "remove", "--force", stage)


if __name__ == "__main__":
    main()
