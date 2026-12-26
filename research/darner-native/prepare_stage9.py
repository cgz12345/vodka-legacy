"""Stage 9: dynamic title tables, copied CBVs and bounded raw root SRVs, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage8 import stage8, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "aaf1abce319d981873ba8b0e5395c6ba8e356194"
RAW = "38b1bcc9fa15f5d0dbd1880061044eb93599b9e19edb1d35535afed250b54a0e"
GZ = "25f58fb9fbfdc80f125feacf30b8d0aeb647b03b98b785ee22fce73e3daa5677"

def stage9(out):
    out = out.resolve()
    archive = (HERE / "stage9-title-dynamic.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 9 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 9 patch mismatch")
    stage8(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 8 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 9 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-dynamic-CBV-upload-bounded-root-SRV",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage9(parser.parse_args().out)
