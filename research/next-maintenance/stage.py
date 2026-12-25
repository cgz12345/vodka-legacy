"""Extend only a copied/reconstructed test wrapper; never alter the live candidate."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

BASE = "2a0348b98be14bae03a85ac560e6e0e6fec7fd49"
MANIFEST_SHA256 = "00fbb2827395ae0c132a753ebd39ab5e0af097d84b98f72f3eafc9f84252e99f"
PATCHES = (
    ("upscaler/xess-missing-resource/runtime-fix.patch", "maintenance-xess-resource-lock.patch",
     "ee1c9cecc4622ab4cbe9d9828c6a2a6deed081fed2e8c6b9f81c4964c1756786", "d433e9c7b24152f29a86cdc08e16572734487ba2"),
    ("memory-pressure/early-stream-relief/runtime-opt-in.patch", "maintenance-early-stream-relief.patch",
     "d1586c6be933223bd8fb5f3e2fd0825e84a02e811da10b3ed6bf0adca9a42c5f", "6b543361f672d40db027f4fd75d8e87f6c28ba92"),
    ("pipeline-latency/stall-replay/runtime-opt-in.patch", "maintenance-stall-replay.patch",
     "2a2e3439ade3ea2d629b4aa7d663e4755a6e6456e97a0a21dabd2d35840efcae", "dcfb99455becb40f9d279fe70979414725d8ea75"),
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tracked_bytes(path):
    root = Path(__file__).resolve().parents[2]
    name = path.resolve().relative_to(root).as_posix()
    # Git archive uses committed bytes, independent of Windows checkout CRLF.
    return subprocess.check_output(["git", "-C", str(root), "show", "HEAD:" + name])


def stage(copied_wrapper):
    root = Path(__file__).resolve().parents[1]
    original = root.parent / "tools/vodka092_candidate/manifest.json"
    copied = copied_wrapper.resolve() / "tools/vodka092_candidate/manifest.json"
    if copied.resolve() == original.resolve():
        raise ValueError("refusing to change live candidate manifest")
    if not copied.is_file():
        raise ValueError("expected copied pinned wrapper")
    raw = copied.read_bytes()
    if digest(raw) != MANIFEST_SHA256:
        raise ValueError("copied manifest SHA256 mismatch")
    manifest = json.loads(raw)
    if manifest["source_tree"] != BASE:
        raise ValueError("unexpected base source")
    additions = []
    for path, name, sha, tree in PATCHES:
        data = tracked_bytes(root / path)
        if digest(data) != sha:
            raise ValueError(f"patch digest mismatch: {path}")
        dest = copied.parent / name
        if dest.exists() or any(e["name"] == name for e in manifest["post_patches"]):
            raise ValueError(f"duplicate patch: {name}")
        additions.append((dest, data, dict(name=name, sha256=sha, source_tree=tree)))
    for dest, data, entry in additions:
        dest.write_bytes(data)
        manifest["post_patches"].append(entry)
    manifest.update(source_tree=PATCHES[-1][3], candidate=True, production_ready=False,
                    compact_experiment=False, maintenance_stage="isolated-testing-only",
                    hardware_test_base=BASE)
    copied.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Isolated maintenance source target {manifest['source_tree']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copied-wrapper", type=Path, required=True)
    stage(parser.parse_args().copied_wrapper)
