#!/usr/bin/env python3
"""Build one combined Java datapack with a connected terrain sample from every ADM1 region."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path

from export_java_terrain_datapack import export as export_terrain
from export_java_osm_datapack import export as export_osm
from export_uzbek_house_catalog import build as export_house_catalog


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", value.lower()).strip("-") or "region"


def select_feature_rich_tiles(candidates: list[dict], feature_counts: dict[str, int],
                              max_tiles: int) -> list[dict]:
    """Select a connected tile cluster anchored on the densest mapped area."""
    if max_tiles < 1:
        raise ValueError("max_tiles must be positive")
    by_grid = {
        (int(tile["tile_grid"]["x"]), int(tile["tile_grid"]["y"])): tile
        for tile in candidates
    }
    remaining = set(by_grid)
    components = []
    while remaining:
        origin = next(iter(remaining))
        stack = [origin]
        remaining.remove(origin)
        component = []
        while stack:
            point = stack.pop()
            component.append(by_grid[point])
            x, y = point
            for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    stack.append(neighbor)
        components.append(component)

    def count(tile: dict) -> int:
        return int(feature_counts.get(tile["file"], 0))

    component = max(
        components,
        key=lambda group: (sum(count(tile) for tile in group), len(group)),
    )
    seed = max(
        component,
        key=lambda tile: (count(tile), float(tile.get("valid_pixel_percent", 0))),
    )
    selected = [seed]
    seen = {(int(seed["tile_grid"]["x"]), int(seed["tile_grid"]["y"]))}
    frontier = [seed]
    while frontier and len(selected) < max_tiles:
        current = frontier.pop(0)
        x, y = int(current["tile_grid"]["x"]), int(current["tile_grid"]["y"])
        neighbors = []
        for point in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            tile = by_grid.get(point)
            if tile is not None and tile not in selected and point not in seen:
                neighbors.append(tile)
        neighbors.sort(key=lambda tile: count(tile), reverse=True)
        for tile in neighbors:
            point = (int(tile["tile_grid"]["x"]), int(tile["tile_grid"]["y"]))
            seen.add(point)
            selected.append(tile)
            frontier.append(tile)
            if len(selected) >= max_tiles:
                break
    return selected


def build(tile_index_path: Path, heightmap_dir: Path, objects_dir: Path,
          output_dir: Path, max_tiles_per_region: int = 1) -> dict:
    index = json.loads(tile_index_path.read_text(encoding="utf-8"))
    regions = {}
    for tile in index.get("tiles", []):
        regions.setdefault(tile["region_code"], tile["region"])
    object_index = json.loads((objects_dir / "objects-index.json").read_text(encoding="utf-8"))
    feature_counts = {
        item["heightmap_tile"]: int(item.get("feature_count", 0))
        for item in object_index.get("tiles", [])
    }
    if not regions:
        raise ValueError("Terrain tile index has no regions.")

    output_dir.mkdir(parents=True, exist_ok=True)
    functions_dir = output_dir / "data" / "bekiuz" / "functions"
    functions_dir.mkdir(parents=True, exist_ok=True)
    for name in ("parts", "tiles", "osm", "houses"):
        shutil.rmtree(functions_dir / name, ignore_errors=True)
    house_catalog = export_house_catalog(output_dir)
    master_calls = []
    region_reports = []

    with tempfile.TemporaryDirectory(prefix="bekiuz-region-staging-") as temp:
        staging = Path(temp)
        for region_code, region_name in sorted(regions.items(), key=lambda item: item[1].casefold()):
            region_dir = staging / slug(region_code)
            match = "^" + re.escape(region_name) + "$"
            region_tiles = [tile for tile in index.get("tiles", []) if tile["region_code"] == region_code]
            selected_tiles = select_feature_rich_tiles(
                region_tiles, feature_counts, max_tiles_per_region,
            )
            selected_files = [tile["file"] for tile in selected_tiles]
            terrain = export_terrain(
                tile_index_path, heightmap_dir, region_dir,
                max_tiles=max_tiles_per_region, region_match=match,
                tile_files=selected_files,
            )
            osm = export_osm(
                objects_dir, tile_index_path, heightmap_dir, region_dir,
                region_match=match, max_tiles=len(selected_files),
                tile_files=selected_files,
            )

            region_functions = region_dir / "data" / "bekiuz" / "functions"
            for folder in ("parts", "tiles", "osm"):
                source = region_functions / folder
                if source.exists():
                    shutil.copytree(source, functions_dir / folder, dirs_exist_ok=True)
            region_build = region_functions / "build.mcfunction"
            if region_build.exists():
                master_calls.extend(
                    line for line in region_build.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                )
            region_reports.append({
                "region": region_name,
                "region_code": region_code,
                "terrain_tiles": terrain["tiles"],
                "osm_tiles": osm["tiles"],
            })
            print(f"Built {region_name}: {len(selected_files)} connected tile(s)", flush=True)

    if not master_calls:
        raise ValueError("No terrain or OSM function calls were generated.")
    (functions_dir / "build.mcfunction").write_text("\n".join(master_calls) + "\n", encoding="utf-8")
    (output_dir / "pack.mcmeta").write_text(json.dumps({
        "pack": {"pack_format": 48, "description": "BEKIUZ Uzbekistan regional prototype (Java 1.21.2)"}
    }, indent=2) + "\n", encoding="utf-8")
    report = {
        "project": "BEKIUZ UZBEKISTAN",
        "edition": "Minecraft Java Edition 1.21.2",
        "prototype": True,
        "region_count": len(region_reports),
        "max_tiles_per_region": max_tiles_per_region,
        "terrain_attribution": index.get("attribution", ""),
        "osm_attribution": object_index.get("attribution", "© OpenStreetMap contributors"),
        "osm_license": object_index.get("license", "ODbL"),
        "regions": region_reports,
        "house_catalog": {
            "template_count": house_catalog["region_house_templates"],
            "gallery_function": house_catalog["gallery_function"],
            "note": "Optional local-scale gallery; detailed house templates are separate from the 30 m/block national terrain layer."
        },
        "how_to_run": [
            "For 14 regional Uzbek house samples, stand on a flat area and run /function bekiuz:houses/gallery.",
            "Copy this datapack folder into a Java world save's datapacks directory.",
            "Open the world and run /reload.",
            "Back up the world, then run /function bekiuz:build.",
        ],
        "limits": [
            "This is a connected sample from each administrative region, not a complete national map.",
            "National-map building footprints remain simplified at 30 m/block; detailed house models are optional local-scale templates, not yet auto-fitted to each OSM footprint.",
            "Terrain is normalized to the Java world height range.",
        ],
    }
    (output_dir / "REGIONS_BUILD_REPORT.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tile-index", type=Path, required=True)
    parser.add_argument("--heightmap-dir", type=Path, required=True)
    parser.add_argument("--objects-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--max-tiles-per-region", type=int, default=1)
    args = parser.parse_args()
    if args.max_tiles_per_region < 1:
        parser.error("--max-tiles-per-region must be positive")
    result = build(args.tile_index, args.heightmap_dir, args.objects_dir,
                   args.output_dir, args.max_tiles_per_region)
    print(json.dumps({
        "region_count": result["region_count"],
        "tile_count": sum(len(r["terrain_tiles"]) for r in result["regions"]),
        "output_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
