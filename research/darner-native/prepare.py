"""Reconstruct pinned open-source Darner Native stage 1; never read game files."""
import argparse
import gzip
import hashlib
import json
import subprocess
from pathlib import Path

UPSTREAM = "https://git.gtahub.st/TrustNo1/Darner.git"
COMMIT = "b71ed8599c0f9f07d39a3141ee0c099b9b441eae"
BASE = "1a8ce4c4d33f81cd9457086eedcc2916cb4df140"
TREE = "10837365f38bb7c52a2ff599e67c45d26397299f"
RAW = "79d9685f782a5c7484f48d202854ae83ec3ecd4e38071beade4c1ec1cc3a60c2"
GZ = "1ab60d775228435e700259ebdd2a84b2161e3e1d904c7cad20150668a6faec9b"
HERE = Path(__file__).resolve().parent

def git(root, *args, data=None):
    return subprocess.check_output(["git", "-C", str(root), *args], input=data).decode().strip()

def prepare(out):
    out = out.resolve()
    if out.exists():
        raise ValueError("refusing existing destination; use an isolated fresh directory")
    blob=(HERE/"stage1-layout.patch.gz").read_bytes()
    if hashlib.sha256(blob).hexdigest()!=GZ:
        raise ValueError("patch archive digest mismatch")
    patch=gzip.decompress(blob)
    if hashlib.sha256(patch).hexdigest()!=RAW:
        raise ValueError("patch digest mismatch")
    out.mkdir(parents=True)
    git(out,"init","-q")
    git(out,"config","core.autocrlf","false")
    git(out,"fetch","--depth=1",UPSTREAM,COMMIT)
    git(out,"checkout","--detach","FETCH_HEAD")
    if git(out,"rev-parse","HEAD")!=COMMIT or git(out,"rev-parse","HEAD^{tree}")!=BASE:
        raise ValueError("exact upstream identity mismatch")
    git(out,"apply","--index","--whitespace=error-all","-",data=patch)
    if git(out,"write-tree")!=TREE:
        raise ValueError("exact patched tree mismatch")
    print(json.dumps({"upstream":UPSTREAM,"commit":COMMIT,"base_tree":BASE,
                      "source_tree":TREE,"stage":"checked-layout-only","production_ready":False}))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    prepare(p.parse_args().out)
