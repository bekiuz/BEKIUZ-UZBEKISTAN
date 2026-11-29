import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "verify_dem_tiles.py"
SPEC = importlib.util.spec_from_file_location("verify_dem_tiles", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class VerifyDemTilesTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "resolution": "GLO-90",
            "tiles": [
                {"tile_id": "Copernicus_DSM_COG_30_N41_00_E069_00_DEM", "url": "https://example/a"},
                {"tile_id": "Copernicus_DSM_COG_30_N42_00_E069_00_DEM", "url": "https://example/b"},
            ],
        }

    def test_parse_official_tile_names(self):
        text = "Copernicus_DSM_COG_30_N41_00_E069_00_DEM/Copernicus_DSM_COG_30_N41_00_E069_00_DEM.tif"
        self.assertEqual(
            MODULE.parse_tile_list(text),
            {"Copernicus_DSM_COG_30_N41_00_E069_00_DEM"},
        )

    def test_filter_keeps_only_available_tiles(self):
        index = "Copernicus_DSM_COG_30_N41_00_E069_00_DEM/"
        result = MODULE.filter_plan(self.plan, index)
        self.assertEqual(result["tile_count"], 1)
        self.assertEqual(result["availability_check"]["missing_tile_count"], 1)
        self.assertIn("N42_00_E069_00", result["availability_check"]["missing_tile_ids"][0])

    def test_empty_index_fails(self):
        with self.assertRaises(ValueError):
            MODULE.filter_plan(self.plan, "")

    def test_no_matching_tiles_fails(self):
        with self.assertRaises(ValueError):
            MODULE.filter_plan(self.plan, "Copernicus_DSM_COG_30_N10_00_E010_00_DEM/")


if __name__ == "__main__":
    unittest.main()
