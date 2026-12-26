"""Append verified opaque subset selection and per-level capture receipts."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '10f8e8461fdd98faf1e99f637a4533cff9fdf41d'
BASE_WRAPPER = '7fb85764bce673e73f4e1a104e1304485f938e73'
BASE_MANIFEST_SHA = '0011f6f77738b80da42b96f473ff8ed3e196a41294a101105062957b622dea95'
PATCH = 'research/private-bvh-geometry-selection/geometry-selection.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-geometry-selection.patch'
GZIP_SHA = '30e5d717ed1bbe7627bb6db346c7d7b7f7bb54b28a265dcf7578951bd4811f33'
PATCH_SHA = '525e0003af9c5465524625c99ba285bd4d2b7566515304b4374358702631d011'
TREE = '17fc11f9bb0ec5ba8af4fe5856047e9102078ffe'
STAGE = 'isolated-private-bvh-geometry-selection'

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
        raise ValueError('copied cumulative manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong cumulative source')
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
