import importlib.util
import struct
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("compact", Path(__file__).with_name("build-compact-views.py"))
compact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compact)

def psv(runtime=b"test", space=1):
    record=struct.pack("<6I",4,space,0,0,11,0)
    return struct.pack("<I",len(runtime))+runtime+struct.pack("<II",1,len(record))+record

def container(**change):
    chunks={b"SFI0":b"\0"*8,b"RTS0":b"roots",b"ISG1":b"input",
            b"OSG1":b"output",b"PSV0":psv(),b"DXIL":b"code"}
    chunks.update({k.encode():v for k,v in change.items()})
    pos=32+4*len(chunks)
    offsets=[];body=b""
    for tag,data in chunks.items():
        offsets.append(pos)
        part=struct.pack("<4sI",tag,len(data))+data
        body+=part;pos+=len(part)
    return b"DXBC"+b"\0"*16+struct.pack("<III",1,pos,len(chunks))+struct.pack("<"+"I"*len(offsets),*offsets)+body

class Contract(unittest.TestCase):
    def test_code_only(self):
        compact.verify_pair(container(),container(DXIL=b"new code"))
    def test_incompatible_layouts(self):
        for change in [dict(PSV0=psv(space=2)),dict(PSV0=psv(runtime=b"next")),
                       dict(RTS0=b"other"),dict(SFI0=b"\x08"+b"\0"*7),
                       dict(ISG1=b"other"),dict(OSG1=b"other")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                compact.verify_pair(container(),container(**change))
    def test_truncated_or_invalid_container(self):
        for data in (b"DXBC",container()[:-1],container(PSV0=b""),container(PSV0=struct.pack("<II",0,1))):
            with self.subTest(data=data[:4]),self.assertRaises(ValueError):
                compact.verify_pair(container(),data)
    def test_bad_chunk_offset(self):
        data=bytearray(container());struct.pack_into("<I",data,32,4)
        with self.assertRaises(ValueError): compact.dxbc_chunks(data)
if __name__ == "__main__":
    unittest.main()
