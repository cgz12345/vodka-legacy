"""Offline checks on tracked blobs and the Windows release archive. Never starts the game."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile


def require(ok, what):
    if not ok:
        raise ValueError(what)


def check_source():
    gpu = "crates/larp-gpu/src/"
    def blob(rev, name):
        return subprocess.check_output(["git", "-C", "source", "show", rev + ":" + gpu + name])

    def pair(name):
        return blob("HEAD", name), blob("", name)

    frozen = "queue.rs queues.rs descriptor.rs descriptor fence.rs fence barriers.rs barriers heapfeed.rs heapfeed pieces.rs sparse.rs"
    subprocess.run(["git", "-C", "source", "diff", "--cached", "--exit-code", "HEAD", "--",
                    *(gpu + name for name in frozen.split())], check=True)
    old, new = pair("draw.rs")
    marker = b"pub(crate) fn execute_indirect("
    require(marker in old and old[:old.index(marker)] == new[:new.index(marker)], "upload state prefix")
    # Refusal logging from leaf 05 begins inside the indirect execution path.
    require(b"fn upload_block_match(" not in new, "indexed upload path present")
    old, new = pair("residency/async_paging.rs")
    require(old.split(b"fn prune(")[0] == new.split(b"#[derive(Debug, Clone, Copy, PartialEq, Eq)]\nenum Completion")[0],
            "paging enqueue and fence selection")
    def gate(data):
        return data.split(b"/// Submit a host command list batch", 1)[1].split(b"mod tests {", 1)[0]
    require(gate(old) == gate(new), "paging queue wait and CPU fallback")
    old, new = pair("host.rs")
    for call in [b"    crate::texevents::trim_pressure_spares();\n",
                 b"            crate::dlssfg::report_shared_resets();\n"]:
        require(new.count(call) == 1, "host exception")
        new = new.replace(call, b"")
    require(old == new, "unexpected host change")
    print("Checked submission, waits, upload binding, descriptor, barrier and sparse geometry boundaries")


def package():
    def digest(path):
        return sha256(path.read_bytes()).hexdigest()

    def text(name):
        return Path(name).read_text(encoding="utf-8-sig")

    commit, tree = text("source-identity.txt").splitlines()
    require(tree == os.environ["EXPECTED_TREE"], "source tree")
    archive = Path("vodka-legacy-v0.10.2-source.zip")
    src_hash = digest(archive)
    require(text("source-SHA256SUMS.txt").split()[:2] == [src_hash, archive.name], "source digest")
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None and z.comment.decode() == commit, "source archive commit or CRC")
    path = Path("source/dist/vodka-continued-win64.zip")
    win_hash = digest(path)
    require(any(line.split() == [win_hash, path.name] for line in text(path.parent / "SHA256SUMS.txt").splitlines()),
            "Windows digest")
    log = text("shader-key-equality.log")
    match = re.search(r"^key manifest ([0-9a-f]{16}) profiles (nvidia,amd,amd-rdna2,amd-rdna4,amd-wine) programs 25904$", log, re.M)
    require(match, "manifest receipt")
    binaries = {}
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None and len(set(z.namelist())) == len(z.namelist()), "Windows archive integrity")
        build = z.read("BUILD-ID.txt").decode().strip()
        require(re.fullmatch(commit[:12] + r"-[0-9]{14}", build), "build stamp")
        stamp = "VODKA-BUILD-ID:" + build + ";"
        require('version="0.10.2" build="' + stamp + '"' in log, "runtime identity")
        for name in ("vodka-continued.exe", "vodka-continued-launcher.exe"):
            exe = z.read(name)
            require(stamp.encode() in exe, name)
            binaries[name] = sha256(exe).hexdigest()
    receipt = dict(version="0.10.2", wrapper_commit=os.environ["GITHUB_SHA"],
                   source_commit=commit, source_tree=tree, build_id=build,
                   ci_run=int(os.environ["GITHUB_RUN_ID"]), package_sha256=win_hash,
                   source_archive_sha256=src_hash, exe_sha256=binaries,
                   manifest_receipt=match[1], cache_profiles=match[2].split(","), programs_per_profile=25904)
    Path("conservative-identity.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    {"source": check_source, "package": package}[sys.argv[1]]()
