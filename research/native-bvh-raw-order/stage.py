"""Append raw scalar-base addressing and UAV ordering to copied native BVH CAS."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '31a6e81a39c3fc5744f8a902daf958304890bc0e'
BASE_WRAPPER = '68a476d7ab73696a94b0cb4daf4ad27c1d7dce0e'
BASE_MANIFEST_SHA = 'f83ace44ec3929ae7ddb347d0a171b7584f411f63750560c0b5843fae4439ec9'
PATCH = 'research/native-bvh-raw-order/raw-order.patch.gz'
PATCH_NAME = 'maintenance-raw-order.patch'
GZIP_SHA = '0c10fa93415b18e34f37c84b0cd39199b5bf3c87819f59915a761665edf6b382'
PATCH_SHA = '3fb88d01a243ca7111d77f66236f093c04b8592e6933f2016b40956688a00a38'
TREE = '35088bb512e26ebe95498c8826fe7be4efb426cf'
STAGE = 'isolated-v100-native-bvh-raw-order'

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
        raise ValueError('copied native-BVH-CAS manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong isolated native-BVH-CAS source')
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
