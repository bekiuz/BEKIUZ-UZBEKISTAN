import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "download_osm_features.py"
SPEC = importlib.util.spec_from_file_location("download_osm_features", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class OSMImportTests(unittest.TestCase):
    def test_filter_includes_required_map_categories(self):
        for tag in ("nwr/shop", "nwr/amenity", "nwr/highway", "nwr/building", "nwr/tourism", "nwr/aeroway", "nwr/place", "nwr/natural", "nwr/landuse"):
            self.assertIn(tag, MODULE.FILTERS)

    def test_expected_md5_accepts_checksum_token(self):
        self.assertEqual(MODULE.expected_md5("d41d8cd98f00b204e9800998ecf8427e  file.pbf"), "d41d8cd98f00b204e9800998ecf8427e")

    def test_expected_md5_rejects_invalid_checksum(self):
        with self.assertRaises(ValueError):
            MODULE.expected_md5("not-a-checksum")


if __name__ == "__main__":
    unittest.main()
