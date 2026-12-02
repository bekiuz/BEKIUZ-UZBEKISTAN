import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "map-generator" / "export_city_life_prototype.py"
SPEC = importlib.util.spec_from_file_location("city_life_export", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CityLifePrototypeTests(unittest.TestCase):
    def test_generates_buildings_npcs_and_repair_functions(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            report = MODULE.build(output)
            functions = output / "data" / "bekiuz" / "functions"
            self.assertEqual(report["service_buildings"], ["market", "school", "clinic"])
            self.assertTrue((functions / "city" / "build.mcfunction").is_file())
            self.assertTrue((functions / "city" / "repair.mcfunction").is_file())
            self.assertTrue((functions / "city" / "damage_demo.mcfunction").is_file())
            self.assertTrue((functions / "buildings" / "market.mcfunction").is_file())
            npcs = (functions / "city" / "npcs.mcfunction").read_text(encoding="utf-8")
            for profession in ("butcher", "librarian", "mason", "farmer", "cartographer"):
                self.assertIn(f"minecraft:{profession}", npcs)
            repair = (functions / "city" / "repair.mcfunction").read_text(encoding="utf-8")
            self.assertIn("function bekiuz:buildings/clinic", repair)
            self.assertTrue((output / "CITY_LIFE_BUILD_REPORT.json").is_file())


if __name__ == "__main__":
    unittest.main()
