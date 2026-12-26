"""Stage 3: actual translated mesh -> compute scratch output; no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage2 import stage, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "2baa2987a962fdb3fe0ed2afb76a6e61f4f5b581"
RAW = "a1170bad74bd5c63ffe2665a34d37084f3c2a83077c83a702471c76a21053ced"
GZ = "3f453f1ee2bdbc3ffcf28079cf0d53739b7de4b530ae512ab996925a44a3c0a6"

def stage3(out):
    out = out.resolve()
    archive = (HERE / "stage3-compute-scratch.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 3 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 3 patch mismatch")
    stage(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 2 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 3 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "mesh-compute-scratch-producer",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage3(parser.parse_args().out)
