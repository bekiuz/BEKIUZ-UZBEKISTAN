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
            self.assertEqual(report["anime_roster"]["character_count"], 20)
            self.assertEqual(len(report["anime_roster"]["series"]), 6)
            anime = functions / "anime"
            self.assertTrue((anime / "all.mcfunction").is_file())
            self.assertTrue((anime / "aura_demo.mcfunction").is_file())
            for series in ("jujutsu_kaisen", "solo_leveling", "naruto", "demon_slayer", "one_piece", "my_hero_academia"):
                content = (anime / f"{series}.mcfunction").read_text(encoding="utf-8")
                self.assertIn("bekiuz_anime_guest", content)
                self.assertIn("summon minecraft:villager", content)
                for command in (line for line in content.splitlines() if line.startswith("summon ")):
                    self.assertIn("level:2},CustomName:", command)
                    self.assertIn(",Tags:", command)
                    self.assertTrue(command.endswith("}"), command)
            jjk = (anime / "jujutsu_kaisen.mcfunction").read_text(encoding="utf-8")
            self.assertIn("Satoru Gojo", jjk)
            self.assertIn("Ryomen Sukuna", jjk)
            solo = (anime / "solo_leveling.mcfunction").read_text(encoding="utf-8")
            self.assertIn("Sung Jinwoo", solo)
            self.assertIn("Igris", solo)


if __name__ == "__main__":
    unittest.main()
