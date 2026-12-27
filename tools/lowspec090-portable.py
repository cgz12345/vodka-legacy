"""Stage the verified Legacy developer cache mode on the pinned 0.9.0 runner."""
import argparse
import hashlib
import json
import pathlib
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile

Path = pathlib.Path
HERE = Path(__file__).resolve().parent
BASE = "e71f45ab581e2a6e4562e3dd4413ee72a29add5b"
PATCH = "a33432a33ca6e7198e4adcfaeb8a88a1cbbcd466b39edac486f23737be15a1d1"
INPUTS = {
    "apps/larp/src/main.rs": "04180d763fbc9da7b627ba7ea8c392f34d66c4e6",
    "apps/larp/src/shader_manifest.rs": "bce419c7bd6c03f9daf506b09389c4d4fe412238",
    "crates/larp-shader/build.rs": "1aa1c8add27ea8177bcc127a716970434fd4a112",
    "crates/larp-shader/src/emit/key.rs": "98124510239fdf0029d18d013aef2ea92a9887d4",
    "scripts/build-release.ps1": "d522ad19a572c6bb89d44acea4be744ae358c437",
    "scripts/lib/Proof.psm1": "9f808b0cdd1d0493c886455bcfbde80f65e888ce",
    "scripts/tests/build-release.ps1": "b198fbdaba091af5da2e381ef92337bdcd9bbc0a"
}
BUILD_ID = re.compile(rb"VODKA-BUILD-ID:([a-f0-9]{12}-[0-9]{14});")
CACHE = re.compile(rb"VODKA-SHADER-CACHE-MODE:([a-z-]+);")
EXES = {"vodka.exe", "vodka-launcher.exe"}


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def blob(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def patch_hunks():
    raw = (HERE / "vodka092_candidate/developer-source-key-package.patch").read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(raw).hexdigest() == PATCH, "Legacy developer patch digest mismatch")
    changes = {}
    for part in re.split(rb"(?m)^diff --git a/", raw)[1:]:
        path = part.partition(b" b/")[0].decode()
        require(path in INPUTS and path not in changes, "Unexpected Legacy patch path")
        changes[path] = []
        for h in re.split(rb"(?m)(?=^@@ )", part)[1:]:
            start = int(re.match(rb"@@ -(\d+)", h)[1])
            lines = h.splitlines(keepends=True)[1:]
            if path == "scripts/build-release.ps1" and start == 61:
                # Only the newer script has this preceding toolchain option.
                require(lines[0].strip() == b"[switch]$AllowSlowToolchain,", "Toolchain context drift")
                lines = lines[1:]
            old = b"".join(l[1:] for l in lines if l[:1] in (b" ", b"-"))
            new = b"".join(l[1:] for l in lines if l[:1] in (b" ", b"+"))
            require(old and new and old != new, "Empty patch section")
            changes[path].append((old, new))
    require(changes.keys() == INPUTS.keys() and sum(map(len, changes.values())) == 12,
            "Incomplete developer patch")
    return changes


def adapt(data, hunks):
    for old, new in hunks:
        require(data.count(old) == 1, "Missing or ambiguous Legacy context")
        data = data.replace(old, new, 1)
    return data


def git_head(root):
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()


def prepare(root):
    require(git_head(root) == BASE, "Unexpected native revision")
    pending = {}
    for path, hunks in patch_hunks().items():
        dest = root / path
        data = dest.read_bytes().replace(b"\r\n", b"\n")
        # One tracked key module has mixed line endings. Authenticate the
        # original blob first, then compare the normalized checkout exactly.
        original = subprocess.check_output(["git", "cat-file", "blob", BASE + ":" + path], cwd=root)
        require(not dest.is_symlink() and blob(original) == INPUTS[path]
                and original.replace(b"\r\n", b"\n") == data, "Native preimage mismatch for " + path)
        pending[path] = adapt(data, hunks)
    # Preserve the original launcher and its shader pack pin. The release
    # script keeps its normal checked-manifest path as the default.
    name = "scripts/build-release.ps1"
    pending[name] = adapt(pending[name], [(b"target-cpu=x86-64-v3", b"target-cpu=x86-64")])
    for path, data in pending.items():
        (root / path).write_bytes(data)
    print(json.dumps({"developer_patch_sha256": PATCH, "files": len(pending), "cpu": "x86-64"}))


def inspect_exe(raw, revision):
    require(raw[:2] == b"MZ" and len(raw) >= 64, "Invalid DOS header")
    off, = struct.unpack_from("<I", raw, 60)
    require(64 <= off <= len(raw) - 26 and raw[off:off+4] == b"PE\0\0", "Invalid PE header")
    require(struct.unpack_from("<H", raw, off+4)[0] == 0x8664
            and struct.unpack_from("<H", raw, off+24)[0] == 0x20b, "Expected x64 PE32+")
    ids = set(BUILD_ID.findall(raw))
    require(len(ids) == 1, "Missing or mixed program identities")
    build = ids.pop().decode("ascii")
    require(build.startswith(revision[:12] + "-"), "Program is from another source revision")
    return build


def verify(root, mode, dest):
    revision = git_head(root)
    require(revision != BASE, "Integrated checkout must have its own build ID")
    package = root / "dist/vodka-win64.zip"
    staged = root / "dist/vodka-win64"
    digest = sha(package)
    sums = (root / "dist/SHA256SUMS.txt").read_text(encoding="utf-8-sig")
    require(any(line.split() == [digest, package.name] for line in sums.lower().splitlines()),
            "Native SHA256SUMS mismatch")
    ids = set()
    shaders = 0
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        with zipfile.ZipFile(package) as z:
            files = [entry.filename for entry in z.infolist()]
            require(len({n.casefold() for n in files}) == len(files), "Archive name collision")
            for name in files:
                require("\\" not in name and ":" not in name and
                        all(p not in ("", ".", "..") for p in name.split("/")), "Unsafe ZIP entry")
                require(name in EXES | {"README.md", "CHANGELOG.md", "LICENSE", "scripts/get-runtimes.ps1"}
                        or name.startswith(("licenses/", "shader-replace/", "linux/")), "Unexpected archive file")
                if name.startswith("shader-replace/"):
                    require(Path(name).suffix in {".dxil", ".views", ".interface", ".cbvs", ".srvs", ".tsrvs", ".tuavs"},
                            "Unexpected shader payload")
            require(EXES | {"scripts/get-runtimes.ps1", "LICENSE"} <= set(files), "Incomplete portable package")
            require(z.testzip() is None, "ZIP failed CRC verification")
            z.extractall(out)
        for name in files:
            extracted = out / name
            require(sha(extracted) == sha(staged / name), "Staged and extracted bytes differ")
            if name.startswith("shader-replace/"):
                require(sha(extracted) == sha(root / "target" / name), "Fresh shader output mismatch")
                shaders += name.endswith(".dxil")
            if name in EXES:
                raw = extracted.read_bytes()
                ids.add(inspect_exe(raw, revision))
                if name == "vodka.exe":
                    require(set(CACHE.findall(raw)) == {mode.encode()}, "Incorrect shader identity mode")
        require(len(ids) == 1 and shaders > 0, "Unpaired programs or empty shader pack")
        require(sha(out / "scripts/get-runtimes.ps1") == sha(root / "scripts/get-runtimes.ps1"),
                "Runtime prerequisite script mismatch")
        key = [str(out / "vodka.exe"), "shader-key"]
        if mode == "source-only":
            key.append("--source-only")
        checked = subprocess.run(key, cwd=out, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        require(checked.returncode == 0, "Extracted runtime did not verify its shader keys")
        if mode == "source-only":
            require(re.search(rb"VODKA-SHADER-CACHE-MODE:source-only; sources [0-9a-f]{64}\b", checked.stdout),
                    "Missing verified source digest")
            rejected = subprocess.run(key[:-1], cwd=out, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            require(rejected.returncode != 0, "Developer runtime accepted as a checked-manifest release")
    build = ids.pop()
    # The native 0.9.0 ZIP has its identity embedded in both programs.
    # Keep extra CI metadata beside the unmodified package.
    name = "lowspec-090-nomesh-integration-" + mode + "-win64.zip"
    dest.mkdir(exist_ok=False)
    shutil.copyfile(package, dest / name)
    require(sha(dest / name) == digest, "Artifact copy mismatch")
    (dest / "SHA256SUMS.txt").write_text(digest + "  " + name + "\n", encoding="ascii")
    receipt = {"zip": name, "sha256": digest, "wrapper": git_head(HERE.parent),
               "runtime_base": BASE, "runner_commit": revision, "build_id": build, "machine": "AMD64",
               "cache_identity": mode, "compiled_replacements": shaders, "zip_verified": True,
               "paired_launcher": True, "full_nomesh_runtime_verified": False, "gameplay_verified": False,
               "final_v2": False}
    (dest / "integration.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prepare", "verify"])
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--mode", choices=["source-only", "profile-table"], required=True)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.source.resolve())
    else:
        verify(args.source.resolve(), args.mode, Path("portable-output"))
