"""Stage 19: observed exact title mesh argument provenance; no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage18 import stage18, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "75abcf65f342bbe39e8313587c37a5bb590bb538"
RAW = "9bc940f6be3c77ed0f1af0f01ce46151638eef16dcf1c22689dbef547658440a"
GZ = "6ceb56a7408a2632732ea279930e7528e3ba665fab56a0663f01414d24fe6feb"

def stage19(out):
    out = out.resolve()
    archive = (HERE / "stage19-title-indirect-provenance.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 19 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 19 patch mismatch")
    stage18(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 18 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 19 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-indirect-address-provenance",
                      "production_ready": False}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage19(parser.parse_args().out)
