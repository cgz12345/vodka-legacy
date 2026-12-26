"""Keep exact title instance snapshots on GPU and join current private BLAS keys on the card."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'e0f86d6c77b2808fc216b07485a3a3dcc6cead2d'
BASE_WRAPPER = '4e0e5b5b20677c0bc2ebb6718e184d7e3dd59695'
BASE_MANIFEST_SHA = '2901e4642b570a83b5e1a49e4e6e57fc88451d0661e0ba943b71f286e5711f67'
PATCH = 'research/private-bvh-resident/resident-gpu.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-resident.patch'
GZIP_SHA = 'edf8297367dbed590054b3d656b7048ab75b4e0cf6714ab070ff0c55359539fb'
PATCH_SHA = 'c77aecefb25ef02f5efaf1bf579423065618392aa5eb92e773af3e73b1a53844'
TREE = '8fc422ca52e95d61fa9d59e6967eca06554e1cad'
STAGE = 'isolated-private-bvh-resident'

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
