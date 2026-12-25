import runpy
import tempfile
import unittest
from pathlib import Path

tool = runpy.run_path(str(Path(__file__).with_name("build-compact-views.py")))
transform, manifest, inventory = (tool[k] for k in ("transform", "manifest", "inventory"))


class CompactViews(unittest.TestCase):
    def test_layout_literals_and_formula(self):
        self.assertEqual(transform("606782u 606783 999999u 1606783u 131072u"), "901694u 901695 999999u 1606783u 131072u")
        self.assertIn("(1u << 15u) - (1u << 16u)", transform("NULL_SLOT - 1u - (1u << 17u) - (1u << 18u)"))

    def test_manifest_and_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("no-ray", "no-ray64", "nvidia-od"):
                (root / name).mkdir()
            for name in ("a.dxil", "no-ray/b.dxil", "no-ray64/b.dxil", "nvidia-od/191ecaed66eea3b1.compute.dxil"):
                (root / name).write_bytes(b"DXBC" + bytes(28))
            (root / "a.views").write_bytes(b"heap\n")
            normal = inventory(root)
            self.assertIn("1000000,901694,901695,32768,65536\n", manifest(normal, normal))
            other = dict(normal)
            other["a.views"] = "00"
            with self.assertRaises(ValueError):
                manifest(normal, other)
            del other["a.views"]
            with self.assertRaises(ValueError):
                manifest(normal, other)

    def test_explicit_shared_wave_water_only(self):
        water = next(iter(tool["NO_RAY_SHARED_WAVE"]))
        common = {"no-ray/base.dxil": "a", "no-ray64/base.dxil": "b",
                  "nvidia-od/191ecaed66eea3b1.compute.dxil": "c"}
        normal = dict(common, **{f"no-ray/{water}": "d"})
        self.assertIn(f"no-ray/{water}", manifest(normal, normal))
        unpaired = dict(normal, **{"no-ray/other.dxil": "e"})
        with self.assertRaisesRegex(ValueError, "unpaired"):
            manifest(unpaired, unpaired)
        orphan = dict(normal, **{"no-ray64/other.dxil": "e"})
        with self.assertRaisesRegex(ValueError, "unpaired"):
            manifest(orphan, orphan)
        missing = {k:v for k,v in normal.items() if k != "no-ray64/base.dxil"}
        with self.assertRaisesRegex(ValueError, "unpaired"):
            manifest(missing, missing)
        missing_compact = {k:v for k,v in normal.items() if k != f"no-ray/{water}"}
        with self.assertRaisesRegex(ValueError, "Different shader inventory"):
            manifest(normal, missing_compact)

    def test_required_and_optional_variant_inventory_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("no-ray", "nvidia-od"):
                (root / name).mkdir()
            with self.assertRaisesRegex(ValueError, "no-ray64"):
                inventory(root)
            (root / "no-ray64").mkdir()
            for name in ("no-ray/b.dxil", "no-ray64/b.dxil",
                         "nvidia-od/191ecaed66eea3b1.compute.dxil"):
                (root / name).write_bytes(b"DXBC" + bytes(28))
            normal = inventory(root)
            self.assertIn("no-ray64/b.dxil", manifest(normal, normal))
            (root / "no-ray64/b.dxil").rename(root / "no-ray64/c.dxil")
            unpaired = inventory(root)
            with self.assertRaisesRegex(ValueError, "unpaired"):
                manifest(unpaired, unpaired)
            (root / "no-ray64/c.dxil").rename(root / "no-ray64/b.dxil")
            (root / "wave64").mkdir()
            with self.assertRaisesRegex(ValueError, "Wave64"):
                inventory(root)
            for name in sorted(tool["WAVE64_GI"]):
                (root / name).write_bytes(b"DXBC" + bytes(28))
            complete = inventory(root)
            self.assertIn("wave64/", manifest(complete, complete))
            (root / "wave64/aaaaaaaaaaaaaaaa.compute.dxil").write_bytes(b"DXBC" + bytes(28))
            with self.assertRaisesRegex(ValueError, "Wave64"):
                inventory(root)


if __name__ == "__main__":
    unittest.main()
