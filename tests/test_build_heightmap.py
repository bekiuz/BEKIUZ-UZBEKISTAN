import importlib.util
import unittest
from pathlib import Path

import numpy as np

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "build_heightmap.py"
SPEC = importlib.util.spec_from_file_location("build_heightmap", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class BuildHeightmapTests(unittest.TestCase):
    def test_encodes_minimum_and_maximum(self):
        values = np.array([[100.0, 200.0, 300.0]])
        mask = np.array([[True, True, True]])
        encoded, minimum, maximum = MODULE.encode_elevations(values, mask)
        self.assertEqual((minimum, maximum), (100.0, 300.0))
        self.assertEqual(encoded.tolist(), [[0, 32768, 65535]])

    def test_nodata_pixels_stay_zero(self):
        values = np.array([[10.0, 20.0, 9999.0]])
        mask = np.array([[True, True, False]])
        encoded, _, _ = MODULE.encode_elevations(values, mask)
        self.assertEqual(encoded.tolist(), [[0, 65535, 0]])

    def test_constant_elevation_is_supported(self):
        values = np.array([[50.0, 50.0]])
        mask = np.array([[True, True]])
        encoded, minimum, maximum = MODULE.encode_elevations(values, mask)
        self.assertEqual(minimum, maximum)
        self.assertEqual(encoded.tolist(), [[32768, 32768]])

    def test_empty_valid_mask_is_rejected(self):
        with self.assertRaises(ValueError):
            MODULE.encode_elevations(np.zeros((2, 2)), np.zeros((2, 2), dtype=bool))


if __name__ == "__main__":
    unittest.main()
