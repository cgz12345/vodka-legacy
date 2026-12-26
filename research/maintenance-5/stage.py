"""Append verified independent research patches to an exact *copy* of the V100 candidate."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = 'f5e7036d9f7408aa820262cb3779b3109368f17c'
BASE_WRAPPER = '72fb6f46659201501929ec3da67f8ab2fed0f60b'
MANIFEST = 'tools/vodka092_candidate/manifest.json'
MANIFEST_SHA256 = 'c8bc6d4e08f7811b699c253c7b7001d44749d0d637a504d72abc7d94c2318223'
PATCHES = (
    ('mesh-arena/arena-probe.patch', 'maintenance-mesh-arena-probe.patch',
     '80e081ae1c56d34017e23de2015bba97bcdcf3b865dbfdd62927b06dc760fba9', '945fd106bed1448c154b95239ed2dd91ffb78f8f'),
    ('dstorage-reserve/dstorage-reserve.patch', 'maintenance-dstorage-reserve.patch',
     '3ee673cf7d00f8765ab9cf77680e69ad5d283a47253dc5596b124f9ceb4bd17a', 'a911666fab4246155c4164c5b98506df89f7cd45'),
    ('virage-bundled-launcher/bundled-launcher.patch', 'maintenance-virage-bundled-launcher.patch',
     '75a911352f6425855be174db84943ec194bf45f105e3b4612b1750257bda2259', 'b45fcee5b3fb6a39d9ae2cecfceb058a77ac0359'),
    ('maintenance-2/arena-runtime-only.patch', 'maintenance-arena-runtime-only.patch',
     '974daead7dc1cb412657d7be21aa4be16a3b413ccb31e8670e6946c642230c8a', '389e484680abdda4ab1136e26712bada22d0a33c'),
    ('maintenance-3/combined-traces.patch', 'maintenance-combined-traces.patch',
     '804e4f93da6d696de3de2c439653e1df3115abd66930c5193cabfc72ec1e53b9', '1edff33d3a4f7a52b9e7e83864345c33d1672474'),
    ('maintenance-3/cpu-report-link.patch', 'maintenance-cpu-report-link.patch',
     '72a86fd551c10268e3b0d529ed31ac96f97e39a142c10171181580dfc5797a01', 'd19c803f83564302b541ce7de0c55944d8990308'),
    ('hwm-id-lazy/lazy-id.patch', 'maintenance-hwm-lazy-id.patch',
     '55ac803f1b4ba351086456461627a21c9b935e40ae81144d22718617e8053100', '42494ea00b52456dd4ac8f4af4a90e88f72a09b4'),
    ('first-person-ownership/ownership.patch', 'maintenance-first-person-ownership.patch',
     '8db626b310eb83a36cdebb1b19e6c7a79be2bc20798b66f417887e55af102401', '3242b43582a894664b6a9c2136c5f2bf44baff45'),
    ('retest-72fb6f4/tla-input-and-fault-evidence.patch', 'maintenance-tla-input-and-fault-evidence.patch',
     '3e5c99989ca48ee4e2941039f88205905f36cfb793b97bf058070caecd8f6113', 'df46c44f2014e4a85d68f020f70ad486f50be48d'),
)
BUNDLE = {'workflow_run':51838008063,'artifact':17869320208,
          'app_sha256':'fc12a27c282de7822a6bb8ef63298bf1a2efb0941b09b3d3c9ca279c8e3ccb6f',
          'source_sha256':'a85bd44d33db0b56c2d46cc93df5a2561e220cdcd49fc01ddde15fe1291f646b'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tracked_bytes(path):
    # Canonical committed bytes, independent of the Windows checkout's CRLF.
    return subprocess.check_output(['git','-C',str(ROOT),'show','HEAD:' + path])


def stage(wrapper, read=tracked_bytes):
    original = (ROOT / MANIFEST).resolve()
    copied = (wrapper.resolve() / MANIFEST).resolve()
    if copied == original or copied.is_relative_to(ROOT.resolve()):
        raise ValueError('refusing to mutate live wrapper or its files')
    if not copied.is_file():
        raise ValueError('expected copied pinned candidate manifest')
    raw = copied.read_bytes()
    if digest(raw) != MANIFEST_SHA256:
        raise ValueError('copied manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('unexpected base source')
    additions = []
    for path, name, sha, tree in PATCHES:
        data = read('research/' + path)
        if digest(data) != sha:
            raise ValueError(f'patch digest mismatch: {path}')
        dest = copied.parent / name
        if dest.exists() or any(p['name'] == name for p in manifest['post_patches']):
            raise ValueError(f'duplicate patch: {name}')
        additions.append((dest,data,dict(name=name,sha256=sha,source_tree=tree)))
    for dest,data,entry in additions:
        dest.write_bytes(data)
        manifest['post_patches'].append(entry)
    manifest.update(source_tree=PATCHES[-1][3], candidate=True, production_ready=False,
        compact_experiment=False, maintenance_stage='isolated-v100-retest-input-fault-evidence',
        hardware_test_base=BASE, hardware_test_wrapper=BASE_WRAPPER, virage_bundle=BUNDLE)
    copied.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(f'Isolated next source {manifest["source_tree"]}')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--copied-wrapper',type=Path,required=True)
    stage(p.parse_args().copied_wrapper)
