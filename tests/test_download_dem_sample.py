import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "download_dem_sample.py"
SPEC = importlib.util.spec_from_file_location("download_dem_sample", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class DownloadDemSampleTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "resolution": "GLO-90",
            "tiles": [
                {
                    "tile_id": "Copernicus_DSM_COG_30_N41_00_E069_00_DEM",
                    "url": "https://copernicus-dem-90m.s3.eu-central-1.amazonaws.com/example.tif",
                    "southwest_corner": {"latitude": 41, "longitude": 69},
                }
            ],
        }

    def test_find_tile_for_tashkent_sample_point(self):
        tile = MODULE.find_tile(self.plan, 41.3, 69.2)
        self.assertEqual(tile["southwest_corner"], {"latitude": 41, "longitude": 69})

    def test_missing_tile_is_rejected(self):
        with self.assertRaises(ValueError):
            MODULE.find_tile(self.plan, 42.3, 69.2)

    def test_invalid_coordinates_are_rejected(self):
        with self.assertRaises(ValueError):
            MODULE.find_tile(self.plan, 91, 69)

    def test_tile_list_entry_requires_https(self):
        with self.assertRaises(ValueError):
            MODULE.download_tile(
                {"tile_id": "Copernicus_DSM_COG_30_N41_00_E069_00_DEM", "url": "http://bad"},
                Path("unused-test-dir"),
                "GLO-90",
            )


if __name__ == "__main__":
    unittest.main()
