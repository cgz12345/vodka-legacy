"""Append the exact raw table-view address preflight to copied maintenance 7."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '672fe976891266f8ba6cb09692e0de0b544d7167'
BASE_WRAPPER = '8f21481dfc429dc97237f858666f6529f37919e8'
BASE_MANIFEST_SHA = '209aa1d085fc7a915c8b66b7f5367d3d79d1d07773491e5771f6c886e6846d40'
PATCH = 'research/raw-table-view-preflight/raw-table-view.patch.gz'
PATCH_NAME = 'maintenance-raw-table-view.patch'
GZIP_SHA = '28942bab44a3057305794814b2f651629f4769ad1da6d4fbfe576d5d550da0f6'
PATCH_SHA = 'b28456a4346393fef6f4b4b2ac5bb1e0704eb0c28b6cc60882d9d458c6cf4065'
TREE = '9e78da08bfc59d64ca428cf7a873a1d50e777b2e'
STAGE = 'isolated-v100-retest-raw-table-address'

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
        raise ValueError('copied maintenance-7 manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong isolated maintenance-7 source')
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
