"""Stage 8: exact title ready-table CBV/SRV proofs, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage7 import stage7, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "112e3b8ecbc4cf2791596f1fa4c2e5337fea66e8"
RAW = "a765bc2184d9d9950e6ceb560d3d851328c254a055a61e6a0c69ab07a400c5c0"
GZ = "ff1c825f78c1a0e0aa3d7306293585bb950b6f86dce9b0d31b02cff4ee15b20b"

def stage8(out):
    out = out.resolve()
    archive = (HERE / "stage8-title-descriptors.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 8 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 8 patch mismatch")
    stage7(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 7 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 8 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-ready-CBV-SRV-preflight",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage8(parser.parse_args().out)
