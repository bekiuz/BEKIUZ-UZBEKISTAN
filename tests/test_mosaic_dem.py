import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "mosaic_dem.py"
SPEC = importlib.util.spec_from_file_location("mosaic_dem", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class MosaicDemTests(unittest.TestCase):
    def test_mosaics_and_clips_two_synthetic_tiles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tiles = []
            for index, value in enumerate((100, 200)):
                path = root / f"tile-{index}.tif"
                profile = {
                    "driver": "GTiff", "height": 4, "width": 4, "count": 1,
                    "dtype": "int16", "crs": "EPSG:4326",
                    "transform": from_origin(index * 1.0, 1.0, 0.25, 0.25),
                    "nodata": -9999,
                }
                with rasterio.open(path, "w", **profile) as dataset:
                    dataset.write(np.full((4, 4), value, dtype=np.int16), 1)
                tiles.append(path)

            boundary = {
                "type": "FeatureCollection",
                "features": [{
                    "type": "Feature",
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[
                            [0.0, 0.0], [2.0, 0.0], [2.0, 1.0],
                            [0.0, 1.0], [0.0, 0.0]
                        ]]
                    }
                }]
            }
            output = root / "country.tif"
            metadata = MODULE.mosaic_tiles(tiles, boundary, output)
            self.assertTrue(output.is_file())
            self.assertEqual(metadata["source_tile_count"], 2)
            self.assertEqual(metadata["minimum_elevation_m"], 100.0)
            self.assertEqual(metadata["maximum_elevation_m"], 200.0)
            self.assertEqual(metadata["width_pixels"], 8)
            self.assertEqual(metadata["height_pixels"], 4)
            self.assertTrue(output.with_suffix(".metadata.json").is_file())

    def test_rejects_empty_tile_list(self):
        with self.assertRaises(ValueError):
            MODULE.mosaic_tiles([], {"type": "FeatureCollection", "features": []}, Path("unused.tif"))


if __name__ == "__main__":
    unittest.main()
