"""Stage 20: private GPU producer and submission ownership; no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage19 import stage19, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "2e17d20b7b62dce7ab4cdf0fbca8da05de524833"
RAW = "0da260377c713ef2c79a50fcc84998415af9298639e7f812b9f747bc6125a46b"
GZ = "1f8ed75caea97736edc17e13430b1609de1d9e2fdc68223802f05fa78c1db68d"

def stage20(out):
    out = out.resolve()
    archive = (HERE / "stage20-indirect-gpu-flight.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 20 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 20 patch mismatch")
    stage19(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 19 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 20 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-private-gpu-indirect-producer-flight",
                      "production_ready": False}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage20(parser.parse_args().out)
