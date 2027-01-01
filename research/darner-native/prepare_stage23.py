"""Stage 23: multi-slot UAV source observation; no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage22 import stage22, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "467740e2a9f096164b25baecd757e0478a6b2d77"
RAW = "0e21f2f8cf2e70ee9c932a7d6c911307aec133e1d7df77b7719854fd17d95c80"
GZ = "5bb22da73223745f40c03881280717cdb028bf06fac32e4db355c7581e5e09ae"

def stage23(out):
    out = out.resolve()
    archive = (HERE / "stage23-uav-run-observation.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 23 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 23 patch mismatch")
    stage22(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 22 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 23 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-uav-run-observation",
                      "production_ready": False}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage23(parser.parse_args().out)
