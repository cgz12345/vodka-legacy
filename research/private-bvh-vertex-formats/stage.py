"""Enable exact original vertex layouts in the private geometry capture."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '17fc11f9bb0ec5ba8af4fe5856047e9102078ffe'
BASE_WRAPPER = '5d88b56ece1169e3e716134498e31a78e566142f'
BASE_MANIFEST_SHA = '7e7a3d18d4d6fc0c28934636e223d3d1d9c99f09edac80e952633cc028eb9e1a'
PATCH = 'research/private-bvh-vertex-formats/vertex-formats.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-vertex-formats.patch'
GZIP_SHA = 'b72b6575ade59949cba3181d6f58a82cd1f5466bbf6bc7d3156fbb9b75798165'
PATCH_SHA = 'e204dbea5e4420bfeb6d034504f0bc47359513768cd195d3416bdadf51e0e0cb'
TREE = 'e0f86d6c77b2808fc216b07485a3a3dcc6cead2d'
STAGE = 'isolated-private-bvh-vertex-formats'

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
