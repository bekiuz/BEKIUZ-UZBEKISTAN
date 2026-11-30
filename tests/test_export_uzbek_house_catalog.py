import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "map-generator" / "export_uzbek_house_catalog.py"
SPEC = importlib.util.spec_from_file_location("uzbek_house_catalog", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class UzbekHouseCatalogTests(unittest.TestCase):
    def test_generates_fourteen_distinct_regional_templates(self):
        with tempfile.TemporaryDirectory() as temp:
            report = MODULE.build(Path(temp))
            self.assertEqual(report["region_house_templates"], 14)
            self.assertEqual(len({item["style"] for item in report["templates"]}), 14)
            self.assertTrue((Path(temp) / "data/bekiuz/functions/houses/gallery.mcfunction").is_file())

    def test_house_template_contains_courtyard_ayvon_and_local_materials(self):
        profile = MODULE.PROFILES["xorazm"]
        commands = "\n".join(MODULE.house_commands(profile))
        self.assertIn("minecraft:mud_bricks", commands)
        self.assertIn("minecraft:cyan_terracotta", commands)
        self.assertIn("minecraft:dark_oak_door", commands)
        self.assertIn("minecraft:water", commands)
        self.assertIn("minecraft:glass", commands) if "minecraft:glass" in commands else self.assertIn("stained_glass_pane", commands)

    def test_gallery_calls_every_region_house(self):
        with tempfile.TemporaryDirectory() as temp:
            MODULE.build(Path(temp))
            gallery = (Path(temp) / "data/bekiuz/functions/houses/gallery.mcfunction").read_text()
            for key in MODULE.PROFILES:
                self.assertIn(f"function bekiuz:houses/{key}", gallery)


if __name__ == "__main__":
    unittest.main()
