"""Append the exact CI-tested MVFG pacing recovery patch to *copied* maintenance 5."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'e6ad8ab9dc650d1cac86363263a39a6999ae9644'
BASE_WRAPPER = '492e344a1eae33a7f30a91b618c6f530695b7ccc'
BASE_MANIFEST_SHA = '7aede7ec7cfd18ebeddfb94f8521754232d43582d1d648a1c92cbed6cbb1b786'
PATCH = 'research/mvfg-pacing-recovery-092/pacing-recovery.patch.gz'
PATCH_NAME = 'maintenance-mvfg-pacing-recovery.patch'
GZIP_SHA = '7b1eefa6aa182f519b94c599ff80288c3fa96c596c7a583d2aab31ccbf29d912'
PATCH_SHA = '3c4a428784d35019de0d3b16bc806ecdff2943aa9cc8e53701ef43d6067c0ceb'
TREE = '7970c52de8a9fdfad9b6251711876273ea4c5fdd'
STAGE = 'isolated-mvfg-pacing-recovery-092'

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
        raise ValueError('copied MVFG manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong isolated MVFG source')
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
