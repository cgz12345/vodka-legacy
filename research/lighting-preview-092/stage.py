"""Append the exact CI-tested lighting preview patch to *copied* maintenance 5."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '836d0aba93aaa0ec9071403b477363e4fac2e284'
BASE_WRAPPER = '48560ba30816622886ef5bcbec8a237e3f7e5540'
BASE_MANIFEST_SHA = 'f2a1dbb8cb3da6a644bca5d44879c1601081270df403932d0c78459bcc9af779'
PATCH = 'research/lighting-preview-092/lighting-preview.patch.gz'
PATCH_NAME = 'maintenance-lighting-preview.patch'
GZIP_SHA = 'c28448d3c21d29fedb610d2574c7421485b18fd9f655eb8b69186e909e73e5f0'
PATCH_SHA = '25ff8ec1198a8a38cec54fc8829026457d42277f794365df8da9889d7014ec65'
TREE = 'c612df3e57f35452231a99258b71bcd939ce7c1a'
STAGE = 'isolated-lighting-preview-092'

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
        raise ValueError('copied exposure candidate manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong isolated exposure candidate source')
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
