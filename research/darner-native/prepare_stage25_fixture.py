"""Stage 25 bounded GPU fixture; production code unchanged from stage 25."""
import argparse, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage25 import stage25, TREE as BASE

HERE = Path(__file__).resolve().parent
TREE = "dfe5a857aa75ae02f96562c4a16501a17033bf25"
RAW = "511db57d4dfa9d51eb6f0f9eb09873a57cd4c122b0bbcb4476ad6f4f97c171bb"

def stage25_fixture(out):
    out = out.resolve()
    patch = (HERE / "stage25-bounded-fixture.patch").read_bytes()
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("bounded fixture patch mismatch")
    stage25(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 25 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("bounded fixture source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-stale-file-view-bounded-test",
                      "production_ready": False}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage25_fixture(parser.parse_args().out)
