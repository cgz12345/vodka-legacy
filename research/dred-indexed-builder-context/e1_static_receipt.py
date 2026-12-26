"""Read-only, hash-pinned E1 diagnostic. No title code or full disassembly is exported."""
import argparse
import hashlib
import json
import mmap
import struct
from pathlib import Path

EXPECTED_SHA = "3345a1906bcb0841879332cb0b2c453fe5191981073399633a3daa2caa646898"
TARGETS = {
    "mode_pick": 0x7e93f0, "native_render_size": 0x7e9440,
    "fsr_render_size": 0x28ef680, "reset_sizes": 0x26192a0,
    "fault": 0xbfb84c, "reported_initializer": 0x5adb410,
    "reported_initializer_caller": 0x5ad76b0, "callback_dispatcher": 0x2473560,
    "stack_0": 0x23cf4c0, "stack_1": 0x23cf210, "stack_2": 0x23cefe0,
    "stack_3": 0x2215ea0,
}
WATCH = {"caps": 0x7b9846c, "fault_global": 0x8420810, "reported_table_slot": 0x6186918}
MAX_FUNCTION = 65536
MAX_EVENTS = 512
MAX_CALL_CANDIDATES = 256

class PE:
    def __init__(self, data):
        self.data = data
        def u16(at): return struct.unpack_from("<H", data, at)[0]
        def u32(at): return struct.unpack_from("<I", data, at)[0]
        if data[:2] != b"MZ":
            raise ValueError("not PE")
        pe = u32(0x3c)
        if data[pe:pe+4] != b"PE\0\0" or u16(pe+4) != 0x8664:
            raise ValueError("not AMD64 PE")
        count, optlen, opt = u16(pe+6), u16(pe+20), pe+24
        if not 0 < count <= 96 or optlen < 144 or u16(opt) != 0x20b:
            raise ValueError("invalid PE32+ headers")
        self.base = struct.unpack_from("<Q", data, opt+24)[0]
        self.image_size = u32(opt+56)
        if u32(opt+108) < 4:
            raise ValueError("no exception directory")
        pdata, size = struct.unpack_from("<II", data, opt+112+3*8)
        self.sections = []
        for i in range(count):
            at = opt+optlen+i*40
            vs, va, raw_size, raw = struct.unpack_from("<IIII", data, at+8)
            flags = u32(at+36)
            if raw+raw_size > len(data):
                raise ValueError("section extends past file")
            self.sections.append((va, raw_size, raw, flags))
        if not size or size % 12 or size // 12 > 2_000_000:
            raise ValueError("invalid exception directory size")
        rows = self.read(pdata, size)
        self.functions = []
        for begin, end, unwind in struct.iter_unpack("<III", rows):
            if begin == end == unwind == 0:
                continue
            if not 0 < begin < end <= self.image_size:
                raise ValueError("invalid runtime function")
            self.functions.append((begin, end))
        self.functions = sorted(set(self.functions))

    def read(self, rva, size, executable=False):
        found = [(raw+rva-va) for va, n, raw, flags in self.sections
                 if va <= rva and rva+size <= va+n and
                 (not executable or flags & 0x20000000)]
        if size < 0 or len(found) != 1:
            raise ValueError("unbacked or ambiguous section range")
        return self.data[found[0]:found[0]+size]

    def covering(self, rva):
        rows = [p for p in self.functions if p[0] <= rva < p[1]]
        return rows[0] if len(rows) == 1 else None

def summary(data, start, watched):
    import capstone
    from capstone import x86_const as x
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    events, decoded, dropped = [], 0, 0
    for ins in md.disasm(data, start):
        decoded += ins.size
        for op in ins.operands:
            event = None
            if op.type == x.X86_OP_IMM and (ins.group(capstone.CS_GRP_CALL) or
                    ins.group(capstone.CS_GRP_JUMP)):
                event = {"kind": "direct_control", "target": op.imm}
            elif op.type == x.X86_OP_IMM and ins.mnemonic in ("cmp", "test") and op.imm in (6, 7, 0x40):
                event = {"kind": "mode_or_bit_comparison", "value": op.imm}
            elif op.type == x.X86_OP_MEM and op.mem.base == x.X86_REG_RIP:
                target = ins.address+ins.size+op.mem.disp
                if target in watched:
                    event = {"kind": "watched_reference", "target": target,
                             "label": watched[target], "access": op.access}
            if event:
                event.update(rva=ins.address, operation=ins.mnemonic)
                if len(events) < MAX_EVENTS:
                    events.append(event)
                else:
                    dropped += 1
    return {"decoded_bytes": decoded, "range_bytes": len(data),
            "complete_linear_decode": decoded == len(data),
            "dropped_events": dropped, "events": events}

def direct_callers(pe, destinations):
    """Only E8 candidates whose decoded instruction agrees; leaf callers stay unknown."""
    found, checked, omitted, refused = [], 0, 0, 0
    for va, n, raw, flags in pe.sections:
        if not flags & 0x20000000:
            continue
        at, stop = raw, raw+n
        while (at := pe.data.find(b"\xe8", at, stop)) != -1:
            pos = at
            at += 1
            if pos+5 > stop:
                break
            rva = va+pos-raw
            target = rva+5+struct.unpack_from("<i", pe.data, pos+1)[0]
            if target not in destinations:
                continue
            if checked == MAX_CALL_CANDIDATES:
                omitted += 1
                continue
            checked += 1
            bounds = pe.covering(rva)
            if bounds is None or bounds[1]-bounds[0] > MAX_FUNCTION:
                refused += 1
                continue
            try:
                decoded = summary(pe.read(bounds[0], bounds[1]-bounds[0], True), bounds[0], {})
            except ValueError:
                refused += 1
                continue
            if any(e["rva"] == rva and e["operation"] == "call" and
                   e["kind"] == "direct_control" and e["target"] == target
                   for e in decoded["events"]):
                found.append({"site": rva, "callee": target, "caller_range": bounds})
            else:
                refused += 1
    return {"verified_linear_decode_calls": found, "raw_candidates_checked": checked,
            "candidates_refused": refused, "candidates_over_budget": omitted,
            "limitation": "E8 only; no guarantee of reachable code, all callers, or indirect calls."}

def collect(pe):
    watched = {rva: name for name, rva in WATCH.items()}
    targets = {}
    for name, rva in TARGETS.items():
        bounds = pe.covering(rva)
        if bounds is None:
            targets[name] = {"rva": rva, "status": "no_unique_unwind_range"}
            continue
        start, end = bounds
        if end-start > MAX_FUNCTION:
            targets[name] = {"rva": rva, "status": "range_over_budget"}
            continue
        try:
            raw = pe.read(start, end-start, executable=True)
        except ValueError as e:
            targets[name] = {"rva": rva, "status": str(e)}
            continue
        targets[name] = {"rva": rva, "start": start, "end": end,
                         **summary(raw, start, watched)}
    slot = {}
    try:
        value = struct.unpack("<Q", pe.read(WATCH["reported_table_slot"], 8))[0]
        if pe.base <= value < pe.base+pe.image_size:
            slot = {"status": "preferred_image_pointer", "target_rva": value-pe.base}
        else:
            slot = {"status": "not_a_preferred_image_pointer"}
    except ValueError:
        slot = {"status": "unbacked_or_ambiguous"}
    return {"targets": targets, "table_slot": slot,
            "direct_callers": direct_callers(pe, {TARGETS[name] for name in
                ("mode_pick", "reported_initializer", "reported_initializer_caller", "callback_dispatcher")}),
            "limitations": ["Linear decode, not a control-flow proof; inline data may confuse a decoder.",
                            "Leaf and ambiguous unwind ranges are intentionally omitted.",
                            "Direct control/selected RIP references only; indirect references not established.",
                            "No evidence of execution, ordering, initialization, or actual mode branch."]}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dll", type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    # Read only the file explicitly designated by the maintainer. Never
    # launch it, patch it, search for other game files, or upload it.
    with args.dll.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
        if sha != EXPECTED_SHA:
            raise SystemExit("image SHA256 mismatch; no receipt produced")
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            result = collect(PE(data))
    result["image_sha256"] = sha
    import capstone
    result["decoder"] = f"capstone {capstone.__version__} / x86-64"
    # Exclusive creation also refuses an output path pointing at the input.
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")

if __name__ == "__main__":
    main()
