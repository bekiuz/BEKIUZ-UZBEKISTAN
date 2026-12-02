import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
import numpy as np

import importlib.util

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "export_java_settlement_detail.py"
SPEC = importlib.util.spec_from_file_location("settlement_detail_export", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
choose_window = MODULE.choose_window
render_manifest = MODULE.render_manifest
build = MODULE.build


class SettlementDetailTests(unittest.TestCase):
    def test_window_selects_densest_building_cluster(self):
        features = [
            {"category": "building", "geometry_type": "Polygon", "coordinates": [[[10,10],[12,10],[12,12],[10,12],[10,10]]]},
            {"category": "building", "geometry_type": "Polygon", "coordinates": [[[15,10],[17,10],[17,12],[15,12],[15,10]]]},
            {"category": "building", "geometry_type": "Polygon", "coordinates": [[[400,400],[402,400],[402,402],[400,402],[400,400]]]},
        ]
        window = choose_window(features, 64)
        self.assertIsNotNone(window)
        self.assertEqual(window[2], 2)
        self.assertLess(window[0], 100)

    def test_renders_local_scale_datapack_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            objects = root / "objects"
            output = root / "out"
            objects.mkdir()
            features = [
                {"category":"building","geometry_type":"Polygon","tags":{"building":"house"},
                 "coordinates":[[[10,10],[14,10],[14,14],[10,14],[10,10]]]},
                {"category":"highway","geometry_type":"LineString","tags":{"highway":"residential"},
                 "coordinates":[[0,12],[30,12]]},
            ]
            manifest = {"region":"Test Region","features":features}
            path = objects / "test-objects.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            result = render_manifest(path, output, window_blocks=32, detail_scale=10)
            self.assertEqual(result["minecraft_dimensions"], [320,320])
            self.assertEqual(result["detail_scale_m_per_block"], 3)
            self.assertEqual(result["rendered_counts"]["buildings"], 1)
            self.assertTrue((output / "data/bekiuz/functions/settlements/test.mcfunction").is_file())
            local_fn = (output / "data/bekiuz/functions/settlements/test_000.mcfunction").read_text(encoding="utf-8")
            self.assertIn("fill ~", local_fn)

    def test_build_exports_best_tile_per_region(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            objects = root / "objects"
            output = root / "out"
            objects.mkdir()
            entries = []
            for name, region, count in (("a","Region A",1),("b","Region A",2),("c","Region B",1)):
                features = []
                for i in range(count):
                    x = i * 5
                    features.append({"category":"building","geometry_type":"Polygon","tags":{"building":"yes"},
                                     "coordinates":[[[x,0],[x+2,0],[x+2,2],[x,2],[x,0]]]})
                filename = f"{name}-objects.json"
                (objects / filename).write_text(json.dumps({"region":region,"features":features}), encoding="utf-8")
                entries.append({"file":filename,"feature_count":count})
            (objects / "objects-index.json").write_text(json.dumps({"tiles":entries}), encoding="utf-8")
            report = build(objects, output, window_blocks=32, detail_scale=10, max_per_region=1)
            self.assertEqual(report["settlement_count"], 2)
            self.assertEqual(report["region_count"], 2)
            self.assertTrue((output / "data/bekiuz/functions/settlements/build.mcfunction").is_file())
            build_fn = (output / "data/bekiuz/functions/settlements/build.mcfunction").read_text(encoding="utf-8")
            self.assertIn("execute positioned ~0 ~ ~0 run function", build_fn)
            self.assertIn("execute positioned ~352 ~ ~0 run function", build_fn)
            self.assertEqual(report["placement_layout"]["columns"], 4)


if __name__ == "__main__":
    unittest.main()
