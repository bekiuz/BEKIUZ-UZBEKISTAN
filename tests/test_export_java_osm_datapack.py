import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "export_java_osm_datapack.py"
SPEC = importlib.util.spec_from_file_location("java_osm_export", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class JavaOSMDatapackTests(unittest.TestCase):
    def test_surface_height_uses_encoded_terrain_and_nodata(self):
        self.assertIsNone(MODULE.surface_y(0))
        self.assertEqual(MODULE.surface_y(1), -64)
        self.assertEqual(MODULE.surface_y(65535), 319)

    def test_world_origin_matches_heightmap_tile_grid(self):
        tile = {"width_blocks": 512, "tile_grid": {"x": 2, "y": -1}}
        self.assertEqual(MODULE.world_origin(tile), (1024, 0))

    def test_export_adds_city_objects_to_existing_build_function(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            objects = root / "objects"
            heights = root / "heightmaps"
            pack = root / "pack"
            objects.mkdir()
            heights.mkdir()
            Image.fromarray(np.full((8, 8), 32768, dtype=np.uint16)).save(heights / "toshkent-heightmap.png")
            tile = {
                "file": "toshkent-heightmap.png", "region": "Toshkent",
                "width_blocks": 8, "height_blocks": 8, "tile_grid": {"x": 1, "y": 0},
            }
            index_path = root / "tile-index.json"
            index_path.write_text(json.dumps({"tiles": [tile]}), encoding="utf-8")
            (objects / "objects-index.json").write_text(json.dumps({
                "attribution": "© OpenStreetMap contributors",
                "license": "ODbL",
                "tiles": [{"heightmap_tile": tile["file"], "file": "toshkent-objects.json", "feature_count": 3}],
            }), encoding="utf-8")
            (objects / "toshkent-objects.json").write_text(json.dumps({
                "features": [
                    {"category": "highway", "geometry_type": "LineString",
                     "coordinates": [[1, 2], [6, 2]],
                     "minecraft": {"render_as": "road", "width_blocks": 1}},
                    {"category": "shop", "geometry_type": "Point", "coordinates": [4, 4],
                     "minecraft": {"render_as": "poi", "marker_block": "minecraft:barrel"}},
                    {"category": "landuse", "geometry_type": "Polygon",
                     "coordinates": [[[1, 1], [6, 1], [6, 6], [1, 6], [1, 1]]],
                     "minecraft": {"render_as": "area", "surface_block": "minecraft:grass_block"}},
                ]
            }), encoding="utf-8")
            functions = pack / "data" / "bekiuz" / "functions"
            functions.mkdir(parents=True)
            (functions / "build.mcfunction").write_text("function bekiuz:tiles/terrain\n", encoding="utf-8")
            report = MODULE.export(objects, index_path, heights, pack, max_tiles=1, tile_files=["toshkent-heightmap.png"])
            build = (functions / "build.mcfunction").read_text(encoding="utf-8")
            self.assertIn("function bekiuz:tiles/terrain", build)
            self.assertIn("function bekiuz:osm/", build)
            self.assertGreater(report["tiles"][0]["commands"], 0)
            self.assertEqual(report["tiles"][0]["rendered_counts"]["areas"], 1)
            generated = "\\n".join(p.read_text(encoding="utf-8") for p in (functions / "osm").glob("*.mcfunction"))
            self.assertIn("minecraft:grass_block", generated)
            self.assertTrue(list((functions / "osm").glob("*.mcfunction")))


if __name__ == "__main__":
    unittest.main()
