#!/usr/bin/env python3
"""Generate inspectable Uzbek courtyard-house templates for all 14 regions."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

NAMESPACE = "bekiuz"

PROFILES = {
    "karakalpakstan": {"name":"Qoraqalpog‘iston", "style":"orol-adobe", "wall":"minecraft:packed_mud", "roof":"minecraft:cut_sandstone", "accent":"minecraft:terracotta", "glass":"minecraft:light_blue_stained_glass_pane", "wood":"minecraft:dark_oak_planks"},
    "xorazm": {"name":"Xorazm", "style":"xorazm-hovli", "wall":"minecraft:mud_bricks", "roof":"minecraft:red_terracotta", "accent":"minecraft:cyan_terracotta", "glass":"minecraft:cyan_stained_glass_pane", "wood":"minecraft:spruce_planks"},
    "buxoro": {"name":"Buxoro", "style":"bukhara-hovli", "wall":"minecraft:bricks", "roof":"minecraft:smooth_sandstone", "accent":"minecraft:blue_terracotta", "glass":"minecraft:light_blue_stained_glass_pane", "wood":"minecraft:dark_oak_planks"},
    "navoiy": {"name":"Navoiy", "style":"navoi-desert", "wall":"minecraft:packed_mud", "roof":"minecraft:sandstone", "accent":"minecraft:orange_terracotta", "glass":"minecraft:yellow_stained_glass_pane", "wood":"minecraft:acacia_planks"},
    "qashqadaryo": {"name":"Qashqadaryo", "style":"qashqa-southern-hovli", "wall":"minecraft:mud_bricks", "roof":"minecraft:red_sandstone", "accent":"minecraft:brown_terracotta", "glass":"minecraft:orange_stained_glass_pane", "wood":"minecraft:acacia_planks"},
    "surxondaryo": {"name":"Surxondaryo", "style":"surxon-mountain-hovli", "wall":"minecraft:packed_mud", "roof":"minecraft:terracotta", "accent":"minecraft:red_terracotta", "glass":"minecraft:orange_stained_glass_pane", "wood":"minecraft:acacia_planks"},
    "jizzax": {"name":"Jizzax", "style":"jizzakh-adobe-hovli", "wall":"minecraft:mud_bricks", "roof":"minecraft:sandstone", "accent":"minecraft:orange_terracotta", "glass":"minecraft:yellow_stained_glass_pane", "wood":"minecraft:oak_planks"},
    "samarqand": {"name":"Samarqand", "style":"samarkand-glazed-hovli", "wall":"minecraft:bricks", "roof":"minecraft:cut_sandstone", "accent":"minecraft:blue_terracotta", "glass":"minecraft:blue_stained_glass_pane", "wood":"minecraft:dark_oak_planks"},
    "sirdaryo": {"name":"Sirdaryo", "style":"syrdarya-river-hovli", "wall":"minecraft:bricks", "roof":"minecraft:smooth_sandstone", "accent":"minecraft:orange_terracotta", "glass":"minecraft:green_stained_glass_pane", "wood":"minecraft:oak_planks"},
    "toshkent-viloyati": {"name":"Toshkent viloyati", "style":"tashkent-mahalla-hovli", "wall":"minecraft:bricks", "roof":"minecraft:quartz_block", "accent":"minecraft:green_terracotta", "glass":"minecraft:green_stained_glass_pane", "wood":"minecraft:oak_planks"},
    "toshkent-shahri": {"name":"Toshkent shahri", "style":"tashkent-urban-house", "wall":"minecraft:stone_bricks", "roof":"minecraft:smooth_stone", "accent":"minecraft:light_gray_terracotta", "glass":"minecraft:gray_stained_glass_pane", "wood":"minecraft:dark_oak_planks"},
    "andijon": {"name":"Andijon", "style":"andijan-brick-hovli", "wall":"minecraft:bricks", "roof":"minecraft:quartz_block", "accent":"minecraft:yellow_terracotta", "glass":"minecraft:yellow_stained_glass_pane", "wood":"minecraft:oak_planks"},
    "namangan": {"name":"Namangan", "style":"namangan-plaster-hovli", "wall":"minecraft:terracotta", "roof":"minecraft:smooth_sandstone", "accent":"minecraft:lime_terracotta", "glass":"minecraft:lime_stained_glass_pane", "wood":"minecraft:spruce_planks"},
    "fargona": {"name":"Farg‘ona", "style":"fergana-garden-hovli", "wall":"minecraft:bricks", "roof":"minecraft:calcite", "accent":"minecraft:green_terracotta", "glass":"minecraft:green_stained_glass_pane", "wood":"minecraft:oak_planks"},
}


def _fill(x1: int, y1: int, z1: int, x2: int, y2: int, z2: int, block: str) -> str:
    return f"fill ~{x1} ~{y1} ~{z1} ~{x2} ~{y2} ~{z2} {block}"


def house_commands(profile: dict) -> list[str]:
    wall, roof, accent = profile["wall"], profile["roof"], profile["accent"]
    glass, wood = profile["glass"], profile["wood"]
    c = [
        "# 15x15 hovlili o‘zbekona uy; ijrochi turgan joy — old darvoza markazi",
        _fill(-7, 0, -7, 7, 0, 7, "minecraft:stone_bricks"),
        # Four outer walls with a deliberate entrance opening.
        _fill(-7, 1, -7, 7, 4, -7, wall),
        _fill(-7, 1, 7, -2, 4, 7, wall),
        _fill(2, 1, 7, 7, 4, 7, wall),
        _fill(-7, 1, -6, -7, 4, 6, wall),
        _fill(7, 1, -6, 7, 4, 6, wall),
        # Gate, windows and lintel.
        "setblock ~-1 ~1 ~7 minecraft:dark_oak_door[facing=north,half=lower,hinge=left,open=false,powered=false]",
        "setblock ~-1 ~2 ~7 minecraft:dark_oak_door[facing=north,half=upper,hinge=left,open=false,powered=false]",
        _fill(-2, 4, 7, 2, 4, 7, accent),
        _fill(-5, 2, -7, -4, 3, -7, glass),
        _fill(4, 2, -7, 5, 3, -7, glass),
        _fill(-7, 2, -3, -7, 3, -2, glass),
        _fill(7, 2, 2, 7, 3, 3, glass),
        # Courtyard-facing room walls create a U-shaped ayvon around an open court.
        _fill(-4, 1, -3, 4, 4, -3, wall),
        _fill(-4, 1, 3, -3, 4, 3, wall),
        _fill(3, 1, 3, 4, 4, 3, wall),
        # Ayvon columns and wooden beams.
        _fill(-3, 1, 2, -3, 4, 2, wood),
        _fill(0, 1, 2, 0, 4, 2, wood),
        _fill(3, 1, 2, 3, 4, 2, wood),
        _fill(-3, 4, 2, 3, 4, 3, accent),
        # Flat roofs leave the central courtyard open to the sky.
        _fill(-6, 5, -6, 6, 5, -4, roof),
        _fill(-6, 5, 4, 6, 5, 6, roof),
        _fill(-6, 5, -3, -4, 5, 3, roof),
        _fill(4, 5, -3, 6, 5, 3, roof),
        # Parapet trim around the roof and courtyard edges.
        _fill(-7, 6, -7, 7, 6, -7, accent),
        _fill(-7, 6, 7, 7, 6, 7, accent),
        _fill(-7, 6, -6, -7, 6, 6, accent),
        _fill(7, 6, -6, 7, 6, 6, accent),
        _fill(-3, 5, -3, 3, 5, -3, accent),
        _fill(-3, 5, 3, 3, 5, 3, accent),
        _fill(-3, 5, -2, -3, 5, 2, accent),
        _fill(3, 5, -2, 3, 5, 2, accent),
        # Courtyard floor, a small water basin and garden beds.
        _fill(-2, 0, -2, 2, 0, 2, "minecraft:smooth_sandstone"),
        _fill(-1, 1, 0, 1, 1, 0, "minecraft:water"),
        _fill(-5, 0, -2, -4, 0, 1, "minecraft:grass_block"),
        _fill(4, 0, -2, 5, 0, 1, "minecraft:grass_block"),
        # Raised timber floors only in the rooms; the central courtyard stays open.
        _fill(-6, 1, -6, 6, 1, -4, wood),
        _fill(-6, 1, 4, 6, 1, 6, wood),
        _fill(-6, 1, -3, -4, 1, 3, wood),
        _fill(4, 1, -3, 6, 1, 3, wood),
    ]
    return c


def build(output_dir: Path) -> dict:
    houses_dir = output_dir / "data" / NAMESPACE / "functions" / "houses"
    houses_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    for key, profile in PROFILES.items():
        path = houses_dir / f"{key}.mcfunction"
        path.write_text("\n".join(house_commands(profile)) + "\n", encoding="utf-8")
        entries.append({"id": key, "region": profile["name"], "style": profile["style"],
                        "function": f"{NAMESPACE}:houses/{key}", "blocks": {
                            "wall": profile["wall"], "roof": profile["roof"],
                            "accent": profile["accent"], "glass": profile["glass"],
                        }})
    gallery = []
    for index, key in enumerate(PROFILES):
        x = (index % 4) * 22 - 33
        z = (index // 4) * 22
        gallery.append(f"execute positioned ~{x} ~ ~{z} run function {NAMESPACE}:houses/{key}")
    (houses_dir / "gallery.mcfunction").write_text(
        "# 14 hudud uylarini namoyish qilish; tekis joyda ishga tushiring.\n" +
        "\n".join(gallery) + "\n", encoding="utf-8")
    report = {"region_house_templates": len(entries), "templates": entries,
              "gallery_function": f"{NAMESPACE}:houses/gallery",
              "usage": "/function bekiuz:houses/gallery — 14 hudud uy namunalarini ko‘rsatadi"}
    (output_dir / "UZBEK_HOUSE_CATALOG.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.output_dir)
    print(json.dumps({"region_house_templates": result["region_house_templates"],
                      "gallery_function": result["gallery_function"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
