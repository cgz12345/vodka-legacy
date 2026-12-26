import unittest
import numpy as np
from roi_luma import measure, parse_roi


class TestRoi(unittest.TestCase):
    def test_local_drop(self):
        frame = np.full((6, 8), 150, dtype=np.uint8)
        target = parse_roi("rock:4:0:4:6")
        ref = parse_roi("grass:0:0:4:6")
        self.assertEqual(measure(frame, target, 80), (150, 0))
        frame[:, 4:] = 50
        self.assertEqual(measure(frame, target, 80), (50, 1))
        self.assertEqual(measure(frame, ref, 80), (150, 0))

    def test_bounds_and_threshold(self):
        frame = np.array([[79, 80, 81]], dtype=np.uint8)
        self.assertEqual(measure(frame, ("valid", 0, 0, 3, 1), 80), (80, 1/3))
        for roi in [("bad", -1, 0, 1, 1), ("bad", 0, 0, 0, 1),
                    ("bad", 2, 0, 2, 1), ("bad", 0, 1, 1, 1)]:
            with self.assertRaises(ValueError):
                measure(frame, roi, 80)


if __name__ == "__main__":
    unittest.main()
