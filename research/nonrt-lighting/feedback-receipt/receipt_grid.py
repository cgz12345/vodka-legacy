"""Check the exact unambiguous sample-to-pixel mapping used by RAISE/KEEP.

This is a CPU arithmetic fixture, not a reproduction of title radiance.
The WARP fixture separately executes the production shaders.
"""
import struct


def f32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def check_axis(cells, size):
    assert size >= cells * 5
    samples = set()
    for cell in range(cells):
        for k in range(5):
            p = int(f32(f32(f32(cell + f32(f32(k + .5) / 5)) * size) / cells))
            gc = f32(f32(f32(p + .5) / size) * cells)
            observed_cell = min(int(gc), cells - 1)
            observed_k = min(int(f32(f32(gc - observed_cell) * 5)), 4)
            assert (observed_cell, observed_k) == (cell, k)
            assert p not in samples and 0 <= p < size
            samples.add(p)
    return len(samples)


if __name__ == "__main__":
    count = 0
    for cells, extents in (
        (64, [320, 321, 480, 960, 1120, 1664, 1919, 1920, 2560, 3840, 7680]),
        (36, [180, 181, 288, 544, 624, 936, 1079, 1080, 1440, 2160, 4320]),
    ):
        for extent in extents:
            count += check_axis(cells, extent)
    print(f"Unique forward/inverse FP32 feedback sample mapping: {count} checks")
