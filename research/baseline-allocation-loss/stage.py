"""Append first terminal allocation-loss receipt to copied raw-order source."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '35088bb512e26ebe95498c8826fe7be4efb426cf'
BASE_WRAPPER = 'e74154a631e110179057dcc5ca38d166a2659f2b'
BASE_MANIFEST_SHA = 'f32b4a45243afd1655f28e1da335dae0f4d960997f3a718f63cb4f661c961c5f'
PATCH = 'research/baseline-allocation-loss/baseline-allocation-loss.patch.gz'
PATCH_NAME = 'maintenance-baseline-allocation-loss.patch'
GZIP_SHA = 'b564ddfc2dc3389bfa56389252248c796888b46f47026c5056c9cb92d81df2f3'
PATCH_SHA = '30c797ccbe00e2b8bc8a7a58c1994d735c2178cc4cc3c4d2b9d4e182b9b0aa71'
TREE = '582ed1dcff09b90baa5b44642ccbe62803aa8188'
STAGE = 'isolated-baseline-allocation-loss'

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
        raise ValueError('copied raw-order manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong isolated raw-order source')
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
