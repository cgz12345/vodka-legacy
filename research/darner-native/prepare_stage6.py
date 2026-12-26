"""Stage 6: native explicit mesh pair PSOs and recorder, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage5 import stage5, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "77831ccd55b8a6dc9ad9d3f04692ecc1c57fd7d1"
RAW = "991d15e6dc58dc5c22c9f63dfd52f4ced6d3973d9f100d4f939d1a03ecc6c9a5"
GZ = "3fcf1c8080689c1adbd36db2a150c0773cff0bc6b8b3fee978f2830566703bf0"

def stage6(out):
    out = out.resolve()
    archive = (HERE / "stage6-native-pair-record.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 6 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 6 patch mismatch")
    stage5(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 5 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 6 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-mesh-pair-direct-record",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage6(parser.parse_args().out)
