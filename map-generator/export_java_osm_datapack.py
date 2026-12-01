#!/usr/bin/env python3
"""Add roads, buildings, airports, water and POI markers to a Java terrain datapack."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

BASE_Y, TOP_Y = -64, 319
NAMESPACE = "bekiuz"


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9_./-]+", "_", value.lower()).strip("_") or "tile"


def world_origin(tile: dict) -> tuple[int, int]:
    size = int(tile["width_blocks"])
    grid = tile["tile_grid"]
    return int(grid["x"]) * size, -(int(grid["y"]) + 1) * size


def surface_y(encoded: int) -> int | None:
    if encoded <= 0:
        return None
    return BASE_Y + int(round(((int(encoded) - 1) / 65534.0) * (TOP_Y - BASE_Y)))


def _coords(value):
    if isinstance(value, (list, tuple)) and len(value) >= 2 and isinstance(value[0], (int, float)) and isinstance(value[1], (int, float)):
        yield (int(round(value[0])), int(round(value[1])))
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _coords(item)


def draw_geometry(draw: ImageDraw.ImageDraw, geometry: dict, fill=1, outline=None, width=1):
    kind = geometry.get("type")
    coords = geometry.get("coordinates", [])
    if kind == "Point":
        points = list(_coords(coords))
        if points:
            x, z = points[0]
            draw.ellipse((x-width//2, z-width//2, x+width//2, z+width//2), fill=fill)
    elif kind == "MultiPoint":
        for point in coords:
            draw_geometry(draw, {"type": "Point", "coordinates": point}, fill, outline, width)
    elif kind == "LineString":
        points = list(_coords(coords))
        if len(points) >= 2:
            draw.line(points, fill=fill, width=max(1, width), joint="curve")
    elif kind == "MultiLineString":
        for line in coords:
            draw_geometry(draw, {"type": "LineString", "coordinates": line}, fill, outline, width)
    elif kind == "Polygon":
        if coords:
            outer = list(_coords(coords[0]))
            if len(outer) >= 3:
                draw.polygon(outer, fill=fill, outline=outline)
                if width > 1 and outline is not None:
                    draw.line(outer + [outer[0]], fill=outline, width=width, joint="curve")
            for hole in coords[1:]:
                ring = list(_coords(hole))
                if len(ring) >= 3:
                    draw.polygon(ring, fill=0, outline=outline if outline is not None else 0)
                    if width > 1 and outline is not None:
                        draw.line(ring + [ring[0]], fill=outline, width=width, joint="curve")
    elif kind == "MultiPolygon":
        for polygon in coords:
            draw_geometry(draw, {"type": "Polygon", "coordinates": polygon}, fill, outline, width)


def row_runs(mask: np.ndarray, heights: np.ndarray):
    """Yield contiguous x-runs that share the same terrain elevation."""
    for z in range(mask.shape[0]):
        x = 0
        while x < mask.shape[1]:
            if not mask[z, x] or heights[z, x] is None:
                x += 1
                continue
            y = int(heights[z, x])
            end = x + 1
            while end < mask.shape[1] and mask[z, end] and heights[z, end] == y:
                end += 1
            yield z, x, end - 1, y
            x = end


def _mask(width: int, height: int) -> Image.Image:
    return Image.new("1", (width, height), 0)


ARCHITECTURE_PROFILES = [
    (r"karakalpak|qoraqal", {"style":"aral-adobe", "wall":"minecraft:packed_mud", "roof":"minecraft:cut_sandstone", "edge":"minecraft:terracotta", "height":4}),
    (r"xorazm|khorezm", {"style":"khorezm-courtyard", "wall":"minecraft:mud_bricks", "roof":"minecraft:red_terracotta", "edge":"minecraft:cyan_terracotta", "height":5}),
    (r"buxoro|bukhara", {"style":"bukhara-brick", "wall":"minecraft:bricks", "roof":"minecraft:smooth_sandstone", "edge":"minecraft:blue_terracotta", "height":5}),
    (r"samarqand|samarkand", {"style":"samarkand-glazed", "wall":"minecraft:bricks", "roof":"minecraft:cut_sandstone", "edge":"minecraft:blue_terracotta", "height":6}),
    (r"toshkent shahri|tashkent city", {"style":"tashkent-urban", "wall":"minecraft:stone_bricks", "roof":"minecraft:smooth_stone", "edge":"minecraft:light_gray_terracotta", "height":7}),
    (r"toshkent region|tashkent region|toshkent viloyati", {"style":"tashkent-mahalla", "wall":"minecraft:bricks", "roof":"minecraft:quartz", "edge":"minecraft:green_terracotta", "height":5}),
    (r"farg|ferg", {"style":"fergana-garden-courtyard", "wall":"minecraft:bricks", "roof":"minecraft:calcite", "edge":"minecraft:green_terracotta", "height":5}),
    (r"namangan", {"style":"namangan-plaster", "wall":"minecraft:terracotta", "roof":"minecraft:smooth_sandstone", "edge":"minecraft:lime_terracotta", "height":5}),
    (r"andijon|andijan", {"style":"andijan-brick-courtyard", "wall":"minecraft:bricks", "roof":"minecraft:quartz", "edge":"minecraft:yellow_terracotta", "height":5}),
    (r"jizzax|jizzakh", {"style":"jizzakh-adobe", "wall":"minecraft:mud_bricks", "roof":"minecraft:sandstone", "edge":"minecraft:orange_terracotta", "height":4}),
    (r"sirdaryo|syrdarya", {"style":"syrdarya-riverland", "wall":"minecraft:bricks", "roof":"minecraft:cut_sandstone", "edge":"minecraft:orange_terracotta", "height":4}),
    (r"navoiy|navoi", {"style":"navoi-desert", "wall":"minecraft:packed_mud", "roof":"minecraft:sandstone", "edge":"minecraft:orange_terracotta", "height":4}),
    (r"qashqa|kashka", {"style":"qashqadaryo-southern-courtyard", "wall":"minecraft:mud_bricks", "roof":"minecraft:red_sandstone", "edge":"minecraft:brown_terracotta", "height":5}),
    (r"surxon|surkhan", {"style":"surkhandaryo-mountain-adobe", "wall":"minecraft:packed_mud", "roof":"minecraft:terracotta", "edge":"minecraft:red_terracotta", "height":5}),
]

def architecture_style(region_name: str, feature: dict) -> dict:
    """Return a stable, region-aware Uzbek vernacular building palette."""
    import hashlib
    region = str(region_name).casefold()
    profile = next((style for pattern, style in ARCHITECTURE_PROFILES if re.search(pattern, region, re.IGNORECASE)),
                   {"style":"uzbek-courtyard", "wall":"minecraft:bricks", "roof":"minecraft:smooth_sandstone", "edge":"minecraft:terracotta", "height":5})
    tags = feature.get("tags") or {}
    building = str(tags.get("building") or "yes").casefold()
    levels = tags.get("building:levels")
    try:
        height = max(3, min(12, int(float(levels)) * 3)) if levels else int(profile["height"])
    except (TypeError, ValueError):
        height = int(profile["height"])
    if building in ("apartments", "hotel", "office", "commercial"):
        height = max(height, 8)
    elif building in ("garage", "shed", "hut", "barn", "farm_auxiliary"):
        height = min(height, 4)
    variants = {
        "minecraft:mud_bricks": ("minecraft:mud_bricks", "minecraft:packed_mud"),
        "minecraft:bricks": ("minecraft:bricks", "minecraft:terracotta"),
        "minecraft:stone_bricks": ("minecraft:stone_bricks", "minecraft:calcite"),
    }
    options = variants.get(profile["wall"], (profile["wall"],))
    identity = str(feature.get("id") or feature.get("name") or building)
    pick = int(hashlib.sha1(identity.encode("utf-8")).hexdigest()[:2], 16) % len(options)
    return {**profile, "wall": options[pick], "height": height}

def export(objects_dir: Path, tile_index_path: Path, heightmap_dir: Path, output_dir: Path,
           region_match: str = "Toshkent|Tashkent", max_tiles: int = 1,
           commands_per_function: int = 8000, tile_file: str | None = None, tile_files: list[str] | None = None) -> dict:
    index = json.loads(tile_index_path.read_text(encoding="utf-8"))
    object_index_path = objects_dir / "objects-index.json"
    object_index = json.loads(object_index_path.read_text(encoding="utf-8"))
    object_by_heightmap = {item["heightmap_tile"]: item for item in object_index.get("tiles", [])}
    candidates = [
        tile for tile in index.get("tiles", [])
        if re.search(region_match, str(tile.get("region", "")), re.IGNORECASE)
        and (tile_files is None or tile.get("file") in tile_files)
        and (tile_file is None or tile.get("file") == tile_file)
        and tile.get("file") in object_by_heightmap
    ]
    if not candidates:
        available = sorted({str(t.get("region", "")) for t in index.get("tiles", [])})
        raise ValueError(f"No terrain/object tile matched region '{region_match}'. Available regions: {available}")
    candidates.sort(key=lambda t: object_by_heightmap[t["file"]].get("feature_count", 0), reverse=True)
    selected = candidates[:max_tiles]
    if max_tiles < 1 or commands_per_function < 100:
        raise ValueError("max_tiles must be positive and commands_per_function at least 100.")

    functions = output_dir / "data" / NAMESPACE / "functions"
    functions.mkdir(parents=True, exist_ok=True)
    calls = []
    summaries = []
    for tile in selected:
        obj_entry = object_by_heightmap[tile["file"]]
        manifest_path = objects_dir / obj_entry["file"]
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        image_path = heightmap_dir / tile["file"]
        pixels = np.asarray(Image.open(image_path))
        if pixels.ndim == 3:
            pixels = pixels[:, :, 0]
        height, width = pixels.shape
        if width != int(tile["width_blocks"]) or height != int(tile["height_blocks"]):
            raise ValueError(f"Heightmap size mismatch for {tile['file']}")
        heights = np.empty((height, width), dtype=object)
        for z in range(height):
            for x in range(width):
                heights[z, x] = surface_y(int(pixels[z, x]))
        road, water, rail = _mask(width, height), _mask(width, height), _mask(width, height)
        building_fill_layers: dict[tuple[str, int], Image.Image] = {}
        building_wall_layers: dict[tuple[str, int], Image.Image] = {}
        building_edge_layers: dict[tuple[str, int], Image.Image] = {}
        poi_layers: dict[str, Image.Image] = {}
        area_layers: dict[str, Image.Image] = {}
        counts = {"roads": 0, "buildings": 0, "water": 0, "railways": 0, "poi": 0, "areas": 0}

        for feature in manifest.get("features", []):
            style = feature.get("minecraft") or {}
            render_as = style.get("render_as")
            geom = {"type": feature.get("geometry_type"), "coordinates": feature.get("coordinates")}
            if render_as == "road":
                target = road if feature.get("category") != "aeroway" else road
                draw_geometry(ImageDraw.Draw(target), geom, fill=1, width=max(1, int(style.get("width_blocks", 1))))
                counts["roads"] += 1
            elif render_as == "building_footprint":
                architecture = architecture_style(str(tile.get("region", "")), feature)
                wall_key = (str(architecture["wall"]), int(architecture["height"]))
                roof_key = (str(architecture["roof"]), int(architecture["height"]))
                edge_key = (str(architecture["edge"]), int(architecture["height"]))
                roof_layer = building_fill_layers.setdefault(roof_key, _mask(width, height))
                wall_layer = building_wall_layers.setdefault(wall_key, _mask(width, height))
                edge_layer = building_edge_layers.setdefault(edge_key, _mask(width, height))
                draw_geometry(ImageDraw.Draw(roof_layer), geom, fill=1)
                draw_geometry(ImageDraw.Draw(wall_layer), geom, fill=0, outline=1, width=1)
                draw_geometry(ImageDraw.Draw(edge_layer), geom, fill=0, outline=1, width=1)
                counts["buildings"] += 1
            elif render_as == "water":
                draw_geometry(ImageDraw.Draw(water), geom, fill=1, width=2)
                counts["water"] += 1
            elif render_as == "railway":
                draw_geometry(ImageDraw.Draw(rail), geom, fill=1, width=1)
                counts["railways"] += 1
            elif render_as == "area":
                block = str(style.get("surface_block") or "minecraft:grass_block")
                layer = area_layers.setdefault(block, _mask(width, height))
                draw_geometry(ImageDraw.Draw(layer), geom, fill=1)
                counts["areas"] += 1
            elif render_as == "poi":
                block = str(style.get("marker_block") or "minecraft:stone")
                layer = poi_layers.setdefault(block, _mask(width, height))
                if geom["type"] in ("Polygon", "MultiPolygon"):
                    # Use the polygon's bounding-box centre as a deterministic landmark marker.
                    points = list(_coords(geom["coordinates"]))
                    if points:
                        xs, zs = zip(*points)
                        px, pz = (min(xs)+max(xs))//2, (min(zs)+max(zs))//2
                        draw_geometry(ImageDraw.Draw(layer), {"type":"Point","coordinates":[px,pz]}, fill=1)
                else:
                    draw_geometry(ImageDraw.Draw(layer), geom, fill=1)
                counts["poi"] += 1

        origin_x, origin_z = world_origin(tile)
        stem = slug(Path(tile["file"]).stem)
        commands = []

        def add_surface(mask: Image.Image, block: str):
            array = np.asarray(mask, dtype=bool)
            for z, x1, x2, y in row_runs(array, heights):
                commands.append(f"fill {origin_x+x1} {y+1} {origin_z+z} {origin_x+x2} {y+1} {origin_z+z} {block}")

        # Broad land-use and leisure polygons form the base layer; transport and
        # building surfaces are placed above them afterwards.
        for block, layer in area_layers.items():
            add_surface(layer, block)
        add_surface(road, "minecraft:gray_concrete")
        add_surface(water, "minecraft:water")
        add_surface(rail, "minecraft:rail")

        # Region-specific Uzbek house shells: earth/brick walls, flat roofs and parapet edges.
        for (wall_block, wall_height), layer in building_wall_layers.items():
            for z, x1, x2, y in row_runs(np.asarray(layer, dtype=bool), heights):
                commands.append(f"fill {origin_x+x1} {y+1} {origin_z+z} {origin_x+x2} {y+wall_height} {origin_z+z} {wall_block}")
        for (roof_block, wall_height), layer in building_fill_layers.items():
            for z, x1, x2, y in row_runs(np.asarray(layer, dtype=bool), heights):
                commands.append(f"fill {origin_x+x1} {y+wall_height+1} {origin_z+z} {origin_x+x2} {y+wall_height+1} {origin_z+z} {roof_block}")
        for (edge_block, wall_height), layer in building_edge_layers.items():
            for z, x1, x2, y in row_runs(np.asarray(layer, dtype=bool), heights):
                commands.append(f"fill {origin_x+x1} {y+wall_height+2} {origin_z+z} {origin_x+x2} {y+wall_height+1} {origin_z+z} {edge_block}")

        for block, layer in poi_layers.items():
            for z, x1, x2, y in row_runs(np.asarray(layer, dtype=bool), heights):
                for x in range(x1, x2+1):
                    commands.append(f"setblock {origin_x+x} {y+1} {origin_z+z} {block}")

        if not commands:
            summaries.append({
                "heightmap": tile["file"], "region": tile["region"],
                "feature_count": len(manifest.get("features", [])), "rendered_counts": counts,
                "commands": 0, "function_parts": 0,
            })
            continue
        part_calls = []
        for part_index in range(0, len(commands), commands_per_function):
            part_name = f"{stem}_{part_index // commands_per_function:04d}"
            part_path = functions / "osm" / f"{part_name}.mcfunction"
            part_path.parent.mkdir(parents=True, exist_ok=True)
            part_path.write_text("\n".join(commands[part_index:part_index+commands_per_function]) + "\n", encoding="utf-8")
            part_calls.append(f"function {NAMESPACE}:osm/{part_name}")
        tile_func = functions / "osm" / f"{stem}.mcfunction"
        tile_func.write_text("\n".join(part_calls) + "\n", encoding="utf-8")
        calls.append(f"function {NAMESPACE}:osm/{stem}")
        summaries.append({
            "heightmap": tile["file"], "region": tile["region"],
            "feature_count": len(manifest.get("features", [])), "rendered_counts": counts,
            "commands": len(commands), "function_parts": len(part_calls),
        })

    build_path = functions / "build.mcfunction"
    existing = build_path.read_text(encoding="utf-8").splitlines() if build_path.exists() else []
    # Keep the build entrypoint stable when the same tile export is rerun.
    # Preserve existing terrain calls and append each OSM function only once.
    existing = list(dict.fromkeys(line for line in existing if line.strip()))
    for call in calls:
        if call not in existing:
            existing.append(call)
    build_path.write_text("\n".join(existing) + "\n", encoding="utf-8")
    report = {
        "project": "BEKIUZ UZBEKISTAN",
        "prototype": True,
        "region_match": region_match,
        "tiles": summaries,
        "osm_attribution": object_index.get("attribution", "© OpenStreetMap contributors"),
        "osm_license": object_index.get("license", "ODbL"),
        "architecture": {
            "style": "region-specific Uzbek vernacular palette",
            "building_count": sum(item["rendered_counts"]["buildings"] for item in summaries),
            "note": "Regional adobe/brick walls, flat-roof materials, contrasting parapet edges, and OSM building-level height where available."
        },
        "limits": ["This is a representative city-area prototype, not a complete city or country build.",
                   "At 30 metres per terrain block, doors, windows and courtyard details need a separate finer building-detail layer.",
                   "Only OSM-mapped objects are included; unmapped real-world objects will be absent."],
    }
    (output_dir / "OSM_BUILD_REPORT.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objects-dir", type=Path, required=True)
    parser.add_argument("--tile-index", type=Path, required=True)
    parser.add_argument("--heightmap-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--region-match", default="Toshkent|Tashkent")
    parser.add_argument("--max-tiles", type=int, default=1)
    parser.add_argument("--commands-per-function", type=int, default=8000)
    parser.add_argument("--tile-file", help="One exact terrain heightmap filename to render")
    parser.add_argument("--tile-files", help="Comma-separated exact terrain heightmap filenames to render together")
    args = parser.parse_args()
    result = export(args.objects_dir, args.tile_index, args.heightmap_dir, args.output_dir,
                    args.region_match, args.max_tiles, args.commands_per_function, args.tile_file,
                    [name for name in args.tile_files.split(",") if name] if args.tile_files else None)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
