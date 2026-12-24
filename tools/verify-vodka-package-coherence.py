"""Reject stale launcher/runtime executables or a mismatched shader pack."""
import argparse
import hashlib
import re
from pathlib import Path

MARKER = re.compile(rb"VODKA-BUILD-ID:([0-9a-f]{12}-\d{14});")
VALID_ID = re.compile(r"[0-9a-f]{12}-\d{14}")

def verify_identity(data, expected, label):
    if not VALID_ID.fullmatch(expected):
        raise ValueError("invalid expected build ID")
    ids = {x.decode("ascii") for x in MARKER.findall(data)}
    if ids != {expected}:
        raise ValueError(f"{label}: build ID mismatch, expected {expected!r}, found {sorted(ids)!r}")

def tree_hashes(root):
    files = {}
    folded = set()
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"missing or invalid shader directory: {root}")
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"symlink not permitted: {path}")
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        if name.casefold() in folded:
            raise ValueError(f"case-insensitive path collision: {name}")
        folded.add(name.casefold())
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    if not files or not any(name.endswith(".dxil") for name in files):
        raise ValueError(f"empty or missing compiled shader tree: {root}")
    return files

def verify_shader_maps(fresh, packaged):
    missing = sorted(fresh.keys() - packaged.keys())
    extra = sorted(packaged.keys() - fresh.keys())
    changed = sorted(k for k in fresh.keys() & packaged.keys() if fresh[k] != packaged[k])
    if missing or extra or changed:
        raise ValueError(f"shader pack differs: missing={missing}, extra={extra}, changed={changed}")

def verify_package(stage, fresh_shader_dir, expected):
    if (stage / "shader-replace").resolve() == fresh_shader_dir.resolve():
        raise ValueError("fresh shader directory must not be the packaged shader directory")
    recorded = (stage / "BUILD-ID.txt").read_text(encoding="utf-8-sig").strip()
    if recorded != expected:
        raise ValueError(f"BUILD-ID.txt differs: {recorded}")
    for name in ("vodka.exe", "vodka-launcher.exe"):
        verify_identity((stage / name).read_bytes(), expected, name)
    fresh = tree_hashes(fresh_shader_dir)
    packaged = tree_hashes(stage / "shader-replace")
    verify_shader_maps(fresh, packaged)
    return len(fresh)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", type=Path, required=True)
    p.add_argument("--fresh-shaders", type=Path, required=True)
    p.add_argument("--build-id", required=True)
    a = p.parse_args()
    try:
        count = verify_package(a.stage, a.fresh_shaders, a.build_id)
    except (OSError, ValueError) as err:
        p.exit(1, f"Package coherence check failed: {err}\n")
    print(f"Verified matching launcher/runtime build {a.build_id} and {count} shader files")
