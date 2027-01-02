"""Stage 25: distinguish expired from live unready file handles; no game assets."""
import argparse, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage24 import stage24, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "a9b8913532953095d2e84f961f42ce0e698d10fd"
RAW = "195e33f10f01a3d8fb6590963a1b1b062468f1884b2159a6a8e6accda8bda9e5"

def stage25(out):
    out = out.resolve()
    patch = (HERE / "stage25-stale-file.patch").read_bytes()
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 25 patch mismatch")
    stage24(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 24 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 25 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-stale-file-view",
                      "production_ready": False}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage25(parser.parse_args().out)
