import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

spec = importlib.util.spec_from_file_location("coherence", Path(__file__).with_name("verify-vodka-package-coherence.py"))
coherence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coherence)

ID = "deadbeef1234-20261224120101"
STALE = "30f6f9ee9aa5-20261221135413"

def binary(i):
    return b"MZ\0VODKA-BUILD-ID:" + i.encode() + b";"

class IdentityTests(unittest.TestCase):
    def test_match(self):
        coherence.verify_identity(binary(ID), ID, "runtime")

    def test_duplicate_same(self):
        coherence.verify_identity(binary(ID) * 2, ID, "runtime")

    def test_missing_stale_and_mixed(self):
        for value in (b"MZ", binary(STALE), binary(ID)+binary(STALE)):
            with self.subTest(value=value), self.assertRaises(ValueError):
                coherence.verify_identity(value, ID, "launcher")

    def test_invalid_expected(self):
        with self.assertRaises(ValueError):
            coherence.verify_identity(binary(ID), "v0.9.0", "runtime")

class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.stage = root / "stage"
        self.fresh = root / "fresh"
        self.pack = self.stage / "shader-replace"
        self.fresh.mkdir()
        self.pack.mkdir(parents=True)
        (self.stage / "BUILD-ID.txt").write_text(ID)
        (self.stage / "vodka.exe").write_bytes(binary(ID))
        (self.stage / "vodka-launcher.exe").write_bytes(binary(ID))
        for i in range(330):
            name = f"shader-{i}.dxil" if i < 160 else f"sidecar-{i}.txt"
            for d in (self.fresh, self.pack):
                (d / name).write_bytes(f"blob-{i}".encode())

    def verify(self):
        return coherence.verify_package(self.stage, self.fresh, ID)

    def test_valid_330(self):
        self.assertEqual(self.verify(), 330)

    def test_source_keys_development_package(self):
        runtime = self.stage / "vodka.exe"
        for mode in (b"", b"VODKA-SHADER-CACHE-MODE:profile-table;",
                     b"VODKA-SHADER-CACHE-MODE:source-only;VODKA-SHADER-CACHE-MODE:profile-table;"):
            runtime.write_bytes(binary(ID) + mode)
            with self.assertRaisesRegex(ValueError, "source-only cache mode"):
                coherence.verify_package(self.stage, self.fresh, ID, True)
        runtime.write_bytes(binary(ID) + b"VODKA-SHADER-CACHE-MODE:source-only;")
        self.assertEqual(coherence.verify_package(self.stage, self.fresh, ID, True), 330)

    def test_legacy_311_shader_files(self):
        for i in range(311,330):
            (self.pack / f"sidecar-{i}.txt").unlink()
        with self.assertRaisesRegex(ValueError,"missing="):
            self.verify()

    def test_extra_file(self):
        (self.pack / "unexpected.txt").write_text("extra")
        with self.assertRaisesRegex(ValueError,"extra="):
            self.verify()

    def test_changed_file(self):
        (self.pack / "shader-1.dxil").write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError,"changed="):
            self.verify()

    def test_stale_launcher(self):
        (self.stage / "vodka-launcher.exe").write_bytes(binary(STALE))
        with self.assertRaisesRegex(ValueError,"vodka-launcher"):
            self.verify()

    def test_bad_build_id(self):
        (self.stage / "BUILD-ID.txt").write_text(STALE)
        with self.assertRaisesRegex(ValueError,"BUILD-ID"):
            self.verify()

    def test_shared_pack_input_rejected(self):
        with self.assertRaisesRegex(ValueError,"must not be"):
            coherence.verify_package(self.stage, self.pack, ID)

    def test_case_collision(self):
        # ZIP central-directory names remain distinct on every platform.
        # A filesystem fixture cannot create separate names on ordinary NTFS.
        archive_path = self.stage / "collision.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr("shader-replace/shader-1.dxil", b"first")
            archive.writestr("shader-replace/SHADER-1.DXIL", b"second")
        with self.assertRaisesRegex(ValueError, "case-insensitive"):
            coherence.verify_zip_names(archive_path)
        with self.assertRaisesRegex(ValueError, "case-insensitive"):
            coherence.check_names(["shader-1.dxil", "SHADER-1.DXIL"])

if __name__ == "__main__":
    unittest.main()
