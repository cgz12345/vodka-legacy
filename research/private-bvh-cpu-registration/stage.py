"""Append private BVH exact unmaterialized CPU registration to copied raw-order source."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '758953e41ffb0a92df47c54cd46258dfb9329847'
BASE_WRAPPER = '7e5f8167ef826591a3da5af6c4c121cc4ae7e6fc'
BASE_MANIFEST_SHA = 'a80a1cd8f69ca9b30d98137b78d022b055e7133da3c2edeec17f4da610ec68da'
PATCH = 'research/private-bvh-cpu-registration/registration.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-cpu-registration.patch'
GZIP_SHA = 'aefa63f305a14a16615982fedabbbbd1d95b284389d847ba013ff3a5367c394d'
PATCH_SHA = 'd7108a0a46ea6fd364c7795047cf2b512957088466e58790ce18ea545d10dd33'
TREE = 'a129dbbc5a124dcf029f0513af4ef04b90c4a3ac'
STAGE = 'isolated-private-bvh-cpu-registration'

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
