"""Append individually-tested indexed DRED and raw page-crossing patches to copied M6."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '0672e3b0c2dde25e65a506ea43bd087646175c3b'
BASE_MANIFEST_SHA = '451407afc9ac2c6097f9606967f96c765f4ebb78c13a45bac529a4c0702b427e'
BASE_WRAPPER = '61400c9e82e66b8bace5d90e866662d85c9f87c5'
TREE = '672fe976891266f8ba6cb09692e0de0b544d7167'
STAGE = 'isolated-v100-retest-indexed-context-cross-page'
PATCHES = (
    ('research/dred-indexed-builder-context/contexts.patch.gz', 'maintenance-indexed-context.patch',
     'f828d827d5d9ef6a8ffbd427ac411e38548d2a60bc344907a20bffd60e88bd8c',
     '404b40d01a6f4e0e863e9f2d39df62aad96817bb22b5282bdf65357f140f00e0',
     '157e34f38ee47453f0c6bc447fb388038d821328'),
    ('research/raw-memory-cross-page/page-crossing.patch.gz', 'maintenance-raw-page-crossing.patch',
     '2d19b886a7d9b1f83b5a9e3bc7fd558982117db7724f70949d606b39a5d6ea12',
     '3d5f81d1d103ebadc18ca7c947e2de8afdca930f6239b4b86f6163943d078c79', TREE),
)
def digest(data):
    return hashlib.sha256(data).hexdigest()

def tracked_bytes(path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', 'HEAD:' + path])

def stage(wrapper, read=tracked_bytes):
    copied = (wrapper.resolve() / MANIFEST).resolve()
    if copied.is_relative_to(ROOT.resolve()):
        raise ValueError('refusing to mutate live wrapper')
    raw = copied.read_bytes()
    if digest(raw) != BASE_MANIFEST_SHA:
        raise ValueError('copied M6 manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('incorrect isolated source')
    pending = []
    for path, name, gz_sha, raw_sha, tree in PATCHES:
        dest = (copied.parent / name).resolve()
        if dest.parent != copied.parent or dest.exists() or any(p['name'] == name for p in manifest['post_patches']):
            raise ValueError('duplicate or escaped patch')
        zipped = read(path)
        if digest(zipped) != gz_sha:
            raise ValueError('archive digest mismatch')
        patch = gzip.decompress(zipped)
        if digest(patch) != raw_sha:
            raise ValueError('patch digest mismatch')
        pending.append((dest, patch, dict(name=name, sha256=raw_sha, source_tree=tree)))
    for dest, patch, receipt in pending:
        dest.write_bytes(patch)
        manifest['post_patches'].append(receipt)
    manifest.update(source_tree=TREE, candidate=True, production_ready=False,
                    compact_experiment=False, maintenance_stage=STAGE,
                    hardware_test_base=BASE, hardware_test_wrapper=BASE_WRAPPER)
    copied.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(f'Isolated next source {TREE}')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--copied-wrapper', type=Path, required=True)
    stage(p.parse_args().copied_wrapper)
