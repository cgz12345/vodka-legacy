"""Append private BVH exact card input snapshots and streamed lifetime to copied raw-order source."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'a129dbbc5a124dcf029f0513af4ef04b90c4a3ac'
BASE_WRAPPER = 'd362470f8729f9db7e40a7b6db4252ac49686ede'
BASE_MANIFEST_SHA = '7357f075b5aadd08491d05652d42d777a6d1bf13e5ecdc19b5954bbf64225124'
PATCH = 'research/private-bvh-gpu-input/gpu-input.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-gpu-input.patch'
GZIP_SHA = '9cd255a881117716ef7883ca87ad5bd50ed117114b9e453349c9ecccfb708a94'
PATCH_SHA = 'c1d0e951c970cbae26689e1e7e4c62f64b09d88be904ec6d74a1ab183ec31e82'
TREE = 'f1da2a0a6bee2a7d2751acf3273c2a2c6cdbddc5'
STAGE = 'isolated-private-bvh-gpu-input'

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
