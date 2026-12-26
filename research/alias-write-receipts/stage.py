"""Append the exact CI-tested alias receipt patch to *copied* maintenance 5."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'df46c44f2014e4a85d68f020f70ad486f50be48d'
BASE_WRAPPER = 'c7fe23eff1c6d22aa45e91d062dd57e102c8a48c'
BASE_MANIFEST_SHA = '698c515d9c27c888f2aa29d49fe3b4a81aba2e9256e52a776783672287a763d1'
PATCH = 'research/alias-write-receipts/alias-receipts.patch.gz'
PATCH_NAME = 'maintenance-alias-receipts.patch'
GZIP_SHA = '19a92911562f6851e06a4ddfc6028a297dd6a8b6ecd6fe00847341c2d768e135'
PATCH_SHA = '84e087e11ab61c596d9a7ad4394ee58cd28d13843a323839df50edaad26c98d3'
TREE = 'adfea1f8e668eb8ab719ffc68954424b9b66adaa'
STAGE = 'isolated-alias-write-receipts-092'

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
        raise ValueError('copied maintenance-5 manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong isolated maintenance-5 source')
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
