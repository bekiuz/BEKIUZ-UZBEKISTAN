#!/usr/bin/env python3
"""Generate a small Vanilla Java town with service buildings, residents and repairs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

NAMESPACE = "bekiuz"
FUNCTIONS = Path("data") / NAMESPACE / "functions"


def fill(x1: int, y1: int, z1: int, x2: int, y2: int, z2: int, block: str) -> str:
    return f"fill ~{x1} ~{y1} ~{z1} ~{x2} ~{y2} ~{z2} {block}"


def building_commands(kind: str) -> list[str]:
    palettes = {
        "market": ("minecraft:bricks", "minecraft:cut_sandstone", "minecraft:oak_planks"),
        "school": ("minecraft:stone_bricks", "minecraft:light_gray_concrete", "minecraft:spruce_planks"),
        "clinic": ("minecraft:quartz_block", "minecraft:white_concrete", "minecraft:birch_planks"),
    }
    wall, roof, floor = palettes[kind]
    commands = [
        f"# {kind} — ixcham xizmat binosi",
        fill(-5, 0, -5, 5, 0, 5, floor),
        fill(-5, 1, -5, 5, 3, -5, wall),
        fill(-5, 1, 5, -1, 3, 5, wall),
        fill(1, 1, 5, 5, 3, 5, wall),
        fill(-5, 1, -4, -5, 3, 4, wall),
        fill(5, 1, -4, 5, 3, 4, wall),
        fill(-5, 4, -5, 5, 4, 5, roof),
        f"setblock ~ ~1 ~5 minecraft:oak_door[facing=north,half=lower]",
        f"setblock ~ ~2 ~5 minecraft:oak_door[facing=north,half=upper]",
        fill(-3, 1, -4, -2, 2, -4, "minecraft:glass_pane"),
        fill(2, 1, -4, 3, 2, -4, "minecraft:glass_pane"),
    ]
    if kind == "market":
        commands += [
            fill(-3, 1, -1, -2, 1, 2, "minecraft:barrel"),
            fill(2, 1, -1, 3, 1, 2, "minecraft:crafting_table"),
            fill(-4, 3, 0, 4, 3, 0, "minecraft:orange_wool"),
        ]
    elif kind == "school":
        commands += [
            fill(-3, 1, -2, 3, 1, -2, "minecraft:lectern"),
            fill(-3, 1, 1, 3, 1, 1, "minecraft:oak_slab"),
            "setblock ~4 ~1 ~3 minecraft:bookshelf",
        ]
    else:
        commands += [
            fill(-3, 1, -2, 3, 1, -2, "minecraft:white_bed"),
            "setblock ~3 ~1 ~2 minecraft:brewing_stand",
            "setblock ~-3 ~1 ~2 minecraft:cauldron",
        ]
    return commands


def npc_commands() -> list[str]:
    residents = [
        ("Bozor sotuvchisi", "butcher", 0, 0),
        ("Kutubxonachi", "librarian", 3, 2),
        ("Usta quruvchi", "mason", -3, 2),
        ("Dehqon", "farmer", 0, 4),
        ("Xarita mutaxassisi", "cartographer", 4, -3),
    ]
    commands = ["# Aholi — Vanilla villager kasblari"]
    for name, profession, x, z in residents:
        # JSON-encode the display name so quotes and Unicode remain valid NBT text.
        custom_name = json.dumps({"text": name}, ensure_ascii=False, separators=(",", ":"))
        nbt = (
            '{VillagerData:{type:"minecraft:plains",'
            f'profession:"minecraft:{profession}",level:2'
            '},CustomName:'
            + "'" + custom_name + "'"
            + ',PersistenceRequired:1b}'
        )
        commands.append(f"summon minecraft:villager ~{x} ~1 ~{z} {nbt}")
    commands += [
        "# Kasb bloklari; yaqin atrofdagi bo'sh villagerlar ularga bog'lanishi mumkin",
        "setblock ~3 ~ ~2 minecraft:lectern",
        "setblock ~-3 ~ ~2 minecraft:stonecutter",
        "setblock ~ ~ ~-3 minecraft:smoker",
        "setblock ~4 ~ ~-3 minecraft:cartography_table",
        "setblock ~-4 ~ ~-3 minecraft:composter",
    ]
    return commands


def anime_roster_commands() -> dict[str, list[str]]:
    """Create anime-inspired named guest/antagonist NPCs using Vanilla villagers."""
    roster = {
        "jujutsu_kaisen": [
            ("Yuji Itadori", "fighter_guest", "butcher", 0, 0),
            ("Satoru Gojo", "mentor_guest", "librarian", 2, 0),
            ("Megumi Fushiguro", "mentor_guest", "cartographer", 4, 0),
            ("Nobara Kugisaki", "fighter_guest", "toolsmith", 6, 0),
            ("Ryomen Sukuna", "antagonist_guest", "cleric", 8, 0),
        ],
        "solo_leveling": [
            ("Sung Jinwoo", "hero_guest", "armorer", 0, 0),
            ("Cha Hae-In", "hero_guest", "librarian", 2, 0),
            ("Igris", "guardian_guest", "mason", 4, 0),
            ("Beru", "antagonist_guest", "fletcher", 6, 0),
        ],
        "naruto": [
            ("Naruto Uzumaki", "hero_guest", "farmer", 0, 0),
            ("Sasuke Uchiha", "rival_guest", "toolsmith", 2, 0),
        ],
        "demon_slayer": [
            ("Tanjiro Kamado", "hero_guest", "shepherd", 0, 0),
            ("Nezuko Kamado", "hero_guest", "cleric", 2, 0),
        ],
        "one_piece": [
            ("Monkey D. Luffy", "hero_guest", "farmer", 0, 0),
            ("Roronoa Zoro", "rival_guest", "toolsmith", 2, 0),
            ("Nami", "hero_guest", "cartographer", 4, 0),
            ("Marshall D. Teach", "antagonist_guest", "cleric", 6, 0),
        ],
        "my_hero_academia": [
            ("Izuku Midoriya", "hero_guest", "librarian", 0, 0),
            ("Katsuki Bakugo", "rival_guest", "toolsmith", 2, 0),
            ("Tomura Shigaraki", "antagonist_guest", "fletcher", 4, 0),
        ],
    }
    result: dict[str, list[str]] = {}
    for series, characters in roster.items():
        lines = [f"# {series.replace('_', ' ').title()} — anime mehmon NPC'lari"]
        for name, role, profession, x, z in characters:
            nbt = (
                "{VillagerData:{type:\"minecraft:plains\","
                f"profession:\"minecraft:{profession}\",level:2}},"
                f"CustomName:'{{\"text\":\"{name}\"}}',"
                f"Tags:[\"bekiuz_anime_guest\",\"anime_{role}\",\"series_{series}\"],"
                "PersistenceRequired:1b,Silent:1b}"
            )
            lines.append(f"summon minecraft:villager ~{x} ~1 ~{z} {nbt}")
        result[series] = lines
    return result


def write_anime_roster(functions_root: Path) -> dict:
    anime_dir = functions_root / "anime"
    anime_dir.mkdir(parents=True, exist_ok=True)
    roster = anime_roster_commands()
    series_functions = []
    character_count = 0
    for series, commands in roster.items():
        (anime_dir / f"{series}.mcfunction").write_text(
            "\n".join(commands) + "\n", encoding="utf-8"
        )
        series_functions.append(f"bekiuz:anime/{series}")
        character_count += len(commands) - 1
    (anime_dir / "all.mcfunction").write_text(
        "\n".join(f"function {name}" for name in series_functions) + "\n",
        encoding="utf-8",
    )
    (anime_dir / "aura_demo.mcfunction").write_text("\n".join([
        "# Xavfsiz vizual effekt: anime mehmonlari atrofida zarrachalar.",
        "execute as @e[type=minecraft:villager,tag=bekiuz_anime_guest] at @s run particle minecraft:enchant ~ ~1 ~ 0.45 0.7 0.45 0.02 8 force",
        "execute as @e[type=minecraft:villager,tag=anime_antagonist_guest] at @s run particle minecraft:witch ~ ~1 ~ 0.35 0.55 0.35 0.01 5 force",
    ]) + "\n", encoding="utf-8")
    return {
        "series": list(roster),
        "character_count": character_count,
        "all_function": "bekiuz:anime/all",
        "aura_demo_function": "bekiuz:anime/aura_demo",
        "characters_are_vanilla_villager_representations": True,
        "limitations": [
            "Named Vanilla villager representations only; no custom anime models or skeletal animations.",
            "Antagonists are story-role NPCs, not combat AI.",
            "Custom skins, voice acting and licensed models are not included.",
        ],
    }


def build(output_dir: Path) -> dict:
    root = output_dir / FUNCTIONS
    city = root / "city"
    buildings = root / "buildings"
    city.mkdir(parents=True, exist_ok=True)
    buildings.mkdir(parents=True, exist_ok=True)

    for kind in ("market", "school", "clinic"):
        (buildings / f"{kind}.mcfunction").write_text(
            "\n".join(building_commands(kind)) + "\n", encoding="utf-8"
        )

    (city / "build.mcfunction").write_text("\n".join([
        "# Sinov shaharchasi: funksiyani tekis maydonda ishga tushiring.",
        "execute positioned ~-16 ~ ~ run function bekiuz:buildings/market",
        "execute positioned ~0 ~ ~ run function bekiuz:buildings/school",
        "execute positioned ~16 ~ ~ run function bekiuz:buildings/clinic",
        "execute positioned ~0 ~ ~12 run function bekiuz:city/npcs",
    ]) + "\n", encoding="utf-8")
    (city / "npcs.mcfunction").write_text("\n".join(npc_commands()) + "\n", encoding="utf-8")

    anime_report = write_anime_roster(root)
    (city / "damage_demo.mcfunction").write_text("\n".join([
        "# Ixtiyoriy vizual sinov: klinika devorining kichik qismi vaqtincha olib tashlanadi.",
        "fill ~11 ~1 ~-5 ~11 ~2 ~-4 minecraft:air",
        "setblock ~11 ~1 ~-3 minecraft:yellow_concrete",
        "tellraw @a {\"text\":\"Sinov binosi ta'mir kutmoqda.\",\"color\":\"gold\"}",
    ]) + "\n", encoding="utf-8")
    (city / "repair.mcfunction").write_text("\n".join([
        "# Usta binoni tayyor loyihadan qayta tiklaydi.",
        "execute positioned ~16 ~ ~ run function bekiuz:buildings/clinic",
        "setblock ~27 ~1 ~-3 minecraft:air",
        "tellraw @a {\"text\":\"Klinika qayta tiklandi.\",\"color\":\"green\"}",
    ]) + "\n", encoding="utf-8")

    report = {
        "prototype": "city-life",
        "build_function": "bekiuz:city/build",
        "npc_function": "bekiuz:city/npcs",
        "damage_demo_function": "bekiuz:city/damage_demo",
        "repair_function": "bekiuz:city/repair",
        "service_buildings": ["market", "school", "clinic"],
        "villager_roles": ["butcher", "librarian", "mason", "farmer", "cartographer"],
        "anime_roster": anime_report,
        "limitations": [
            "NPCs are ordinary Vanilla villagers; custom schedules, vehicles and advanced professions are not implemented.",
            "The repair demo restores one fixed clinic blueprint; it is a prototype, not automatic town-wide repair AI.",
            "Run the town build on a clear, flat area; it is an optional local scene, not automatically placed at real coordinates.",
        ],
    }
    (output_dir / "CITY_LIFE_BUILD_REPORT.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output_dir), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
