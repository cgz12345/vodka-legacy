"""Use legal disabled PSO descriptors in native WARP fixture and keep exact readbacks."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'f4a40b2000516df94added3e2ca37b717d9562ea'
BASE_WRAPPER = '49d7390b5485276ab1e0b59987308f569fe50fe9'
BASE_MANIFEST_SHA = '4e302cfe67c76b89fe002919635e6a8dd6ee100e40b75b6c9b06ef92a6012baa'
PATCH = 'research/mesh-root-warp-pso-fix/pso-fix.patch.gz'
PATCH_NAME = 'maintenance-mesh-root-warp-pso-fix.patch'
GZIP_SHA = 'ed3cff7cd011be989e711e35cc207c7ed08f5e749040e619a62070d5f885e5e1'
PATCH_SHA = '64ba5b930ddbe5cf4d7bd17e3b061e1dfd49d63394620ccf7c4c3b3f948cdcef'
TREE = 'a5b5c42dcd4ba9a4b272040ddb77bd7c1bd4e141'
STAGE = 'isolated-mesh-root-warp-pso-fix'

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
