import argparse
import hashlib
import re
from pathlib import Path

SHADER = re.compile(r"[0-9a-f]{16}\.(compute|pixel|vertex|mesh)\.(hlsl|views|interface|cbvs|srvs|tsrvs|tuavs)")
SHADOW = "191ecaed66eea3b1.compute"
VARIANTS = ("heap-2097152", "no-ray", "no-ray/heap-2097152", "no-ray64", "no-ray64/heap-2097152")


def expected(source):
    result = {}
    for file in sorted((source / "shaders/replace").iterdir()):
        if file.is_file() and SHADER.fullmatch(file.name):
            name = file.with_suffix(".dxil").name if file.suffix == ".hlsl" else file.name
            result[name] = file
    for label in VARIANTS:
        for file in sorted((source / "shaders/nomesh-variants" / label).glob("*.hlsl")):
            if SHADER.fullmatch(file.name):
                result[f"{label}/{file.with_suffix('.dxil').name}"] = file
    for label in ("nvidia-od", "nvidia-od/heap-2097152"):
        result[f"{label}/{SHADOW}.dxil"] = result[f"{'heap-2097152/' if '/' in label else ''}{SHADOW}.dxil"]
    if f"e4a9f58e3acfcf7b.compute.interface" not in result:
        raise ValueError("source missing required decal interface")
    return result


def digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
        return h.hexdigest()


def verify(source, deployment, compiled=None):
    entries = expected(source)
    errors = []
    for name, origin in entries.items():
        path = deployment / name
        if not path.is_file():
            errors.append(f"missing {name}")
            continue
        if name.endswith(".dxil"):
            with path.open("rb") as stream:
                if stream.read(4) != b"DXBC" or path.stat().st_size < 32:
                    errors.append(f"invalid DXIL container {name}")
        elif digest(path) != digest(origin):
            errors.append(f"metadata differs from source {name}")
        if compiled is not None:
            reference = compiled / name
            if not reference.is_file() or digest(path) != digest(reference):
                errors.append(f"differs from fresh build {name}")
    for path in deployment.rglob("*"):
        if path.is_file() and path.suffix in (".dxil", ".views", ".interface", ".cbvs", ".srvs", ".tsrvs", ".tuavs"):
            relative = path.relative_to(deployment).as_posix()
            if relative not in entries:
                errors.append(f"unexpected {relative}")
    if errors:
        raise ValueError("\n".join(errors))
    return len(entries), sum(name.endswith(".dxil") for name in entries)


def fingerprint(source, deployment):
    """Hash the exact validated pack, including relative paths of variants."""
    verify(source, deployment)
    result = hashlib.sha256()
    for name in sorted(expected(source)):
        result.update(name.encode("utf-8") + b"\0")
        result.update(bytes.fromhex(digest(deployment / name)))
    return result.hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--deployment", type=Path, required=True)
    parser.add_argument("--compiled", type=Path)
    parser.add_argument("--fingerprint", action="store_true")
    args = parser.parse_args()
    try:
        total, dxil = verify(args.source, args.deployment, args.compiled)
        if args.fingerprint:
            print(fingerprint(args.source, args.deployment))
            parser.exit()
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Shader deployment verification failed:\n{error}\n")
    print(f"Verified {total} shader files, {dxil} DXIL containers")

