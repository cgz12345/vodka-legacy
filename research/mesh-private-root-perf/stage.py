"""Elide exact duplicate private root and constant bindings without changing geometry."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '8fc422ca52e95d61fa9d59e6967eca06554e1cad'
BASE_WRAPPER = 'ad93e271af172d7742559f789fe63bbd37cf7445'
BASE_MANIFEST_SHA = 'd5fa4d12498a37887798ed92a45e747ff709940246b3dfcbabaa05021828c260'
PATCH = 'research/mesh-private-root-perf/mesh-private-roots.patch.gz'
PATCH_NAME = 'maintenance-mesh-private-root-perf.patch'
GZIP_SHA = 'aa12d1b413754c90aebe86c49f31ce78cb29cc11e316ff55dce90b9a80b1dad7'
PATCH_SHA = 'dacbfd81e7b9fc9405df6118b0eda4a87960a4b5a23bc4631c6c5ece093b1518'
TREE = 'f57faca4ecd82faa08f09d6ea821d67200d68762'
STAGE = 'isolated-mesh-private-root-perf'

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
