"""Read a local DXC disassembly, not game memory. Identify a very narrow
class of static raw UAV store sites, never a producer/ownership proof."""
import argparse
import hashlib
import json
import re
from pathlib import Path

SSA = r"%[-\w.$]+"
CREATE = re.compile(
    rf"^({SSA})\s*=\s*(?:tail\s+)?call\s+%dx.types.Handle\s+@dx.op.createHandleFromBinding"
    r"\(i32 217,\s*%dx.types.ResBind\s*\{\s*i32 (\d+),\s*i32 (\d+),\s*i32 (\d+),\s*i8 (\d+)\s*\},"
    r"\s*i32 (\d+),\s*i1 (false|0)\)$")
ANNOTATE = re.compile(
    rf"^({SSA})\s*=\s*(?:tail\s+)?call\s+%dx.types.Handle\s+@dx.op.annotateHandle"
    rf"\(i32 216,\s*%dx.types.Handle ({SSA}),\s*%dx.types.ResourceProperties\s*"
    r"\{\s*i32 (\d+),\s*i32 (\d+)\s*\}\)$")
STORE = re.compile(
    rf"^(?:tail\s+)?call\s+void\s+@dx.op.rawBufferStore.i32\(i32 140,\s*%dx.types.Handle ({SSA}),"
    r"\s*i32 ([^,]+),\s*i32 undef,\s*i32 ([^,]+),\s*i32 ([^,]+),\s*i32 ([^,]+),\s*i32 ([^,]+),"
    r"\s*i8 (\d+),\s*i32 (\d+)\)$")
DEFINE = re.compile(r"^define\b.*?@([-\w.$]+)\([^)]*\).*\{$")

def scan(body: str, register: int, space: int, args_offset: int) -> dict:
    if not (0 <= register <= 255 and 0 <= space <= 255 and
            0 <= args_offset <= 2**32 - 12 and args_offset % 4 == 0):
        raise ValueError("invalid register/space/aligned argument offset")
    wanted = set(range(args_offset, args_offset + 12, 4))
    # SSA names only within a function. Do not carry a previous function's
    # handle or a heap/dynamic/array/select/phi/unknown function handle.
    function = None
    bind = {}
    raw = {}
    sites = []
    unresolved = 0
    known_other = 0
    for n, original in enumerate(body.splitlines(), 1):
        line = original.split(";", 1)[0].strip()
        if not line:
            continue
        if m := DEFINE.fullmatch(line):
            function = m[1]
            bind.clear()
            raw.clear()
            continue
        if line == "}":
            function = None
            continue
        if function is None:
            continue
        if m := CREATE.fullmatch(line):
            dst, lo, hi, sp, kind, idx, _ = m.groups()
            lo, hi, sp, kind, idx = map(int, (lo, hi, sp, kind, idx))
            if lo == hi == idx and kind == 1 and lo <= 255 and sp <= 255:
                bind[dst] = (lo, sp)
            continue
        if m := ANNOTATE.fullmatch(line):
            dst, src, p0, p1 = m.groups()
            # Darner shader.rs: raw writable UAV shape 11, bit 12 write,
            # optional bit 14 coherent; no typed/structured/heap alias.
            if src in bind and int(p0) in (0x100B, 0x500B) and int(p1) == 0:
                raw[dst] = bind[src]
            continue
        if "@dx.op.rawBufferStore." not in line:
            continue
        if not (m := STORE.fullmatch(line)):
            unresolved += 1
            continue
        h, byte, *values, mask, align = m.groups()
        if h not in raw:
            unresolved += 1
            continue
        if raw[h] != (register, space):
            known_other += 1
            continue
        mask, align = int(mask), int(align)
        if not byte.isdecimal() or not 1 <= mask <= 15 or align not in (1, 2, 4, 8, 16):
            unresolved += 1
            continue
        byte = int(byte)
        offs = [byte + 4*i for i in range(4) if mask & (1 << i)]
        if byte % max(4, align) != 0 or any(o > 2**32-4 for o in offs) or any(
            values[i].strip() in ("undef", "poison") for i in range(4) if mask & (1 << i)):
            unresolved += 1
            continue
        overlap = sorted(set(offs) & wanted)
        sites.append({"function": function, "line": n, "byte_dwords": offs,
                      "argument_overlap_dwords": overlap, "single_site_covers_12": wanted <= set(offs)})
    return {"register": register, "space": space, "args_byte_offset": args_offset,
            "static_raw_store_sites": sites, "unresolved_raw_store_sites": unresolved,
            "known_other_register_sites": known_other,
            "proof": "static store sites only; no guarantee of execution, contents, visibility, bounds or lifetime"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("disassembly", type=Path)
    parser.add_argument("--register", type=int, required=True)
    parser.add_argument("--space", type=int, default=2)
    parser.add_argument("--args-byte-offset", type=int, required=True)
    args = parser.parse_args()
    if args.disassembly.stat().st_size > 64*1024*1024:
        raise ValueError("disassembly exceeds 64 MiB")
    body = args.disassembly.read_bytes()
    # DXC -Fc or -dumpbin text; never emits or copies whole input.
    result = scan(body.decode("utf-8-sig"), args.register, args.space, args.args_byte_offset)
    result["disassembly_sha256"] = hashlib.sha256(body).hexdigest()
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
