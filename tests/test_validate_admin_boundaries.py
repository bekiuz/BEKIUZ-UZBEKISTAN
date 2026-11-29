import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "map-generator" / "validate_admin_boundaries.py"
SPEC = importlib.util.spec_from_file_location("validate_admin_boundaries", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
validate = MODULE.validate


def polygon_feature():
    return {
        "type": "Feature",
        "properties": {"name": "Test"},
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[60.0, 40.0], [61.0, 40.0], [61.0, 41.0], [60.0, 40.0]]],
        },
    }


class ValidateAdminBoundariesTests(unittest.TestCase):
    def run_validation(self, data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "adm1.geojson"
            path.write_text(json.dumps(data), encoding="utf-8")
            return validate(path)

    def test_accepts_fourteen_polygon_features(self):
        data = {"type": "FeatureCollection", "features": [polygon_feature() for _ in range(14)]}
        self.assertEqual(self.run_validation(data), [])

    def test_rejects_wrong_feature_count(self):
        data = {"type": "FeatureCollection", "features": [polygon_feature()]}
        errors = self.run_validation(data)
        self.assertTrue(any("Expected 14" in error for error in errors))

    def test_rejects_coordinates_outside_country_extent(self):
        item = polygon_feature()
        item["geometry"]["coordinates"] = [
            [[10.0, 10.0], [11.0, 10.0], [11.0, 11.0], [10.0, 10.0]]
        ]
        data = {"type": "FeatureCollection", "features": [item] * 14}
        errors = self.run_validation(data)
        self.assertTrue(any("outside" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
