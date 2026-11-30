import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "map-generator"))
SCRIPT = ROOT / "map-generator" / "export_java_regional_datapack.py"
SPEC = importlib.util.spec_from_file_location("java_regional_export", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class RegionalJavaDatapackTests(unittest.TestCase):
    def test_selects_feature_rich_connected_tiles(self):
        tiles = [
            {"file": "low.png", "tile_grid": {"x": 0, "y": 0}, "valid_pixel_percent": 100},
            {"file": "dense.png", "tile_grid": {"x": 1, "y": 0}, "valid_pixel_percent": 90},
            {"file": "nearby.png", "tile_grid": {"x": 2, "y": 0}, "valid_pixel_percent": 90},
        ]
        selected = MODULE.select_feature_rich_tiles(
            tiles, {"low.png": 2, "dense.png": 500, "nearby.png": 250}, 2,
        )
        self.assertEqual([tile["file"] for tile in selected], ["dense.png", "nearby.png"])

    def test_build_merges_terrain_and_osm_functions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            heights = root / "heightmaps"
            objects = root / "objects"
            output = root / "regional-pack"
            heights.mkdir()
            objects.mkdir()
            tile = {
                "file": "uz-t-test-heightmap.png",
                "region": "Test Region",
                "region_code": "UZ-T",
                "tile_grid": {"x": 0, "y": 0},
                "bounds_m": {"west": 0, "south": 0, "east": 240, "north": 240},
                "width_blocks": 8,
                "height_blocks": 8,
                "meters_per_block": 30,
                "valid_pixel_percent": 100,
            }
            Image.fromarray(np.full((8, 8), 32768, dtype=np.uint16)).save(heights / tile["file"])
            index_path = root / "tile-index.json"
            index_path.write_text(json.dumps({"tiles": [tile], "attribution": "Copernicus test attribution"}), encoding="utf-8")
            (objects / "objects-index.json").write_text(json.dumps({
                "attribution": "© OpenStreetMap contributors",
                "license": "ODbL",
                "tiles": [{
                    "heightmap_tile": tile["file"],
                    "file": "uz-t-test-objects.json",
                    "feature_count": 2,
                }]
            }), encoding="utf-8")
            (objects / "uz-t-test-objects.json").write_text(json.dumps({
                "features": [
                    {
                        "category": "highway",
                        "geometry_type": "LineString",
                        "coordinates": [[1, 2], [6, 2]],
                        "minecraft": {"render_as": "road", "width_blocks": 1},
                    },
                    {
                        "category": "shop",
                        "geometry_type": "Point",
                        "coordinates": [4, 4],
                        "minecraft": {"render_as": "poi", "marker_block": "minecraft:barrel"},
                    },
                ]
            }), encoding="utf-8")

            report = MODULE.build(index_path, heights, objects, output, max_tiles_per_region=1)
            build = (output / "data" / "bekiuz" / "functions" / "build.mcfunction").read_text()
            self.assertEqual(report["region_count"], 1)
            self.assertEqual(report["terrain_attribution"], "Copernicus test attribution")
            self.assertEqual(report["osm_attribution"], "© OpenStreetMap contributors")
            self.assertEqual(report["osm_license"], "ODbL")
            self.assertIn("function bekiuz:tiles/", build)
            self.assertIn("function bekiuz:osm/", build)
            self.assertTrue((output / "pack.mcmeta").is_file())
            self.assertTrue((output / "REGIONS_BUILD_REPORT.json").is_file())


if __name__ == "__main__":
    unittest.main()
