import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

MODULE_PATH = Path(__file__).resolve().parents[1] / "map-generator" / "export_java_terrain_datapack.py"
SPEC = importlib.util.spec_from_file_location("java_terrain_export", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class JavaTerrainDatapackTests(unittest.TestCase):
    def test_tile_commands_use_contiguous_world_coordinates(self):
        tile = {
            "file": "sample.png",
            "width_blocks": 4,
            "height_blocks": 2,
            "tile_grid": {"x": 2, "y": -1},
        }
        pixels = np.array([[1, 1, 0, 65535], [32768, 32768, 32768, 0]], dtype=np.uint16)
        commands = list(MODULE.tile_commands(tile, pixels))
        self.assertIn("fill 8 -64 0 9 -64 0 minecraft:sand", commands)
        self.assertIn("fill 11 319 0 11 319 0 minecraft:snow_block", commands)
        self.assertTrue(any(command.startswith("fill 8 ") for command in commands))

    def test_select_contiguous_tiles_prefers_neighbors(self):
        tiles = [
            {"file": "seed.png", "tile_grid": {"x": 0, "y": 0}, "valid_pixel_percent": 99},
            {"file": "east.png", "tile_grid": {"x": 1, "y": 0}, "valid_pixel_percent": 80},
            {"file": "far.png", "tile_grid": {"x": 9, "y": 9}, "valid_pixel_percent": 100},
            {"file": "north.png", "tile_grid": {"x": 0, "y": 1}, "valid_pixel_percent": 70},
        ]
        selected = MODULE.select_contiguous_tiles(tiles, 3)
        self.assertEqual([item["file"] for item in selected], ["seed.png", "east.png", "north.png"])

    def test_fill_volume_is_bounded(self):
        tile = {
            "file": "wide.png",
            "width_blocks": 512,
            "height_blocks": 1,
            "tile_grid": {"x": 0, "y": 0},
        }
        pixels = np.full((1, 512), 65535, dtype=np.uint16)
        commands = list(MODULE.tile_commands(tile, pixels))
        for command in commands:
            parts = command.split()
            if parts[0] != "fill":
                continue
            x1, y1, z1, x2, y2, z2 = map(int, parts[1:7])
            volume = (abs(x2 - x1) + 1) * (abs(y2 - y1) + 1) * (abs(z2 - z1) + 1)
            self.assertLessEqual(volume, 32768)

    def test_export_writes_datapack_and_function(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            heightmaps = root / "heightmaps"
            heightmaps.mkdir()
            Image.fromarray(np.array([[1, 1], [65535, 65535]], dtype=np.uint16)).save(heightmaps / "sample.png")
            index = {
                "attribution": "terrain attribution",
                "tiles": [{
                    "file": "sample.png", "region": "Toshkent", "width_blocks": 2, "height_blocks": 2,
                    "tile_grid": {"x": 0, "y": 0}, "valid_pixel_percent": 100,
                }],
            }
            index_path = root / "tile-index.json"
            import json
            index_path.write_text(json.dumps(index), encoding="utf-8")
            output = root / "pack"
            result = MODULE.export(index_path, heightmaps, output, max_tiles=1, commands_per_function=100, region_match="Toshkent")
            self.assertEqual(result["tile_count"], 1)
            self.assertTrue((output / "pack.mcmeta").is_file())
            self.assertTrue((output / "data/bekiuz/functions/build.mcfunction").is_file())
            self.assertTrue(list((output / "data/bekiuz/functions/parts").glob("*.mcfunction")))


if __name__ == "__main__":
    unittest.main()
