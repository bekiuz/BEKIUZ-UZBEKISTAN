import importlib.util
import unittest
from pathlib import Path

import numpy as np

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "build_minecraft_heightmaps.py"
SPEC = importlib.util.spec_from_file_location("build_minecraft_heightmaps", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class MinecraftHeightmapTests(unittest.TestCase):
    def test_utm_zone_for_uzbekistan(self):
        self.assertEqual(MODULE.utm_epsg(69.2, 41.3), 32642)
        self.assertEqual(MODULE.utm_epsg(56.0, 42.0), 32640)

    def test_global_encoding_preserves_order_and_reserves_zero(self):
        values = np.array([[100.0, 200.0, 300.0, -9999.0]])
        valid = np.array([[True, True, True, False]])
        encoded = MODULE.encode_heightmap(values, valid, 100.0, 300.0)
        self.assertEqual(encoded[0, 0], 1)
        self.assertEqual(encoded[0, 2], 65535)
        self.assertEqual(encoded[0, 3], 0)
        self.assertGreater(encoded[0, 1], encoded[0, 0])

    def test_empty_valid_mask_is_all_nodata(self):
        encoded = MODULE.encode_heightmap(
            np.zeros((2, 2)), np.zeros((2, 2), dtype=bool), 0.0, 1.0
        )
        self.assertEqual(int(encoded.sum()), 0)


if __name__ == "__main__":
    unittest.main()
