"""Exact integer sector-ownership contract used in the runtime shader."""
MASK = (1 << 32) - 1

def lower(n):
    return MASK if n >= 32 else (1 << n) - 1

def interval(first, end):
    return lower(end) & ~lower(first) if end > first else 0

assert lower(0) == 0 and lower(32) == MASK
for a in range(33):
    for b in range(a, 33):
        m = interval(a, b)
        assert m & ~MASK == 0 and m.bit_count() == b - a
occupied = 0
weight = 0
for a, b, history_valid in [(0, 5, False), (3, 10, True),
                             (8, 32, True), (0, 32, True)]:
    m = interval(a, b)
    fresh = m & ~occupied
    occupied |= m
    weight += history_valid * fresh.bit_count()
assert occupied == MASK and weight == 27
assert 0 <= 8 * weight / 256 <= 1
print("SSGI: 561 interval bounds, first ownership, invalid-history occlusion, normalized confidence passed")
