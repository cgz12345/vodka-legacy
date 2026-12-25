#!/usr/bin/env python3
"""Package only the reconstructed LMB source build and generated runtime shaders."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

SHADER = re.compile(r"[0-9a-f]{16}\.(compute|pixel|vertex|mesh)(\.(hdr|vignette))?\.(dxil|views|interface)$")
VARIANTS = {"heap-2097152", "nvidia-od", "6_10"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(source, *args):
    return subprocess.check_output(["git", "-C", str(source), *args], text=True).strip()


def shader_files(source):
    generated = source / "target/shader-replace"
    expected = {}
    for p in (source / "shaders/replace").iterdir():
        if p.is_file() and p.suffix in {".hlsl", ".views", ".interface"}:
            expected[p.with_suffix(".dxil").name if p.suffix == ".hlsl" else p.name] = p
    if not expected:
        # Pinned LMB 0.8.1 ships the translator, not external replacements.
        # Its tracked README explicitly states this contract. A missing
        # source directory or an unexpected empty replacement set still fails.
        readme = source / "shaders/replace/README.md"
        if not readme.is_file() or "zero shipped `.hlsl` replacements" not in readme.read_text(encoding="utf-8"):
            raise ValueError("empty replacement set not declared by source")
    elif not any(p.endswith(".dxil") for p in expected):
        raise ValueError("replacement sidecars without HLSL source")
    files = {}
    for p in sorted(generated.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(generated)
        if p.is_symlink() or not SHADER.fullmatch(p.name) or any(d not in VARIANTS for d in rel.parts[:-1]):
            raise ValueError(f"unexpected generated replacement: {rel}")
        if p.name not in expected or not p.stat().st_size:
            raise ValueError(f"orphan/empty replacement: {rel}")
        if p.suffix == ".dxil":
            with p.open("rb") as f:
                if f.read(4) != b"DXBC":
                    raise ValueError(f"not a compiled DXIL container: {rel}")
        elif p.read_bytes() != expected[p.name].read_bytes():
            raise ValueError(f"sidecar differs from source: {rel}")
        files[f"bin/shader-replace/{rel.as_posix()}"] = p
    for name in expected:
        if f"bin/shader-replace/{name}" not in files:
            raise ValueError(f"missing required default shader or sidecar: {name}")
    for name, original in expected.items():
        if not name.endswith(".dxil"):
            continue
        text = original.read_text(encoding="utf-8")
        layout = any(line.strip() == '#include "view_heap_layout.hlsli"' for line in text.splitlines())
        required = []
        if layout:
            required.append("heap-2097152")
        if name == "191ecaed66eea3b1.compute.dxil":
            required.append("nvidia-od")
            if layout:
                required.append("nvidia-od/heap-2097152")
        for variant in required:
            if f"bin/shader-replace/{variant}/{name}" not in files:
                raise ValueError(f"missing required compiled variant: {variant}/{name}")
    return files


def package(source, ledger_file, out, wrapper_sha):
    ledger = json.loads(ledger_file.read_text(encoding="utf-8"))
    commit = git(source, "rev-parse", "HEAD")
    if ledger["source_commit"] != commit or ledger["source_tree"] != git(source, "rev-parse", "HEAD^{tree}"):
        raise ValueError("source identity mismatch")
    if git(source, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("tracked source modified after reconstruction")
    if not re.fullmatch("[0-9a-f]{40}", wrapper_sha):
        raise ValueError("invalid wrapper commit")
    out.mkdir(parents=True, exist_ok=False)
    files = {
        "bin/larp.exe": source / "target/release/larp.exe",
        "larp-launcher.exe": source / "launcher/target/release/larp-launcher.exe",
        "bin/shader_tune_table.json": source / "packaging/shader_tune_table.json",
        "LICENSE": source / "LICENSE",
        "CREDITS.md": source / "CREDITS.md",
        "SOURCE-LEDGER.json": ledger_file,
        **shader_files(source),
    }
    for name in ("bin/larp.exe", "larp-launcher.exe"):
        with files[name].open("rb") as f:
            if f.read(2) != b"MZ":
                raise ValueError(f"not a native Windows executable: {name}")
    shader_count = sum(name.startswith("bin/shader-replace/") and name.endswith(".dxil") for name in files)
    build = {
        "wrapper_commit": wrapper_sha, "source_commit": commit,
        "source_tree": ledger["source_tree"], "upstream_commit": ledger["upstream_commit"],
        "production_ready": False, "includes_game_assets": False,
        "compiled_override_count": shader_count, "uses_built_in_shader_translation": True,
        "variant": "minimal Windows x64; no optional vendor DLLs",
    }
    readme = """LMB Legacy 0.8.1 - DEVELOPMENT TEST ONLY
Extract into a new directory. Open larp-launcher.exe, select your own title
directory, and start with native/TAAU rendering, frame generation off.
Use a separate cache and do not mix executables or shaders with Vodka or older LMB.
Actual game and physical GPU compatibility have NOT been certified.
Uses Windows' own D3D12 runtime; optional vendor DLLs, SDL3 and Agility SDK
are not included. Keyboard/XInput fallback remains available; optional
upscaling/FG requiring vendor DLLs is outside this baseline test.
The pinned LMB source uses built-in shader translation and ships no external
HLSL replacements. A zero override count is expected; do not copy other
versions' shader replacements into this test.
No game content is packaged. Corresponding exact GPL source is provided
in the companion source ZIP. See BUILD.json and SHA256SUMS.txt.
"""
    metadata = {"BUILD.json": (json.dumps(build, indent=2) + "\n").encode(), "DEV-README.txt": readme.encode()}
    checksums = {name: sha(p) for name, p in files.items()}
    checksums.update({name: hashlib.sha256(data).hexdigest() for name, data in metadata.items()})
    metadata["SHA256SUMS.txt"] = "".join(f"{digest}  {name}\n" for name, digest in sorted(checksums.items())).encode()
    archive = out / f"lmb-legacy-dev-{wrapper_sha[:12]}.zip"
    with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name, p in sorted(files.items()):
            z.write(p, name)
        for name, data in sorted(metadata.items()):
            z.writestr(name, data)
    # Smoke the actual extracted artifact, not the build directory.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None or set(z.namelist()) != set(files) | set(metadata):
                raise ValueError("archive integrity/contents mismatch")
            z.extractall(root)
        if any(sha(root / name) != digest for name, digest in checksums.items()):
            raise ValueError("extracted package digest mismatch")
        schema = json.loads(subprocess.check_output([str(root / "bin/larp.exe"), "settings-schema", "--json"], cwd=root, timeout=60))
        if schema.get("format") != "larp.settings" or schema.get("commit") != commit or not schema.get("settings"):
            raise ValueError("packaged engine embedded source/schema mismatch")
        subprocess.run([str(root / "larp-launcher.exe"), "--self-test", "--fixture", "v0.6.0", "--no-spawn"], cwd=root, check=True, timeout=120)
    src_zip = out / f"lmb-legacy-source-{commit[:12]}.zip"
    subprocess.run(["git", "-C", str(source), "archive", "--format=zip", "-o", str(src_zip), commit], check=True)
    with zipfile.ZipFile(src_zip) as z:
        if z.testzip() is not None or "LICENSE" not in z.namelist() or "Cargo.lock" not in z.namelist():
            raise ValueError("corresponding source archive incomplete")
    (out / "SHA256SUMS.txt").write_text(f"{sha(archive)}  {archive.name}\n{sha(src_zip)}  {src_zip.name}\n", encoding="utf-8")
    print(f"Verified package: {archive.name}; {len(files)-6} generated shader files; source {commit}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--wrapper-sha", required=True)
    a = p.parse_args()
    package(a.source.resolve(), a.ledger.resolve(), a.out.resolve(), a.wrapper_sha)
