import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "map-generator" / "plan_dem_tiles.py"
SPEC = importlib.util.spec_from_file_location("plan_dem_tiles", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PlanDemTilesTests(unittest.TestCase):
    def sample_boundaries(self):
        return {
            "type": "FeatureCollection",
            "features": [{
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [69.2, 41.1], [69.8, 41.1],
                        [69.8, 41.8], [69.2, 41.1]
                    ]]
                }
            }]
        }

    def test_builds_expected_single_tile(self):
        plan = MODULE.build_plan(self.sample_boundaries())
        self.assertEqual(plan["tile_count"], 1)
        tile = plan["tiles"][0]
        self.assertEqual(tile["tile_id"], "Copernicus_DSM_COG_30_N41_00_E069_00_DEM")
        self.assertIn("copernicus-dem-90m.s3.eu-central-1.amazonaws.com", tile["url"])

    def test_builds_tiles_across_degree_edges(self):
        data = self.sample_boundaries()
        data["features"][0]["geometry"]["coordinates"] = [[
            [69.8, 41.8], [70.2, 41.8], [70.2, 42.1],
            [69.8, 42.1], [69.8, 41.8]
        ]]
        plan = MODULE.build_plan(data)
        self.assertEqual(plan["tile_count"], 4)

    def test_polygon_selection_excludes_bbox_corner_tiles(self):
        data = {
            "type": "FeatureCollection",
            "features": [{
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [0.1, 0.1], [2.9, 0.1], [0.1, 2.9], [0.1, 0.1]
                    ]]
                }
            }]
        }
        plan = MODULE.build_plan(data)
        self.assertEqual(plan["tile_count"], 8)
        self.assertNotIn("Copernicus_DSM_COG_30_N02_00_E002_00_DEM", {
            tile["tile_id"] for tile in plan["tiles"]
        })

    def test_supports_public_glo30_tile_naming(self):
        name = MODULE.tile_name(41, 69, "GLO-30")
        self.assertEqual(name, "Copernicus_DSM_COG_10_N41_00_E069_00_DEM")

    def test_rejects_empty_geometry(self):
        with self.assertRaises(ValueError):
            MODULE.build_plan({"type": "FeatureCollection", "features": []})


if __name__ == "__main__":
    unittest.main()
