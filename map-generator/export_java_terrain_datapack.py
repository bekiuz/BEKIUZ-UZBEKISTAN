#!/usr/bin/env python3
"""Export a small, testable Minecraft Java datapack from projected terrain heightmaps."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

PACK_FORMAT = 48  # Minecraft Java Edition 1.21.2
NAMESPACE = "bekiuz"


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9_./-]+", "_", value.lower()).strip("_") or "tile"


def surface_block(normalized: float) -> str:
    if normalized >= 0.92:
        return "minecraft:snow_block"
    if normalized >= 0.76:
        return "minecraft:stone"
    if normalized <= 0.18:
        return "minecraft:sand"
    return "minecraft:grass_block"


def tile_commands(tile: dict, pixels: np.ndarray, base_y: int = -64, top_y: int = 319):
    """Yield vanilla commands, grouping equal-height horizontal runs and safe fill volumes."""
    if pixels.ndim != 2:
        raise ValueError("Heightmap must be a 2D grayscale image.")
    height, width = pixels.shape
    tile_size = int(tile["width_blocks"])
    if width != tile_size or height != int(tile["height_blocks"]):
        raise ValueError("Heightmap dimensions do not match tile index.")
    grid = tile["tile_grid"]
    world_x = int(grid["x"]) * tile_size
    world_z = -(int(grid["y"]) + 1) * tile_size
    vertical_span = top_y - base_y
    for row in range(height):
        values = pixels[row].astype(np.uint32)
        col = 0
        while col < width:
            value = int(values[col])
            if value == 0:
                col += 1
                continue
            normalized = (value - 1) / 65534.0
            y = base_y + int(round(normalized * vertical_span))
            block = surface_block(normalized)
            end = col + 1
            while end < width and int(values[end]) != 0:
                next_value = int(values[end])
                next_norm = (next_value - 1) / 65534.0
                next_y = base_y + int(round(next_norm * vertical_span))
                if next_y != y or surface_block(next_norm) != block:
                    break
                end += 1
            x1, x2, z = world_x + col, world_x + end - 1, world_z + row
            run_width = end - col
            fill_height = y - base_y
            if fill_height > 0:
                max_layers = max(1, 32768 // run_width)
                lower = base_y
                while lower < y:
                    upper = min(y - 1, lower + max_layers - 1)
                    yield f"fill {x1} {lower} {z} {x2} {upper} {z} minecraft:stone"
                    lower = upper + 1
            yield f"fill {x1} {y} {z} {x2} {y} {z} {block}"
            col = end


def select_contiguous_tiles(candidates: list[dict], max_tiles: int) -> list[dict]:
    """Choose up to max_tiles from the largest connected tile component."""
    if max_tiles < 1:
        raise ValueError("max_tiles must be positive.")
    by_grid = {(int(t["tile_grid"]["x"]), int(t["tile_grid"]["y"])): t for t in candidates}
    remaining = set(by_grid)
    components = []
    while remaining:
        origin = next(iter(remaining))
        stack = [origin]
        component = []
        remaining.remove(origin)
        while stack:
            point = stack.pop()
            component.append(by_grid[point])
            x, y = point
            for neighbor in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    stack.append(neighbor)
        components.append(component)
    component = max(components, key=lambda items: (len(items), max(float(t.get("valid_pixel_percent", 0)) for t in items)))
    seed = max(component, key=lambda item: float(item.get("valid_pixel_percent", 0)))
    selected = [seed]
    seen = {(int(seed["tile_grid"]["x"]), int(seed["tile_grid"]["y"]))}
    frontier = [seed]
    while frontier and len(selected) < max_tiles:
        current = frontier.pop(0)
        x, y = int(current["tile_grid"]["x"]), int(current["tile_grid"]["y"])
        neighbors = []
        for point in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            tile = by_grid.get(point)
            if tile is not None and tile in component and point not in seen:
                neighbors.append(tile)
        neighbors.sort(key=lambda item: float(item.get("valid_pixel_percent", 0)), reverse=True)
        for tile in neighbors:
            point = (int(tile["tile_grid"]["x"]), int(tile["tile_grid"]["y"]))
            seen.add(point)
            selected.append(tile)
            frontier.append(tile)
            if len(selected) >= max_tiles:
                break
    return selected

def export(tile_index_path: Path, heightmap_dir: Path, output_dir: Path,
           max_tiles: int = 1, commands_per_function: int = 10000,
           region_match: str | None = None, tile_files: list[str] | None = None) -> dict:
    index = json.loads(tile_index_path.read_text(encoding="utf-8"))
    tiles = index.get("tiles", [])
    if not tiles:
        raise ValueError("Terrain tile index is empty.")
    if max_tiles < 1 or commands_per_function < 100:
        raise ValueError("max_tiles must be positive and commands_per_function at least 100.")
    candidates = [
        tile for tile in tiles
        if (region_match is None or re.search(region_match, str(tile.get("region", "")), re.IGNORECASE))
        and (tile_files is None or tile.get("file") in tile_files)
    ]
    if not candidates:
        raise ValueError(f"No terrain tile matched region: {region_match}")
    selected = select_contiguous_tiles(candidates, max_tiles)
    functions = output_dir / "data" / NAMESPACE / "functions"
    functions.mkdir(parents=True, exist_ok=True)
    (output_dir / "pack.mcmeta").write_text(
        json.dumps({"pack": {"pack_format": PACK_FORMAT, "description": "BEKIUZ Uzbekistan terrain prototype (Java 1.21.2)"}} , indent=2) + "\n",
        encoding="utf-8",
    )
    tile_calls = []
    summaries = []
    for tile in selected:
        image_path = heightmap_dir / tile["file"]
        if not image_path.is_file():
            raise FileNotFoundError(f"Missing heightmap: {image_path}")
        pixels = np.asarray(Image.open(image_path))
        if pixels.ndim == 3:
            pixels = pixels[:, :, 0]
        stem = slug(Path(tile["file"]).stem)
        command_iter = tile_commands(tile, pixels)
        part_calls = []
        part_index = 0
        total_commands = 0
        while True:
            batch = []
            try:
                for _ in range(commands_per_function):
                    batch.append(next(command_iter))
            except StopIteration:
                pass
            if not batch:
                break
            part_name = f"{stem}_{part_index:04d}"
            part_path = functions / "parts" / f"{part_name}.mcfunction"
            part_path.parent.mkdir(parents=True, exist_ok=True)
            part_path.write_text("\n".join(batch) + "\n", encoding="utf-8")
            part_calls.append(f"function {NAMESPACE}:parts/{part_name}")
            total_commands += len(batch)
            part_index += 1
            if len(batch) < commands_per_function:
                break
        if not part_calls:
            raise ValueError(f"Selected heightmap contains no valid terrain pixels: {tile['file']}")
        tile_path = functions / "tiles" / f"{stem}.mcfunction"
        tile_path.parent.mkdir(parents=True, exist_ok=True)
        tile_path.write_text("\n".join(part_calls) + "\n", encoding="utf-8")
        tile_calls.append(f"function {NAMESPACE}:tiles/{stem}")
        summaries.append({
            "heightmap": tile["file"], "tile_grid": tile["tile_grid"],
            "valid_pixel_percent": tile.get("valid_pixel_percent", 0),
            "function_parts": len(part_calls), "commands": total_commands,
        })
    (functions / "build.mcfunction").write_text("\n".join(tile_calls) + "\n", encoding="utf-8")
    readme = {
        "project": "BEKIUZ UZBEKISTAN",
        "edition": "Minecraft Java Edition 1.21.2",
        "prototype": True,
        "generated_tiles": summaries,
        "how_to_run": [
            "Copy the bekiuz-uzbekistan-terrain datapack folder into a Java world save's datapacks directory.",
            "Open the world and run /reload.",
            "Run /function bekiuz:build to generate the prototype terrain tile.",
            "Use a new test world and back it up before running generated commands.",
        ],
        "limits": [
            "This is a one-or-few-tile terrain prototype, not the full country world.",
            "Elevation is normalized into Y=-64..319 to fit the selected Java world height.",
            "OSM roads, buildings and named places are not placed by this terrain-only prototype.",
            "Large builds may require increasing gamerule maxCommandChainLength.",
        ],
        "terrain_attribution": index.get("attribution", ""),
    }
    (output_dir / "README.json").write_text(json.dumps(readme, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"tile_count": len(summaries), "tiles": summaries, "output_dir": str(output_dir)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tile-index", type=Path, required=True)
    parser.add_argument("--heightmap-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("build/worlds/uzbekistan-terrain-datapack"))
    parser.add_argument("--max-tiles", type=int, default=1)
    parser.add_argument("--commands-per-function", type=int, default=10000)
    parser.add_argument("--region-match", help="Optional case-insensitive regex for administrative region name")
    parser.add_argument("--tile-files", help="Comma-separated exact heightmap filenames to export")
    args = parser.parse_args()
    tile_files = [name for name in args.tile_files.split(",") if name] if args.tile_files else None
    result = export(args.tile_index, args.heightmap_dir, args.output_dir, args.max_tiles,
                    args.commands_per_function, args.region_match, tile_files)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
