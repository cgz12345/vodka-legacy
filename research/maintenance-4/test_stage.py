import hashlib, json, os, tempfile, unittest
from pathlib import Path
from stage import ROOT, MANIFEST, BASE, BASE_WRAPPER, PATCHES, MANIFEST_SHA256, BUNDLE, stage

class StageTest(unittest.TestCase):
    def setUp(self):
        self.original=(ROOT/MANIFEST).read_bytes()
        # Explicit pinned manifest from CI's Git archive of the tested wrapper.
        self.raw=(Path(os.environ.get('VODKA_STAGE_BASE_WRAPPER', ROOT))/MANIFEST).read_bytes()
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(),MANIFEST_SHA256)
        self.reader=lambda path:(ROOT/path).read_bytes()

    def test_replay_and_duplicate_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); m=root/MANIFEST; m.parent.mkdir(parents=True); m.write_bytes(self.raw)
            stage(root, self.reader)
            result=json.loads(m.read_text())
            self.assertEqual(result['source_tree'], PATCHES[-1][3])
            self.assertEqual(result['hardware_test_base'], BASE)
            self.assertEqual(result['hardware_test_wrapper'], BASE_WRAPPER)
            self.assertFalse(result['production_ready']); self.assertFalse(result['compact_experiment'])
            self.assertEqual(result['virage_bundle'],BUNDLE)
            self.assertEqual(result['maintenance_stage'],'isolated-hwm-firstperson-after-v100-retest')
            self.assertEqual(len(result['post_patches']),len(json.loads(self.raw)['post_patches'])+len(PATCHES))
            for _,name,sha,tree in PATCHES:
                self.assertEqual(hashlib.sha256((m.parent/name).read_bytes()).hexdigest(),sha)
                self.assertIn(dict(name=name,sha256=sha,source_tree=tree),result['post_patches'])
            with self.assertRaisesRegex(ValueError,'SHA256 mismatch'): stage(root,self.reader)
        self.assertEqual((ROOT/MANIFEST).read_bytes(),self.original)

    def test_live_refused(self):
        with self.assertRaisesRegex(ValueError,'refusing'): stage(ROOT,self.reader)

    def test_tampered_patch_and_manifest_refused_atomically(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=root/MANIFEST;m.parent.mkdir(parents=True);m.write_bytes(self.raw)
            with self.assertRaisesRegex(ValueError,'patch digest mismatch'):
                stage(root,lambda path: self.reader(path)+(b' ' if 'first-person-ownership' in path else b''))
            self.assertEqual(list(m.parent.iterdir()),[m]); self.assertEqual(m.read_bytes(),self.raw)
            m.write_bytes(self.raw+b' ')
            with self.assertRaisesRegex(ValueError,'SHA256 mismatch'): stage(root,self.reader)
            self.assertEqual(list(m.parent.iterdir()),[m])

if __name__=='__main__': unittest.main()
