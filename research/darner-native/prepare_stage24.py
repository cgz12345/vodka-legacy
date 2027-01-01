"""Stage 24: exact UAV register correlation; no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage23 import stage23, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "50505f7a513c198d0c7dd0a16f91961e4d857b83"
RAW = "8652b5ceb86c5720462c12e0d51cc1d4600a958a8d555f25f510afa9d65a8419"
GZ = "2845ab45f60926b79736c3314328404fc4293a9959168c5ee45f1f3b84b73c5d"

def stage24(out):
    out = out.resolve()
    archive = (HERE / "stage24-uav-register-correlation.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 24 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 24 patch mismatch")
    stage23(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 23 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 24 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-uav-register-correlation",
                      "production_ready": False}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage24(parser.parse_args().out)
