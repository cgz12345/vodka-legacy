import struct
import tempfile
import subprocess
import sys
import unittest
from pathlib import Path
from e1_static_receipt import PE, summary, collect, direct_callers

def fixture():
    d = bytearray(0x600)
    d[:2] = b"MZ"
    struct.pack_into("<I",d,0x3c,0x80)
    d[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HH",d,0x84,0x8664,2)
    struct.pack_into("<H",d,0x94,0xf0)
    o = 0x98
    struct.pack_into("<H",d,o,0x20b)
    struct.pack_into("<Q",d,o+24,0x140000000)
    struct.pack_into("<I",d,o+56,0x4000)
    struct.pack_into("<I",d,o+108,16)
    struct.pack_into("<II",d,o+112+24,0x2000,12)
    s = o+0xf0
    for start, va, raw, flags in [(s,0x1000,0x200,0x60000020),
                                  (s+40,0x2000,0x400,0x40000040)]:
        struct.pack_into("<IIII",d,start+8,0x200,va,0x200,raw)
        struct.pack_into("<I",d,start+36,flags)
    struct.pack_into("<III",d,0x400,0x1000,0x100e,0x2010)
    # mov rax,[rip+0xff9] (target 0x2000); cmp eax,7; jmp +0; ret; nop
    d[0x200:0x20e] = bytes.fromhex("48 8b 05 f9 0f 00 00 83 f8 07 eb 00 c3 90")
    return d

class TestReceipt(unittest.TestCase):
    def test_ranges_and_direct_evidence(self):
        pe=PE(fixture())
        self.assertEqual(pe.covering(0x1007),(0x1000,0x100e))
        self.assertIsNone(pe.covering(0x100e))
        r=summary(pe.read(0x1000,14,executable=True),0x1000,{0x2000:"watched"})
        self.assertTrue(r["complete_linear_decode"])
        self.assertEqual([e["kind"] for e in r["events"]],
                         ["watched_reference","mode_or_bit_comparison","direct_control"])
        self.assertEqual(r["events"][0]["target"],0x2000)
        self.assertEqual(r["events"][2]["target"],0x100c)
        self.assertRaises(ValueError,pe.read,0x2000,1,True)
        self.assertTrue(all(x["status"]=="no_unique_unwind_range"
                            for x in collect(pe)["targets"].values()))
    def test_validated_direct_call_not_interior_byte(self):
        d=fixture()
        # call 0x1100 followed by mov eax,0xe8 (not another call)
        d[0x200:0x20e]=bytes.fromhex("e8 fb 00 00 00 b8 e8 00 00 00 00 c0 c3 90")
        r=direct_callers(PE(d),{0x1100,0x100b})
        self.assertEqual(r["verified_linear_decode_calls"],
                         [{"site":0x1000,"callee":0x1100,"caller_range":(0x1000,0x100e)}])
        self.assertEqual(r["raw_candidates_checked"],2)
        self.assertEqual(r["candidates_refused"],1)
    def test_truncated_and_ambiguous(self):
        self.assertRaises((ValueError,struct.error),PE,fixture()[:0x4ff])
        pe=PE(fixture())
        pe.sections.append(pe.sections[0])
        self.assertRaises(ValueError,pe.read,0x1000,1)
        pe.functions.append((0x1001,0x100e))
        self.assertIsNone(pe.covering(0x1007))
    def test_wrong_file_refused_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            dll=Path(d)/"synthetic.dll";dll.write_bytes(fixture())
            out=Path(d)/"report.json"
            p=subprocess.run([sys.executable,str(Path(__file__).with_name("e1_static_receipt.py")),
                              str(dll),"--out",str(out)],capture_output=True)
            self.assertNotEqual(p.returncode,0)
            self.assertIn(b"SHA256 mismatch",p.stderr)
            self.assertFalse(out.exists())

if __name__ == "__main__": unittest.main()
