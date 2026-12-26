"""Append the exact grouped fed snapshot scatter to copied maintenance 9."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '201154cb5172863d0932759ec4a8fd3e82d56ec3'
BASE_WRAPPER = 'bcf2abbffad2567e5ed80b83d225d7499f4370c1'
BASE_MANIFEST_SHA = '72b7e87569a4c3d8c4efb238c3806494c873c25045a6a21f94f5589448cef20c'
PATCH = 'research/vega64-grouped-scatter/grouped-scatter.patch.gz'
PATCH_NAME = 'maintenance-vega64-grouped-scatter.patch'
GZIP_SHA = 'ab25d991c6205c86a8db5bb99cd3f8bf64b5a26ce567b622aa4be7496fae00cd'
PATCH_SHA = 'a85ce4022268da1e187b352bf89a502b35a4c953ec1aa516514c338b57dbc17a'
TREE = '8dd6b4f3dc894853c298e987908a8b260ab3fac6'
STAGE = 'isolated-vega64-grouped-scatter-092'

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
        raise ValueError('copied maintenance-9 manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong isolated maintenance-9 source')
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
