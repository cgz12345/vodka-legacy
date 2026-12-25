"""Export a reviewed source commit as a verified Vodka 0.9.2 follow-up patch.

No fetch, checkout, commit, or push. By default export to an ordinary file;
--write-wrapper additionally updates this checkout's patch manifest.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
OVERLAY = HERE / "vodka092_candidate"


def git(repo, *args, env=None, data=None):
    return subprocess.run(
        ["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true",
         "-C", str(repo), *args],
        input=data, stdout=subprocess.PIPE, check=True, env=env,
    ).stdout


def oid(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError(f"Invalid Git object ID: {value!r}")
    return value


def export(candidate, ledger_path, name, output, *, overlay=OVERLAY, write_wrapper=False):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.patch", name):
        raise ValueError("Use a unique lowercase dash-separated .patch name")
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    manifest_path = overlay / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    base = oid(ledger["source_commit"])
    base_tree = oid(ledger["source_tree"])
    upstream = oid(ledger["upstream_commit"])
    if upstream != manifest["upstream_commit"] or ledger["upstream_tree"] != manifest["upstream_tree"]:
        raise ValueError("Ledger does not belong to this pinned upstream version")
    if git(candidate, "rev-parse", f"{base}^{{tree}}").decode().strip() != base_tree:
        raise ValueError("Ledger does not match the generated source baseline")
    if git(candidate, "rev-parse", f"{base}^").decode().strip() != upstream:
        raise ValueError("Ledger source commit is not based on the pinned upstream")
    if git(candidate, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Commit the intended source changes first; candidate must be clean")
    head = git(candidate, "rev-parse", "HEAD").decode().strip()
    if head == base:
        raise ValueError("No committed changes since the prepared source")
    try:
        git(candidate, "merge-base", "--is-ancestor", base, head)
    except subprocess.CalledProcessError as exc:
        raise ValueError("Candidate HEAD is not descended from the ledger source commit") from exc

    tree = git(candidate, "rev-parse", "HEAD^{tree}").decode().strip()
    if tree == base_tree:
        raise ValueError("No source-tree changes since the prepared source")
    git(candidate, "diff", "--check", base, head, "--")
    patch = git(candidate, "diff", "--binary", "--full-index", "--no-renames",
                "--no-ext-diff", "--no-textconv", base, head, "--")
    if not patch:
        raise ValueError("Empty patch")

    # Replay the bytes into an isolated index from the exact baseline, not
    # onto the contributor's live worktree. This proves the tree identity.
    with tempfile.TemporaryDirectory(prefix="vodka092-patch-index-") as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        git(candidate, "read-tree", base, env=env)
        git(candidate, "apply", "--cached", "--check", "-", env=env, data=patch)
        git(candidate, "apply", "--cached", "-", env=env, data=patch)
        replay = git(candidate, "write-tree", env=env).decode().strip()
        if replay != tree:
            raise ValueError(f"Replay tree {replay} differs from candidate {tree}")

    entry = {"name": name, "sha256": hashlib.sha256(patch).hexdigest(), "source_tree": tree}
    if write_wrapper:
        if manifest["source_tree"] != base_tree or manifest.get("post_patches", []) != ledger.get("post_patches", []):
            raise ValueError("Wrapper changed since preparation; replay/rebase first, or export a standalone patch")
        if name in {p["name"] for p in manifest.get("post_patches", [])}:
            raise ValueError("Patch name already exists in the manifest")
        output = overlay / name
    if output is None:
        raise ValueError("Choose --output or --write-wrapper")
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as f:
        f.write(patch)
    if write_wrapper:
        try:
            manifest.setdefault("post_patches", []).append(entry)
            manifest["source_tree"] = tree
            # Stage the replacement alongside the manifest for atomic rename.
            with tempfile.NamedTemporaryFile("w", dir=overlay, prefix=".manifest-", delete=False,
                                             encoding="utf-8", newline="\n") as f:
                tmp_path = Path(f.name)
                f.write(json.dumps(manifest, indent=2) + "\n")
            try:
                os.replace(tmp_path, manifest_path)
            finally:
                tmp_path.unlink(missing_ok=True)
        except Exception:
            output.unlink(missing_ok=True)
            raise
    print(json.dumps(dict(entry, source_commit=base, base_source_tree=base_tree,
                          candidate_commit=head, output=str(output)), indent=2))
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--name", required=True)
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--output", type=Path, help="Standalone patch to share; wrapper remains unchanged")
    destination.add_argument("--write-wrapper", action="store_true", help="Write patch and manifest in this wrapper checkout")
    args = parser.parse_args()
    try:
        export(args.candidate.resolve(), args.ledger.resolve(), args.name, args.output,
               write_wrapper=args.write_wrapper)
    except subprocess.CalledProcessError as exc:
        details = exc.stdout.decode("utf-8", errors="replace").strip() if exc.stdout else ""
        parser.exit(1, f"Git verification failed: {exc}\n{details}\n")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Patch export refused: {exc}\n")


if __name__ == "__main__":
    main()
