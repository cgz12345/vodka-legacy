"""Stage 11: native spilled title root constants, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage10 import stage10, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "4d21e373c5db40abcc204544368ed9551b560918"
RAW = "87a5291d1bdf37b35b716907b968579e8f37680e73e90d7d43a7843e49d00444"
GZ = "d2338381a23d2f4de1254704b6375f4e6838d86c3d2bc6a9a82de733f6913206"

def stage11(out):
    out = out.resolve()
    archive = (HERE / "stage11-title-spill.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 11 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 11 patch mismatch")
    stage10(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 10 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 11 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-spilled-b0-CBV-per-chunk",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage11(parser.parse_args().out)
