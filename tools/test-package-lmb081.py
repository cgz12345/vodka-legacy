import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("package_lmb", Path(__file__).with_name("package-lmb081.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ShaderPackageTests(unittest.TestCase):
    def test_declared_builtin_translation_rejects_foreign_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "shaders/replace"
            dst = root / "target/shader-replace"
            src.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "empty replacement set not declared"):
                module.shader_files(root)
            (src / "README.md").write_text("zero shipped `.hlsl` replacements")
            self.assertEqual(module.shader_files(root), {})
            dst.mkdir(parents=True)
            self.assertEqual(module.shader_files(root), {})
            (dst / "1234567890abcdef.compute.dxil").write_bytes(b"DXBCstale")
            with self.assertRaisesRegex(ValueError, "orphan/empty replacement"):
                module.shader_files(root)
            (dst / "1234567890abcdef.compute.dxil").unlink()
            (src / "1234567890abcdef.compute.views").write_bytes(b"sidecar")
            with self.assertRaisesRegex(ValueError, "sidecars without HLSL"):
                module.shader_files(root)

    def test_exact_sidecars_and_required_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "shaders/replace"
            dst = root / "target/shader-replace"
            src.mkdir(parents=True)
            dst.mkdir(parents=True)
            name = "1234567890abcdef.compute"
            (src / (name + ".hlsl")).write_text('#include "view_heap_layout.hlsli"\n')
            (src / (name + ".views")).write_bytes(b"test")
            (dst / (name + ".dxil")).write_bytes(b"DXBCfixture")
            with self.assertRaisesRegex(ValueError, "missing required default"):
                module.shader_files(root)
            (dst / (name + ".views")).write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "sidecar differs"):
                module.shader_files(root)
            (dst / (name + ".views")).write_bytes(b"test")
            with self.assertRaisesRegex(ValueError, "missing required compiled variant"):
                module.shader_files(root)
            variant = dst / "heap-2097152"
            variant.mkdir()
            (variant / (name + ".dxil")).write_bytes(b"DXBCvariant")
            self.assertEqual(len(module.shader_files(root)), 3)
            (dst / "foreign.dll").write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "unexpected generated"):
                module.shader_files(root)
            (dst / "foreign.dll").unlink()
            (dst / (name + ".dxil")).write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "not a compiled DXIL"):
                module.shader_files(root)


if __name__ == "__main__":
    unittest.main()
