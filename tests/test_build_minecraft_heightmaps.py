import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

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


    def test_build_tiles_creates_a_tile_from_geographic_dem(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dem_path = root / "synthetic-dem.tif"
            boundary_path = root / "boundary.geojson"
            output_dir = root / "heightmaps"

            profile = {
                "driver": "GTiff",
                "height": 10,
                "width": 10,
                "count": 1,
                "dtype": "float32",
                "crs": "EPSG:4326",
                "transform": from_origin(69.0, 41.01, 0.001, 0.001),
                "nodata": -9999.0,
            }
            with rasterio.open(dem_path, "w", **profile) as dataset:
                values = np.linspace(100, 200, 100, dtype=np.float32).reshape(10, 10)
                dataset.write(values, 1)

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
            boundary_path.write_text(json.dumps(boundary), encoding="utf-8")
            result = MODULE.build_tiles(
                dem_path, boundary_path, output_dir,
                tile_size_blocks=128, meters_per_block=30.0,
            )
            self.assertGreater(result["tile_count"], 0)
            self.assertTrue((output_dir / "tile-index.json").is_file())
            self.assertTrue(list(output_dir.glob("*-heightmap.png")))


if __name__ == "__main__":
    unittest.main()
