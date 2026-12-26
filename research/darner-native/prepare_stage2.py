"""Stage 2: checked console signature-to-scratch ABI, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import prepare, git, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "bc82e6511545ef3d1138040c8f51653fd2796a4e"
RAW = "424f9d59cbf63c8fc442afa2fc1a58c082e9b441d20ca63749a87fa64451b696"
GZ = "ebd7eef64ea86b3a5aa67bbae1bf8d0f0d1473f64544c252a5814def65283808"

def stage(out):
    out = out.resolve()
    archive = (HERE / "stage2-export-plan.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 2 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 2 patch mismatch")
    prepare(out)
    if git(out,"write-tree") != BASE:
        raise ValueError("stage 1 mismatch")
    git(out,"apply","--index","--whitespace=error-all","-",data=patch)
    if git(out,"write-tree") != TREE:
        raise ValueError("stage 2 source tree mismatch")
    print(json.dumps({"source_tree":TREE,"stage":"compiler-export-plan","production_ready":False}))
if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    stage(parser.parse_args().out)
