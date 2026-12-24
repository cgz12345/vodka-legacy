import importlib.util
from pathlib import Path
import struct
import unittest

spec = importlib.util.spec_from_file_location("symbols", Path(__file__).with_name("verify-vodka-symbols.py"))
symbols = importlib.util.module_from_spec(spec)
spec.loader.exec_module(symbols)
GUID = bytes(range(16))


def fixture():
    exe = bytearray(0x600)
    exe[:2] = b"MZ"
    struct.pack_into("<I", exe, 0x3c, 0x80)
    exe[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", exe, 0x86, 1)
    struct.pack_into("<H", exe, 0x94, 240)
    opt = 0x98
    struct.pack_into("<H", exe, opt, 0x20b)
    struct.pack_into("<I", exe, opt + 108, 16)
    struct.pack_into("<II", exe, opt + 112 + 48, 0x1000, 28)
    struct.pack_into("<III", exe, opt + 240 + 12, 0x1000, 0x200, 0x400)
    cv = b"RSDS" + GUID + struct.pack("<I", 3) + b"vodka.pdb\0"
    struct.pack_into("<IIII", exe, 0x400 + 12, 2, len(cv), 0x1040, 0x440)
    exe[0x440:0x440 + len(cv)] = cv
    pdb = bytearray(5 * 512)
    pdb[:32] = symbols.MSF7
    struct.pack_into("<IIIIII", pdb, 32, 512, 1, 5, 16, 0, 2)
    struct.pack_into("<I", pdb, 2 * 512, 3)
    struct.pack_into("<IIII", pdb, 3 * 512, 2, 0xffffffff, 28, 4)
    struct.pack_into("<III", pdb, 4 * 512, 20000404, 0, 3)
    pdb[4 * 512 + 12:4 * 512 + 28] = GUID
    return exe, pdb


class SymbolsTests(unittest.TestCase):
    def test_exact_identity(self):
        exe, pdb = fixture()
        result = symbols.verify(exe, pdb, "candidate")
        self.assertEqual(result["codeview_age"], 3)
        self.assertEqual(result["build_id"], "candidate")
        self.assertEqual(len(result["executable_sha256"]), 64)

    def test_different_guid_or_age_rejected(self):
        for offset in (4 * 512 + 12, 4 * 512 + 8):
            exe, pdb = fixture()
            pdb[offset] ^= 1
            with self.assertRaisesRegex(ValueError, "GUID/Age"):
                symbols.verify(exe, pdb, "candidate")

    def test_bad_block_and_truncated_exe_rejected(self):
        exe, pdb = fixture()
        struct.pack_into("<I", pdb, 2 * 512, 9)
        with self.assertRaises(ValueError):
            symbols.pdb_identity(pdb)
        with self.assertRaises(ValueError):
            symbols.pe_identity(exe[:0x420])


if __name__ == "__main__":
    unittest.main()
