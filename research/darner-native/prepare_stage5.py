"""Stage 5: explicit paired mesh pack ABI, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage4 import stage4, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "31414ae05980944df17fc667d8f35cda311dab1a"
RAW = "07d39d978ed1b758f911b30085f0906860103bca24f9dda634338920a0b48699"
GZ = "ba8be633bdce9ad318804dd1df1cccf2b151bac6f13bfadd1c6289b74f689356"

def stage5(out):
    out = out.resolve()
    archive = (HERE / "stage5-pair-pack.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 5 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 5 patch mismatch")
    stage4(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 4 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 5 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "mesh-compute-raster-pair-pack",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage5(parser.parse_args().out)
