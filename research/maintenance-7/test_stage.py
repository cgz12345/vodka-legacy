import json, os, tempfile, unittest
from pathlib import Path
from stage import ROOT, MANIFEST, BASE_MANIFEST_SHA, BASE, BASE_WRAPPER, PATCHES, TREE, STAGE, digest, stage

class StageTest(unittest.TestCase):
    def setUp(self):
        self.original = (ROOT/MANIFEST).read_bytes()
        self.raw = (Path(os.environ['VODKA_STAGE_BASE_WRAPPER'])/MANIFEST).read_bytes()
        self.assertEqual(digest(self.raw), BASE_MANIFEST_SHA)
        self.reader = lambda path: (ROOT/path).read_bytes()

    def test_exact_replay(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); m = root/MANIFEST; m.parent.mkdir(parents=True); m.write_bytes(self.raw)
            stage(root, self.reader)
            result = json.loads(m.read_text())
            self.assertEqual(result['source_tree'], TREE)
            self.assertEqual(result['hardware_test_base'], BASE)
            self.assertEqual(result['hardware_test_wrapper'], BASE_WRAPPER)
            self.assertEqual(result['maintenance_stage'], STAGE)
            self.assertFalse(result['production_ready']); self.assertFalse(result['compact_experiment'])
            self.assertEqual(result['virage_bundle'], json.loads(self.raw)['virage_bundle'])
            self.assertEqual(result['post_patches'][:-2], json.loads(self.raw)['post_patches'])
            for receipt, (_, name, _, sha, tree) in zip(result['post_patches'][-2:], PATCHES):
                self.assertEqual(receipt, dict(name=name, sha256=sha, source_tree=tree))
                self.assertEqual(digest((m.parent/name).read_bytes()), sha)
            with self.assertRaisesRegex(ValueError, 'SHA256 mismatch'):
                stage(root, self.reader)
        self.assertEqual((ROOT/MANIFEST).read_bytes(), self.original)

    def test_live_refused(self):
        with self.assertRaisesRegex(ValueError, 'refusing'):
            stage(ROOT, self.reader)

    def test_tampered_second_archive_refused_before_any_write(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); m=root/MANIFEST; m.parent.mkdir(parents=True); m.write_bytes(self.raw)
            def read(path):
                return self.reader(path)+(b'x' if path == PATCHES[1][0] else b'')
            with self.assertRaisesRegex(ValueError, 'archive digest mismatch'):
                stage(root, read)
            self.assertEqual(m.read_bytes(), self.raw)
            self.assertEqual(list(m.parent.iterdir()), [m])

if __name__ == '__main__': unittest.main()
