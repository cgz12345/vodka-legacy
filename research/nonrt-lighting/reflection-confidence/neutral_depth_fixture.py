"""Reference for the opt-in production neutral miss cap; no game assets."""
import math

LUMA = (0.2126, 0.7152, 0.0722)


def luma(values):
    return sum(a * b for a, b in zip(values, LUMA))


def confidence(surface, probe):
    if not all(math.isfinite(v) and 0 < v < 999 for v in (surface, probe)):
        return 0.0
    z = min(1.0, max(0.0, (abs(probe - surface) / max(surface, 0.1) - 0.025) / (0.12 - 0.025)))
    return 1.0 - z * z * (3.0 - 2.0 * z)


def cap(base, local, weight, share):
    base = tuple(max(v, 0) for v in base) if all(map(math.isfinite, base)) else (0.0,) * 3
    if not all(map(math.isfinite, (*local, weight, share))) or weight <= 0 or share <= 0:
        return base
    old = max(luma(base), 0.0)
    compatible = max(luma(tuple(max(v, 0) for v in local)) * share * 1.25, old * 0.35)
    ratio = min(1.0, compatible / old) if old > 0 else 1.0
    weight = min(weight, 1.0)
    return tuple(v * (1.0 + (ratio - 1.0) * weight) for v in base)


def scene_z(x):
    z = 2.0 if x < 32 else 4.0
    d = (0.1 * 1000.0 / z - 0.1) / (1000.0 - 0.1)
    return min(0.1 / max(d, 1e-7), 1000.0)


def frame():
    # Exact pixel-centre half-depth coordinates, 80x45 probe grid; room
    # and recent neutral value both .4 and miss share .75.
    for y in range(18):
        for x in range(32):
            px, py = int((x + 0.5) * 64 / 32), int((y + 0.5) * 36 / 18)
            gx, gy = (px + 0.5) * 80 / 64 - 0.5, (py + 0.5) * 45 / 36 - 0.5
            ix, iy = math.floor(gx), math.floor(gy)
            fx, fy = gx - ix, gy - iy
            acc = weight = 0.0
            for i in range(4):
                qx = min(79, max(0, ix + (i & 1)))
                qy = min(44, max(0, iy + (i >> 1)))
                assert 0 <= qy < 45
                z = scene_z(int((qx + 0.5) * 64 / 80))
                w = (fx if i & 1 else 1 - fx) * (fy if i & 2 else 1 - fy)
                w *= confidence(scene_z(px), z)
                acc += (0.05 if qx < 40 else 1.0) * w
                weight += w
            local = acc / weight if weight else 0.0
            value = cap((0.3,) * 3, (local,) * 3, weight, 0.75)
            yield x, y, value


if __name__ == "__main__":
    assert confidence(2, 2) == 1
    assert confidence(2, 4) == confidence(4, 1000) == confidence(2, math.nan) == 0
    baseline = (0.3,) * 3
    assert cap(baseline, (1.0,) * 3, 1, .75) == baseline
    assert cap(baseline, (math.nan, 0, 0), 1, .75) == baseline
    assert cap(baseline, (0, 0, 0), 0, .75) == baseline
    assert all(abs(a - .105) < 1e-8 for a in cap(baseline, (0, 0, 0), 1, .75))
    checked = 0
    for x, _, rgb in frame():
        for v in rgb:
            assert .10499999 <= v <= .30000001
            if x < 12:
                assert abs(v - .105) < 1e-8
            if x > 20:
                assert abs(v - .3) < 1e-8
            checked += 1
    print(f"Neutral half-resolution reflection: {checked} channel assertions passed.")
