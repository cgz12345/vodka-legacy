import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

P = Path(__file__).with_name("stage.py")
spec = importlib.util.spec_from_file_location("stage", P)
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)
LIVE = P.resolve().parents[2] / "tools/vodka092_candidate/manifest.json"


class StageTest(unittest.TestCase):
    def test_exact_copied_manifest_and_duplicate_rejected(self):
        live = LIVE.read_bytes()
        canonical = stage.tracked_bytes(LIVE)
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), stage.MANIFEST_SHA256)
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d)
            manifest = copy / "tools/vodka092_candidate/manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_bytes(canonical)
            stage.stage(copy)
            body = json.loads(manifest.read_text())
            self.assertEqual(body["source_tree"], stage.PATCHES[-1][3])
            self.assertEqual(body["hardware_test_base"], stage.BASE)
            self.assertFalse(body["production_ready"])
            self.assertEqual(len(body["post_patches"]), len(json.loads(canonical)["post_patches"]) + 3)
            for _, name, sha, tree in stage.PATCHES:
                self.assertEqual(hashlib.sha256((manifest.parent / name).read_bytes()).hexdigest(), sha)
                self.assertIn(dict(name=name, sha256=sha, source_tree=tree), body["post_patches"])
            with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                stage.stage(copy)
        self.assertEqual(LIVE.read_bytes(), live)

    def test_live_manifest_refused(self):
        with self.assertRaisesRegex(ValueError, "refusing"):
            stage.stage(LIVE.parents[2])

    def test_modified_copy_refused_before_writes(self):
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d)
            manifest = copy / "tools/vodka092_candidate/manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_bytes(stage.tracked_bytes(LIVE) + b" ")
            with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                stage.stage(copy)
            self.assertEqual([p.name for p in manifest.parent.iterdir()], ["manifest.json"])


if __name__ == "__main__":
    unittest.main()
