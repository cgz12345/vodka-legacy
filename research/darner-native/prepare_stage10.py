"""Stage 10: exact ordinary R32_FLOAT SRV tables, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage9 import stage9, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "e0aac846bf0816090f018a7b42f11bc861924e5d"
RAW = "c6ecbe66efe16a38ce8f4144d13d57a4b5c83289794ef0c59b66893609e57bdd"
GZ = "6703765613af6e4788bacdaddf64230e8089ffa63caccb0b4b2d16fac0dd0f50"

def stage10(out):
    out = out.resolve()
    archive = (HERE / "stage10-title-typed.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 10 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 10 patch mismatch")
    stage9(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 9 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 10 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-exact-R32_FLOAT-SRV",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage10(parser.parse_args().out)
