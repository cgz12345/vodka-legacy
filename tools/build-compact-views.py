import argparse
import re
import shutil
import subprocess
import struct
import tempfile
from pathlib import Path

MARKER = "compact-layout-v1.txt"
LAYOUT = "1000000,901694,901695,32768,65536"
PROFILES = {"compute": "cs_6_6", "pixel": "ps_6_6", "vertex": "vs_6_6", "mesh": "ms_6_6"}
SHADOW = "191ecaed66eea3b1.compute"
# #281's reviewed water tuning uses the original group meetings and is
# deliberately shared by both wave sizes. It has no fixed-Wave64 sibling.
NO_RAY_SHARED_WAVE = {"6f225b641c5b0708.compute.dxil"}
LITERALS = re.compile(r"\b(606782|606783)([uU]?)\b")
FORMULA = "(1u << 17u) - (1u << 18u)"
SIDECARS = (".views", ".interface", ".cbvs", ".srvs", ".tsrvs", ".tuavs")
REQUIRED_SUBS = ("", "no-ray", "no-ray64", "nvidia-od")
WAVE64_GI = {f"wave64/{h}.compute.dxil" for h in ("2dc364df5d3278b8", "34fb51b8a0312e82", "940c2635dc1312f4")}


def transform(text):
    text = LITERALS.sub(lambda m: str(int(m[1]) + 294912) + m[2], text)
    return text.replace(FORMULA, "(1u << 15u) - (1u << 16u)")


def dxbc_chunks(data):
    """Strictly read only the bounded DXBC chunk directory."""
    if len(data) < 32 or data[:4] != b"DXBC":
        raise ValueError("Invalid DXBC header")
    total, count = struct.unpack_from("<II", data, 24)
    if total != len(data) or count > (len(data) - 32) // 4:
        raise ValueError("Invalid DXBC size or chunk count")
    chunks = {}
    spans = []
    for index in range(count):
        (offset,) = struct.unpack_from("<I", data, 32 + index * 4)
        if offset < 32 + count * 4 or offset + 8 > len(data):
            raise ValueError("Invalid DXBC chunk offset")
        tag, size = struct.unpack_from("<4sI", data, offset)
        end = offset + 8 + size
        if end > len(data) or tag in chunks or any(offset < b and a < end for a,b in spans):
            raise ValueError("Overlapping, duplicate, or truncated DXBC chunk")
        chunks[tag] = data[offset+8:end]
        spans.append((offset, end))
    return chunks


def psv_contract(data):
    if len(data) < 8:
        raise ValueError("Truncated PSV")
    (runtime_len,) = struct.unpack_from("<I", data)
    at = 4 + runtime_len
    if at + 4 > len(data):
        raise ValueError("Truncated PSV runtime information")
    runtime = data[4:at]
    (count,) = struct.unpack_from("<I", data, at)
    if count == 0:
        return runtime, ()
    if at + 8 > len(data):
        raise ValueError("Truncated PSV resource table")
    (stride,) = struct.unpack_from("<I", data, at + 4)
    if stride < 16 or count > (len(data) - at - 8) // stride:
        raise ValueError("Invalid PSV resource layout")
    first = at + 8
    return runtime, tuple(data[first+i*stride:first+(i+1)*stride] for i in range(count))


def verify_pair(normal, compact):
    """Heap constants may change code, never stage metadata or resource bindings."""
    left, right = dxbc_chunks(normal), dxbc_chunks(compact)
    if b"DXIL" not in left or b"DXIL" not in right:
        raise ValueError("Missing DXIL program")
    for tag in (b"SFI0", b"RTS0", b"ISG1", b"OSG1", b"PSG1", b"ISGN", b"OSGN", b"PCSG"):
        if left.get(tag) != right.get(tag):
            raise ValueError(f"Shader binding/signature chunk changed: {tag!r}")
    if b"PSV0" not in left or b"PSV0" not in right:
        raise ValueError("Missing PSV0")
    if psv_contract(left[b"PSV0"]) != psv_contract(right[b"PSV0"]):
        raise ValueError("Shader PSV resource or runtime contract changed")


def inventory(root):
    result = {}
    subs = REQUIRED_SUBS + (("wave64",) if (root / "wave64").is_dir() else ())
    for sub in subs:
        directory = root / sub
        if not directory.is_dir():
            raise ValueError(f"Missing required shader directory: {directory}")
        for path in directory.iterdir():
            if not path.is_file() or path.suffix not in (".dxil", *SIDECARS):
                continue
            if sub and path.suffix != ".dxil":
                raise ValueError(f"Unexpected variant metadata: {path}")
            data = path.read_bytes()
            if path.suffix == ".dxil":
                if len(data) < 32 or data[:4] != b"DXBC":
                    raise ValueError(f"Invalid DXIL: {path}")
                signature = f"{len(data)}:{data[4:20].hex()}"
            else:
                signature = data.hex()
            result[path.relative_to(root).as_posix()] = signature
    if "wave64" in subs and {k for k in result if k.startswith("wave64/")} != WAVE64_GI:
        raise ValueError("Incomplete or foreign Wave64 GI variant inventory")
    return result


def manifest(normal, compact):
    if not normal or normal.keys() != compact.keys():
        raise ValueError(f"Different shader inventory: {sorted(normal.keys() ^ compact.keys())}")
    if any(not k.endswith(".dxil") and normal[k] != compact[k] for k in normal):
        raise ValueError("Different binding metadata")
    no_ray = {k.removeprefix("no-ray/") for k in normal if k.startswith("no-ray/") and k.endswith(".dxil")}
    no_ray64 = {k.removeprefix("no-ray64/") for k in normal if k.startswith("no-ray64/") and k.endswith(".dxil")}
    missing64 = no_ray - no_ray64 - NO_RAY_SHARED_WAVE
    orphan64 = no_ray64 - no_ray
    if not no_ray or not no_ray64 or missing64 or orphan64 or f"nvidia-od/{SHADOW}.dxil" not in normal:
        raise ValueError(f"Missing or unpaired required variant: missing Wave64={sorted(missing64)}, "
                         f"orphan Wave64={sorted(orphan64)}, NVIDIA shadow={f'nvidia-od/{SHADOW}.dxil' in normal}")
    wave64 = {k for k in normal if k.startswith("wave64/")}
    if wave64 and wave64 != WAVE64_GI:
        raise ValueError("Incomplete or foreign Wave64 GI variant inventory")
    return LAYOUT + "\n" + "".join(f"{k} {normal[k]} {compact[k]}\n" for k in sorted(normal))


def prepare_sources(source, transformed, include_wave64):
    dirs = ["replace", "nomesh-variants/no-ray", "nomesh-variants/no-ray64"]
    if include_wave64:
        dirs.append("nomesh-variants/wave64")
    for label in dirs:
        src, dest = source / "shaders" / label, transformed / label
        dest.mkdir(parents=True, exist_ok=True)
        for path in sorted(src.iterdir()):
            if path.is_file() and path.suffix in (".hlsl", ".hlsli", ".h"):
                (dest / path.name).write_text(transform(path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        if label in ("replace", "nomesh-variants/no-ray"):
            header = dest / "view_heap_layout.hlsli"
            if not header.is_file() or "(1u << 15u) - (1u << 16u)" not in header.read_text(encoding="utf-8"):
                raise ValueError("Unrecognized shader heap formula")


def compile_members(source, transformed, normal, output, before, dxc):
    counts = {}
    for name in sorted(before):
        rel = Path(name)
        label = rel.parent.as_posix()
        source_label = {
            ".": "replace", "no-ray": "nomesh-variants/no-ray",
            "no-ray64": "nomesh-variants/no-ray64", "nvidia-od": "replace",
            "wave64": "nomesh-variants/wave64",
        }[label]
        target = output / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if rel.suffix != ".dxil":
            original = source / "shaders" / "replace" / rel.name
            if original.read_bytes() != (normal / rel).read_bytes():
                raise ValueError(f"Normal metadata differs from source: {rel}")
            shutil.copyfile(original, target)
            continue
        if not re.fullmatch(r"[0-9a-f]{16}\.(compute|pixel|vertex|mesh)\.dxil", rel.name):
            raise ValueError(f"Unexpected shader name: {rel}")
        shader = transformed / source_label / rel.with_suffix(".hlsl").name
        if not shader.is_file():
            raise ValueError(f"No source for normal shader: {rel}")
        profile = PROFILES[rel.stem.split(".")[1]]
        cmd = [dxc, "-nologo", "-T", profile, "-E", "main", "-HV", "2021",
               "-Od" if label == "nvidia-od" else "-O3", "-Qstrip_reflect"]
        if label in ("no-ray", "no-ray64"):
            cmd.append("-DLARP_NO_RAY_TRACING=1")
        subprocess.run(cmd + [str(shader), "-Fo", str(target)], check=True)
        try:
            verify_pair((normal / rel).read_bytes(), target.read_bytes())
        except ValueError as exc:
            raise ValueError(f"{rel}: {exc}") from exc
        counts[label] = counts.get(label, 0) + 1
    return counts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--normal", type=Path, required=True)
    parser.add_argument("--dxc", required=True)
    args = parser.parse_args()
    source, normal = args.source.resolve(), args.normal.resolve()
    target = normal / "compact-views"
    if target.exists():
        raise SystemExit(f"Destination already exists: {target}")
    before = inventory(normal)
    with tempfile.TemporaryDirectory(prefix=".compact-", dir=normal) as temp:
        temp = Path(temp)
        staged = temp / "pack"
        transformed = temp / "source"
        prepare_sources(source, transformed, (normal / "wave64").is_dir())
        counts = compile_members(source, transformed, normal, staged, before, args.dxc)
        if before != inventory(normal):
            raise RuntimeError("Normal shader pack changed during compilation")
        (staged / MARKER).write_text(manifest(before, inventory(staged)), encoding="utf-8", newline="\n")
        if target.exists():
            raise RuntimeError(f"Destination already exists: {target}")
        staged.rename(target)
        print(f"Compact pack: {sum(counts.values())} DXIL ({counts}); {target}")


if __name__ == "__main__":
    main()
