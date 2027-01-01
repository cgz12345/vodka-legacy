"""Stage 21: title indirect recording provenance; no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage20 import stage20, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "0163999e248090c6cb4e2b786ab871848cda84ba"
RAW = "13af82749b284fb416e08238034451b9b0e20b3340a3eb3aaf97d7971797e240"
GZ = "7aae7685271404610af3a5bc0d80cfb3ee7864da995ded9b81653919b186dcde"

def stage21(out):
    out = out.resolve()
    archive = (HERE / "stage21-title-indirect-record.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 21 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 21 patch mismatch")
    stage20(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 20 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 21 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-recording-provenance",
                      "production_ready": False}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage21(parser.parse_args().out)
