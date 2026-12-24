"""Verify the linked Windows PDB belongs to the exact staged executable."""
import argparse
import hashlib
import json
import struct
import uuid
from pathlib import Path

MSF7 = b"Microsoft C/C++ MSF 7.00\r\n\x1aDS\x00\x00\x00"


def region(data, offset, size):
    if offset < 0 or size < 0 or offset + size > len(data):
        raise ValueError("truncated binary region")
    return data[offset:offset + size]


def u16(data, offset):
    return struct.unpack("<H", region(data, offset, 2))[0]


def u32(data, offset):
    return struct.unpack("<I", region(data, offset, 4))[0]


def pe_identity(data):
    if region(data, 0, 2) != b"MZ":
        raise ValueError("not a PE executable")
    pe = u32(data, 0x3c)
    if region(data, pe, 4) != b"PE\0\0":
        raise ValueError("invalid PE header")
    count, opt_size = u16(data, pe + 6), u16(data, pe + 20)
    opt = pe + 24
    magic = u16(data, opt)
    if magic not in (0x10b, 0x20b):
        raise ValueError("unsupported PE optional header")
    dirs = opt + (112 if magic == 0x20b else 96)
    if dirs + 56 > opt + opt_size or u32(data, dirs - 4) <= 6:
        raise ValueError("PE has no debug directory")
    rva, size = u32(data, dirs + 48), u32(data, dirs + 52)
    if not rva or not size or size % 28:
        raise ValueError("invalid PE debug directory")
    sect = opt + opt_size
    mapped = []
    for i in range(count):
        s = sect + i * 40
        va, raw_size, raw_ptr = (u32(data, s + x) for x in (12, 16, 20))
        if va <= rva and rva + size <= va + raw_size:
            mapped.append(raw_ptr + rva - va)
    if len(mapped) != 1:
        raise ValueError("ambiguous or missing PE debug directory")
    entries = region(data, mapped[0], size)
    identities = set()
    for i in range(0, size, 28):
        if u32(entries, i + 12) != 2:
            continue
        cv = region(data, u32(entries, i + 24), u32(entries, i + 16))
        if cv.startswith(b"RSDS") and len(cv) >= 25 and b"\0" in cv[24:]:
            identities.add((bytes(cv[4:20]), u32(cv, 20)))
    if len(identities) != 1:
        raise ValueError("missing or ambiguous PE CodeView RSDS identity")
    return identities.pop()


def pdb_identity(data):
    if region(data, 0, len(MSF7)) != MSF7:
        raise ValueError("not an MSF 7 PDB")
    block_size, block_count, dir_size, map_block = (u32(data, n) for n in (32, 40, 44, 52))
    if block_size not in (512, 1024, 2048, 4096, 8192, 16384, 32768) or block_count * block_size != len(data):
        raise ValueError("invalid PDB block layout")
    if not dir_size or dir_size > len(data) or map_block >= block_count:
        raise ValueError("invalid PDB directory")
    blocks = (dir_size + block_size - 1) // block_size
    if 4 * blocks > block_size:
        raise ValueError("unsupported multi-block directory map")
    map_data = region(data, map_block * block_size, 4 * blocks)

    def read_blocks(ids, size):
        if any(i >= block_count for i in ids):
            raise ValueError("PDB block outside file")
        return b"".join(region(data, i * block_size, block_size) for i in ids)[:size]

    directory = read_blocks(struct.unpack(f"<{blocks}I", map_data), dir_size)
    streams = u32(directory, 0)
    if streams < 2 or streams > (len(directory) - 4) // 4:
        raise ValueError("invalid PDB stream count")
    sizes = struct.unpack(f"<{streams}I", region(directory, 4, streams * 4))
    cursor = 4 + streams * 4
    for i, size in enumerate(sizes[:2]):
        if size == 0xffffffff:
            if i == 1:
                raise ValueError("missing PDB info stream")
            continue
        blocks = (size + block_size - 1) // block_size
        ids = struct.unpack(f"<{blocks}I", region(directory, cursor, 4 * blocks))
        cursor += 4 * blocks
        if i == 1:
            if size < 28 or not ids or ids[0] >= block_count:
                raise ValueError("invalid PDB info stream")
            # Only its fixed 28-byte header is needed; never copy an arbitrary
            # info stream or trust the path embedded in the executable.
            header = region(data, ids[0] * block_size, 28)
            return bytes(header[12:28]), u32(header, 8)
    raise ValueError("missing PDB info stream")


def verify(exe, pdb, build_id):
    exe_id = pe_identity(exe)
    pdb_id = pdb_identity(pdb)
    if exe_id != pdb_id:
        raise ValueError("PDB GUID/Age does not match staged executable")
    return dict(build_id=build_id, codeview_guid=str(uuid.UUID(bytes_le=exe_id[0])),
                codeview_age=exe_id[1], executable_sha256=hashlib.sha256(exe).hexdigest(),
                pdb_sha256=hashlib.sha256(pdb).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--pdb", required=True, type=Path)
    parser.add_argument("--build-id", required=True)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    result = verify(args.exe.read_bytes(), args.pdb.read_bytes(), args.build_id)
    args.receipt.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("PDB GUID/Age and exact executable SHA-256 verified")


if __name__ == "__main__":
    main()
