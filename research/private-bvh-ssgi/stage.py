"""Append private CPU-built BVH SSGI to copied raw-order source."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '35088bb512e26ebe95498c8826fe7be4efb426cf'
BASE_WRAPPER = 'e74154a631e110179057dcc5ca38d166a2659f2b'
BASE_MANIFEST_SHA = 'f32b4a45243afd1655f28e1da335dae0f4d960997f3a718f63cb4f661c961c5f'
PATCH = 'research/private-bvh-ssgi/private-bvh.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-ssgi.patch'
GZIP_SHA = 'fe406d4581f70055ac53bccbf200988226ca9ee978d899aa5f5b3064afc60760'
PATCH_SHA = '293caa82428796ce6240357c2429e089b3406a1805b689486a53c589a2e85d86'
TREE = '758953e41ffb0a92df47c54cd46258dfb9329847'
STAGE = 'isolated-private-bvh-ssgi'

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
