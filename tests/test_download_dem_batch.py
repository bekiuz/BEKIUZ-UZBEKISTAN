import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "download_dem_batch.py"
SPEC = importlib.util.spec_from_file_location("download_dem_batch", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class DownloadDemBatchTests(unittest.TestCase):
    def test_rejects_invalid_tile_url(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                MODULE.download_one({"tile_id": "Copernicus_DSM_COG_30_N41_00_E069_00_DEM", "url": "http://bad"}, Path(directory), "GLO-90")

    def test_download_writes_tiff_and_metadata(self):
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size=-1):
                if not hasattr(self, "sent"):
                    self.sent = True
                    return b"II" + bytes((42, 0)) + b"test-data"
                return b""

        tile = {"tile_id": "Copernicus_DSM_COG_30_N41_00_E069_00_DEM", "url": "https://example.test/tile.tif"}
        with tempfile.TemporaryDirectory() as directory, patch.object(MODULE, "urlopen", return_value=FakeResponse()):
            result = MODULE.download_one(tile, Path(directory), "GLO-90")
            target = Path(directory) / f"{tile['tile_id']}.tif"
            sidecar = target.with_suffix(".metadata.json")
            self.assertTrue(target.is_file())
            self.assertTrue(sidecar.is_file())
            self.assertEqual(result["size_bytes"], 13)
            self.assertEqual(json.loads(sidecar.read_text())["sha256"], MODULE.sha256_file(target))

    def test_existing_valid_tile_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "Copernicus_DSM_COG_30_N41_00_E069_00_DEM.tif"
            target.write_bytes(b"II" + bytes((42, 0)) + b"cached")
            metadata = {"sha256": MODULE.sha256_file(target), "tile_id": target.stem, "size_bytes": target.stat().st_size}
            target.with_suffix(".metadata.json").write_text(json.dumps(metadata))
            result = MODULE.download_one({"tile_id": target.stem, "url": "https://example.test/tile.tif"}, Path(directory), "GLO-90")
            self.assertEqual(result["status"], "already-downloaded")


if __name__ == "__main__":
    unittest.main()
