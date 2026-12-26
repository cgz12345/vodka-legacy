"""Append GPU BVH and community performance consolidation to copied raw-order source."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'f1da2a0a6bee2a7d2751acf3273c2a2c6cdbddc5'
BASE_WRAPPER = 'f3065f75825a6107bae875054f4c779aefb3955b'
BASE_MANIFEST_SHA = '8a3e20a04eb130ed1f90c44b09bf0137181f3944d946987fc2f588aaa591f4cf'
PATCH = 'research/gpu-community-perf/perf.patch.gz'
PATCH_NAME = 'maintenance-gpu-community-perf.patch'
GZIP_SHA = '1c9c9eb446c2aed384c3a382f9b5720a794aa890a20b126ff662b8e34e977f4e'
PATCH_SHA = '7f8d7660c9f008d797fa96533b4dcea26de7ea3a9ee4e98aed4334a554957313'
TREE = '7f30120b9cb90462939bc6706d0b7beefa948599'
STAGE = 'isolated-gpu-community-perf'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def tracked_bytes(path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', 'HEAD:' + path])

def stage(wrapper, read=tracked_bytes):
    copied = (wrapper.resolve() / MANIFEST).resolve()
    if copied.is_relative_to(ROOT.resolve()):
        raise ValueError('refusing to mutate live wrapper or its files')
    raw = copied.read_bytes()
    if digest(raw) != BASE_MANIFEST_SHA:
        raise ValueError('copied private BVH manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong isolated private BVH source')
    dest = copied.parent / PATCH_NAME
    if dest.exists() or any(p['name'] == PATCH_NAME for p in manifest['post_patches']):
        raise ValueError('duplicate patch')
    zipped = read(PATCH)
    if digest(zipped) != GZIP_SHA:
        raise ValueError('patch archive digest mismatch')
    patch = gzip.decompress(zipped)
    if digest(patch) != PATCH_SHA:
        raise ValueError('patch digest mismatch')
    dest.write_bytes(patch)
    manifest['post_patches'].append(dict(name=PATCH_NAME, sha256=PATCH_SHA, source_tree=TREE))
    manifest.update(source_tree=TREE, candidate=True, production_ready=False,
                    compact_experiment=False, maintenance_stage=STAGE,
                    hardware_test_base=BASE, hardware_test_wrapper=BASE_WRAPPER)
    copied.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(f'Isolated next source {TREE}')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--copied-wrapper', type=Path, required=True)
    stage(p.parse_args().copied_wrapper)
