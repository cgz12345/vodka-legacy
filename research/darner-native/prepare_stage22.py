"""Stage 22: prior single UAV binding observation; no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage21 import stage21, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "7fab4957a145c01de36d745b1e75200fa2782359"
RAW = "df73940d158065e5051fb4552864ca7176c988b960d22da0878fde51423f523d"
GZ = "9ca78a54569a473ba10a9713c478f549a9cb9b0477cc8945f4f60c94868a6fca"

def stage22(out):
    out = out.resolve()
    archive = (HERE / "stage22-prior-uav-observation.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 22 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 22 patch mismatch")
    stage21(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 21 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 22 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-prior-uav-observation",
                      "production_ready": False}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage22(parser.parse_args().out)
