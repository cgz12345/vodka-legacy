"""Small Git fixtures for the contributor patch exporter (no internet/GPU)."""
from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "export_vodka092_patch", Path(__file__).with_name("export-vodka092-patch.py"))
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.overlay = self.root / "overlay"
        self.overlay.mkdir()
        self.ledger = self.root / "ledger.json"
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        (self.repo / "example.txt").write_bytes(b"upstream\n")
        self.git("add", ".")
        self.git("commit", "-qm", "upstream")
        upstream = self.git("rev-parse", "HEAD")
        upstream_tree = self.git("rev-parse", "HEAD^{tree}")
        (self.repo / "example.txt").write_bytes(b"prepared\n")
        self.git("add", ".")
        self.git("commit", "-qm", "prepared")
        base = self.git("rev-parse", "HEAD")
        self.base = dict(upstream_commit=upstream, upstream_tree=upstream_tree,
                         source_tree=self.git("rev-parse", "HEAD^{tree}"), post_patches=[])
        self.manifest = self.overlay / "manifest.json"
        self.manifest.write_text(json.dumps(self.base))
        self.ledger.write_text(json.dumps(dict(self.base, source_commit=base)))
        (self.repo / "example.txt").write_bytes(b"candidate\n")
        (self.repo / "new input.bin").write_bytes(bytes(range(256)))
        self.git("add", ".")
        self.git("commit", "-qm", "contribution")

    def git(self, *args):
        return MODULE.git(self.repo, *args).decode().strip()

    def export(self, name, output=None, write_wrapper=False):
        with redirect_stdout(io.StringIO()):
            return MODULE.export(self.repo, self.ledger, name, output,
                                 overlay=self.overlay, write_wrapper=write_wrapper)

    def test_standalone_binary_replay_and_no_overwrite(self):
        dest = self.root / "test.patch"
        entry = self.export("test.patch", dest)
        self.assertEqual(entry["source_tree"], self.git("rev-parse", "HEAD^{tree}"))
        self.assertIn(b"GIT binary patch", dest.read_bytes())
        self.assertEqual(json.loads(self.manifest.read_text()), self.base)
        self.assertEqual(self.git("status", "--porcelain"), "")
        with self.assertRaises(FileExistsError):
            self.export("test.patch", dest)

    def test_wrapper_manifest_and_stale_baseline(self):
        entry = self.export("test.patch", write_wrapper=True)
        m = json.loads(self.manifest.read_text())
        self.assertEqual(m["post_patches"], [entry])
        self.assertEqual(m["source_tree"], entry["source_tree"])
        self.assertTrue((self.overlay / "test.patch").is_file())
        with self.assertRaisesRegex(ValueError, "Wrapper changed"):
            self.export("other.patch", write_wrapper=True)
        self.assertFalse((self.overlay / "other.patch").exists())

    def test_dirty_or_traversal_name_refused(self):
        (self.repo / "untracked.txt").write_text("uncommitted")
        dest = self.root / "test.patch"
        with self.assertRaisesRegex(ValueError, "must be clean"):
            self.export("test.patch", dest)
        with self.assertRaisesRegex(ValueError, "unique lowercase"):
            self.export("../test.patch", dest)
        self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
