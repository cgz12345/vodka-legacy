"""Append the exact crash-only software directory snapshot to copied maintenance 8."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '9e78da08bfc59d64ca428cf7a873a1d50e777b2e'
BASE_WRAPPER = '5a41080f70452f4cb357f91c532d139e6c1ddca6'
BASE_MANIFEST_SHA = '7a2635dad975ae97d8a43476a2b9e07e1ef7faa4e78e81f012097f19657e8918'
PATCH = 'research/raw-fault-crash-snapshot/raw-fault-snapshot.patch.gz'
PATCH_NAME = 'maintenance-raw-fault-snapshot.patch'
GZIP_SHA = '1ad062ee74d4f52639c991c59d3b66c940f48fe8f5a78200a1c0a07709385231'
PATCH_SHA = 'dc627611c6c8d6e4fa1a07ae6e907e20e65f6af2cd53bcf1a7c2067b6704919d'
TREE = '201154cb5172863d0932759ec4a8fd3e82d56ec3'
STAGE = 'isolated-v100-retest-raw-fault-snapshot'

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
        raise ValueError('copied maintenance-8 manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong isolated maintenance-8 source')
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
