"""Stage 4: explicit scratch-consuming vertex form and raster ABI; no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage3 import stage3, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "e05909bd492871bead3ac2942ab75475e7639825"
RAW = "fb7a845ecda976a25ad3a1942e28dffa23ee18ee4b7aab8f88ac66c188c47422"
GZ = "6362655f72a12b58d91ee99fe9303ca3f8a968d5864c80d80041274253506278"

def stage4(out):
    out = out.resolve()
    archive = (HERE / "stage4-unpack-raster.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 4 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 4 patch mismatch")
    stage3(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 3 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 4 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "mesh-compute-raster-unpack",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage4(parser.parse_args().out)
