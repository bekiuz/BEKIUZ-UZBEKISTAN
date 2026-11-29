import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "map_osm_to_minecraft.py"
SPEC = importlib.util.spec_from_file_location("map_osm_to_minecraft", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class OSMToMinecraftTests(unittest.TestCase):
    def test_category_classification(self):
        self.assertEqual(MODULE.category({"shop": "supermarket"}), "shop")
        self.assertEqual(MODULE.category({"amenity": "school"}), "amenity")
        self.assertEqual(MODULE.category({"highway": "residential"}), "highway")
        self.assertEqual(MODULE.category({"name": "No tagged type"}), "other")

    def test_local_coordinate_conversion(self):
        from shapely.geometry import Point
        local = MODULE.block_geometry(Point(130, 170), 100, 200, 10)
        self.assertAlmostEqual(local.x, 3)
        self.assertAlmostEqual(local.y, 3)

    def test_region_polygon_is_projected_with_its_transformer(self):
        from shapely.geometry import Polygon
        boundaries = {"features": [{
            "properties": {"shapeName": "Test", "shapeISO": "UZ-T"},
            "geometry": {"type": "Polygon", "coordinates": [[[69, 41], [69.1, 41], [69.1, 41.1], [69, 41.1], [69, 41]]]}
        }]}
        region = MODULE.load_regions(boundaries)[0]
        self.assertTrue(region["geometry"].is_valid)
        self.assertGreater(region["geometry"].bounds[2], 100000)


if __name__ == "__main__":
    unittest.main()
