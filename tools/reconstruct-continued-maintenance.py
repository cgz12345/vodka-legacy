#!/usr/bin/env python3
# Reconstruct the exact ordinary maintenance source tree without compiling or downloading anything.
import hashlib
import pathlib
import re
import subprocess
import sys
import zipfile

if len(sys.argv) != 4:
    raise SystemExit("Usage: reconstruct-continued-maintenance.py WRAPPER SOURCE_ZIP NEW_OUTPUT_DIR")

wrapper, archive, output = map(lambda p: pathlib.Path(p).resolve(), sys.argv[1:])
workflow = (wrapper / ".github/workflows/post-0101-maintenance.yml").read_text(encoding="utf-8")
patches = re.findall(r"@\{ Path='([^']+)'; Sha='([a-f0-9]{64})'; Tree='([a-f0-9]{40})' \}", workflow)
if not patches or len(patches) != workflow.count("@{ Path="):
    raise SystemExit("Cannot read complete ordered CI patch list")
def check_sha(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Digest mismatch: {path}")
def git(*args):
    return subprocess.check_output(["git", "-C", str(output), *args], text=True).strip()
def check_tree(expected):
    if git("write-tree") != expected:
        raise SystemExit("Reconstructed tree mismatch")
check_sha(archive, "66c1d8c1f9934eb0043c05d81e93bf8be7c6b5f165018e3c79580d7aa624a1ba")
for path, digest, _ in patches:
    check_sha(wrapper / path, digest)
output.mkdir()
with zipfile.ZipFile(archive) as z:
    z.extractall(output)
git("init", "-q")
git("config", "core.autocrlf", "false")
git("add", "-f", "--", ".")
executables = [
    "linux/build-native.sh", "linux/build.sh", "linux/common.sh",
    "linux/fetch-ffx.sh", "linux/run.sh", "linux/setup.sh",
    "linux/tests/fetch-ffx.sh", "linux/tests/launcher.sh"
]
for path in executables:
    full = output / path
    full.chmod(full.stat().st_mode | 0o111)
git("update-index", "--chmod=+x", "--", *executables)
check_tree("a9d3f0bba4267ae724b57a9cf281b1602397609d")
git("-c", "user.name=Legacy replay", "-c", "user.email=replay@example.invalid",
    "commit", "--no-gpg-sign", "-qm", "Exact v0.10.1 source archive")
for path, digest, tree in patches:
    git("apply", "--index", str(wrapper / path))
    check_tree(tree)
    print("Verified", path, tree)
git("diff", "--cached", "--check")
git("-c", "user.name=Legacy replay", "-c", "user.email=replay@example.invalid",
    "commit", "--no-gpg-sign", "-qm", "Cumulative maintenance source")
if git("status", "--porcelain"):
    raise SystemExit("Dirty reconstructed candidate")
print("Source tree:", git("rev-parse", "HEAD^{tree}"))
