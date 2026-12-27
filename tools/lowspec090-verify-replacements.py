"""Bind the disposable developer launcher to independently reproduced shader bytes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

BASE = "e71f45ab581e2a6e4562e3dd4413ee72a29add5b"
LAUNCHER = "launcher/src-tauri/src/pcsetup.rs"
RETIRED = "crates/larp-gpu/src/retired_shaders.rs"
SHADER_TREE = "7a7223d957f6b781fd288cfe4730bad55dac5d47"
BUILDER = "apps/larp/build.rs"
INPUTS = {
    LAUNCHER: "e6efbc40e9c97f90d873c8004b089f801d01076a",
    RETIRED: "d4c94d34c3f5e67f16473f8b7e742d5a30879fdf",
    BUILDER: "bf8c9d18ff2a2d7b7700425df87ed698cb6865ac",
    "apps/larp/build_support/shader_output.rs": "59c94c70c42f151180388834615cf8fe7fc502f9",
}
INVENTORY = "3fde65723aa17ea6ee4c32d51def7e86b4e5f0563e6c989d855213548b8a7714"
VARIANT = "191ecaed66eea3b1.compute.dxil"


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").digest()


def check_sources(root):
    require(git(root, "rev-parse", "HEAD:shaders").decode().strip() == SHADER_TREE,
            "Replacement source tree differs from the authorized base")
    require(not git(root, "status", "--porcelain", "--untracked-files=all", "--", "shaders"),
            "Dirty shader input tree")
    for name, oid in INPUTS.items():
        require(git(root, "rev-parse", BASE + ":" + name).decode().strip() == oid, "Unpinned shader input")
        expected = git(root, "cat-file", "blob", oid).replace(b"\r\n", b"\n")
        require((root / name).read_bytes().replace(b"\r\n", b"\n") == expected,
                "Changed launcher, inventory or compiler source")


def inventory(root):
    # Reconstruct the native active list from pinned source paths, never
    # from the files that happened to be in the build output directory.
    raw = re.sub(r"//.*$", "", (root / RETIRED).read_text(encoding="utf-8"), flags=re.M)
    lists = re.findall(r"(?ms)^[ \t]*const RETIRED:\s*&\[&str\]\s*=\s*&\[(.*?)\];", raw)
    require(len(lists) == 1, "Ambiguous shader retirement table")
    retired = set(re.findall(r'"([0-9a-f]{16}\.(?:compute|pixel|vertex|mesh))"', lists[0]))
    require(len(retired) == 18, "Unexpected retirement list")
    active = {}
    for p in (root / "shaders/replace").iterdir():
        if p.suffix not in {".hlsl", ".views", ".interface", ".cbvs", ".srvs", ".tsrvs", ".tuavs"}:
            continue
        if p.stem.lower() in retired:
            continue
        name = p.with_suffix(".dxil").name if p.suffix == ".hlsl" else p.name
        require(name not in active and p.is_file() and not p.is_symlink(), "Invalid source input")
        active[name] = p
    active["nvidia-od/" + VARIANT] = active[VARIANT]
    require(hashlib.sha256("\n".join(sorted(active)).encode()).hexdigest() == INVENTORY,
            "Unexpected replacement file inventory")
    return active


def measure(folder, active):
    digests = {}
    for name, source in active.items():
        path = folder / name
        require(path.is_file() and not path.is_symlink() and path.stat().st_size > 0, "Missing shader output")
        if name.endswith(".dxil"):
            with path.open("rb") as f:
                require(f.read(4) == b"DXBC", "Invalid DXIL container")
        else:
            require(path.read_bytes() == source.read_bytes(), "Generated shader sidecar differs from source")
        digests[name] = digest(path)
    require(digests[VARIANT] != digests["nvidia-od/" + VARIANT], "Lost independent optimization variant")
    return digests


def pack_digest(digests):
    # Same ordinal UTF-8 name, NUL, raw SHA-256 contract as the native packager.
    h = hashlib.sha256()
    for name in sorted(digests):
        h.update(name.encode() + b"\0" + digests[name])
    return h.hexdigest()


def compile_fresh(root, dest, dxc):
    app = root / "apps/larp"
    out = dest / "build/larp/out"
    out.mkdir(parents=True, exist_ok=False)
    binary = dest / "reproduce.exe"
    env = dict(os.environ, CARGO_MANIFEST_DIR=str(app), OUT_DIR=str(out),
               CARGO_CFG_TARGET_ENV="msvc", NUM_JOBS="4", DXC=str(dxc))
    for phase, cmd in [
        ("builder", ["rustc", "--edition=2024", "build.rs", "-o", str(binary)]),
        ("reproduction", [str(binary)]),
    ]:
        proc = subprocess.run(cmd, cwd=app, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if proc.returncode:
            codes = sorted(set(re.findall(rb"error\[E\d{4}\]|LNK\d{4}", proc.stdout)))
            raise SystemExit(f"Standalone native shader {phase} failed, compiler codes {codes}")


def reproduce(root):
    require(os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("SHADER_MODE") == "source-only",
            "Local metadata changes are restricted to the developer runner")
    check_sources(root)
    active = inventory(root)
    dxc = Path(os.environ["DXC"]).resolve(strict=True)
    require(dxc.name.lower() == "dxc.exe", "Missing selected SDK compiler")
    output = root / "target/shader-replace"
    work = root / "target/lowspec-reproduce"
    require(not work.exists() and not output.is_symlink(), "Expected a fresh work area")
    work.mkdir()
    # Pass A was produced by Cargo's mandatory vodka binary test. Pass B
    # invokes the same pinned Rust builder with an empty output directory.
    a = measure(output, active)
    output.rename(work / "cargo")
    compile_fresh(root, work / "second", dxc)
    b = measure(output, active)
    require(a == b, "Independent shader builds disagree, refusing to update launcher")
    output.rename(work / "standalone")
    check_sources(root)
    launcher = root / LAUNCHER
    raw = launcher.read_bytes()
    pins = list(re.finditer(rb'\bSHADER_PACK_SHA256\b[^=\r\n]{0,50}=\s*"([0-9a-f]{64})"', raw))
    require(len(pins) == 1, "Ambiguous launcher shader identity")
    start, end = pins[0].span(1)
    expected = pack_digest(a)
    changed = expected != pins[0][1].decode()
    if changed:
        # Change only the SHA field in this ephemeral checkout, before
        # compiling both programs with the same build ID. Nothing is pushed.
        launcher.write_bytes(raw[:start] + expected.encode() + raw[end:])
    print(json.dumps({"reproducible_shaders": len(a), "compiler_sha256": digest(dxc).hex(),
                      "previous_pin": pins[0][1].decode(), "reproduced_pin": expected,
                      "changed_developer_metadata": changed}))
    # The native release build must create a third output and enforce the
    # normal SHADER_PACK_SHA256 comparison before it can write the ZIP.


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    reproduce(parser.parse_args().source.resolve())
