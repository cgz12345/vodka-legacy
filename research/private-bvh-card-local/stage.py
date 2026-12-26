"""Keep all hot GPU BVH node/table reads device-local when exact asynchronous copy is ordered."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'f57faca4ecd82faa08f09d6ea821d67200d68762'
BASE_WRAPPER = 'e7eb32cfae494d4223eb9af7627f30a4d6b2bae8'
BASE_MANIFEST_SHA = 'e16e35cbf5b596a7a4cac837fb3ef0b08e16aa0e972be62dfb321f2c541347b0'
PATCH = 'research/private-bvh-card-local/resident-local-cache.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-card-local.patch'
GZIP_SHA = '2c372a725ea5d4e69082230443cee7f91440ca9fcf063ac7bc546eaee1c68a18'
PATCH_SHA = 'cf4948cc58a1febd974a7b6941b09a28ce52713f7cb4e395e30d647ccd485d38'
TREE = 'f4a40b2000516df94added3e2ca37b717d9562ea'
STAGE = 'isolated-private-bvh-card-local'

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
