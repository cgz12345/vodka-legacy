"""Stage 7: opt-in direct title mesh path and submission ownership, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage6 import stage6, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "6765ca446d452b627c49e4a3ff034965cf765631"
RAW = "c826a0096858ae610a315b0b866f03b73d69dfcf1a559d58aadd5b8bf6a2590f"
GZ = "887bde32c37f53ce305fb3497d50be054571e26ef7c9e2483ccf24ab485db764"

def stage7(out):
    out = out.resolve()
    archive = (HERE / "stage7-title-direct.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 7 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 7 patch mismatch")
    stage6(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 6 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 7 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-direct-mesh-constant-preflight",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage7(parser.parse_args().out)
