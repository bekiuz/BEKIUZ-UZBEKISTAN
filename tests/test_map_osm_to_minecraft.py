import importlib.util
import json
import tempfile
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
        self.assertEqual(MODULE.category({"aeroway": "runway"}), "aeroway")
        self.assertEqual(MODULE.category({"mountain_pass": "yes", "highway": "primary"}), "mountain_pass")
        self.assertEqual(MODULE.category({"name": "No tagged type"}), "other")

    def test_minecraft_style_mapping(self):
        road = MODULE.minecraft_style({"highway": "primary"}, "highway")
        self.assertEqual(road["surface_block"], "minecraft:gray_concrete")
        self.assertEqual(road["width_blocks"], 4)
        school = MODULE.minecraft_style({"amenity": "school"}, "amenity")
        self.assertEqual(school["marker_block"], "minecraft:bookshelf")
        runway = MODULE.minecraft_style({"aeroway": "runway"}, "aeroway")
        self.assertEqual(runway["render_as"], "road")
        pass_style = MODULE.minecraft_style({"mountain_pass": "yes"}, "mountain_pass")
        self.assertEqual(pass_style["landmark"], "mountain_pass")

    def test_local_coordinate_conversion(self):
        from shapely.geometry import Point
        local = MODULE.block_geometry(Point(130, 170), 100, 200, 10)
        self.assertAlmostEqual(local.x, 3)
        self.assertAlmostEqual(local.y, 3)

    def test_region_polygon_is_projected_with_its_transformer(self):
        boundaries = {"features": [{
            "properties": {"shapeName": "Test", "shapeISO": "UZ-T"},
            "geometry": {"type": "Polygon", "coordinates": [[[69, 41], [69.1, 41], [69.1, 41.1], [69, 41.1], [69, 41]]]}
        }]}
        region = MODULE.load_regions(boundaries)[0]
        self.assertTrue(region["geometry"].is_valid)
        self.assertGreater(region["geometry"].bounds[2], 100000)


    def test_convert_writes_feature_manifest_in_shared_world_grid(self):
        from shapely.geometry import Point
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            boundary = {
                "type": "FeatureCollection",
                "features": [{
                    "type": "Feature",
                    "properties": {"shapeName": "Test Region", "shapeISO": "UZ-TST"},
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[[69.0, 41.0], [69.01, 41.0],
                                         [69.01, 41.01], [69.0, 41.01],
                                         [69.0, 41.0]]],
                    },
                }],
            }
            region = MODULE.load_regions(boundary)[0]
            min_x, min_y, max_x, max_y = region["geometry"].bounds
            tile = {
                "file": "uz-tst-test-heightmap.png",
                "region": "Test Region",
                "region_code": "UZ-TST",
                "bounds_m": {
                    "west": min_x - 10, "south": min_y - 10,
                    "east": max_x + 10, "north": max_y + 10,
                },
                "meters_per_block": 30,
            }
            osm = {
                "type": "FeatureCollection",
                "features": [{
                    "type": "Feature",
                    "id": "node/1",
                    "properties": {"osm_type": "node", "osm_id": 1, "shop": "supermarket", "name": "Test Shop"},
                    "geometry": {"type": "Point", "coordinates": [69.005, 41.005]},
                }],
            }
            osm_path, boundary_path, index_path = root / "osm.json", root / "boundary.json", root / "index.json"
            osm_path.write_text(json.dumps(osm), encoding="utf-8")
            boundary_path.write_text(json.dumps(boundary), encoding="utf-8")
            index_path.write_text(json.dumps({"tiles": [tile]}), encoding="utf-8")
            output = root / "output"
            result = MODULE.convert(osm_path, boundary_path, index_path, output)
            self.assertEqual(result["feature_count"], 1)
            manifest = json.loads((output / "uz-tst-test-objects.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["features"][0]["category"], "shop")
            self.assertEqual(manifest["features"][0]["name"], "Test Shop")
            self.assertEqual(manifest["features"][0]["minecraft"]["marker_block"], "minecraft:barrel")
            self.assertEqual(manifest["features"][0]["minecraft"]["render_as"], "poi")


if __name__ == "__main__":
    unittest.main()
