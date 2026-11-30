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


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", value.lower()).strip("-") or "region"


def build(tile_index_path: Path, heightmap_dir: Path, objects_dir: Path,
          output_dir: Path, max_tiles_per_region: int = 1) -> dict:
    index = json.loads(tile_index_path.read_text(encoding="utf-8"))
    regions = {}
    for tile in index.get("tiles", []):
        regions.setdefault(tile["region_code"], tile["region"])
    if not regions:
        raise ValueError("Terrain tile index has no regions.")

    output_dir.mkdir(parents=True, exist_ok=True)
    functions_dir = output_dir / "data" / "bekiuz" / "functions"
    functions_dir.mkdir(parents=True, exist_ok=True)
    for name in ("parts", "tiles", "osm"):
        shutil.rmtree(functions_dir / name, ignore_errors=True)
    master_calls = []
    region_reports = []

    with tempfile.TemporaryDirectory(prefix="bekiuz-region-staging-") as temp:
        staging = Path(temp)
        for region_code, region_name in sorted(regions.items(), key=lambda item: item[1].casefold()):
            region_dir = staging / slug(region_code)
            match = "^" + re.escape(region_name) + "$"
            terrain = export_terrain(
                tile_index_path, heightmap_dir, region_dir,
                max_tiles=max_tiles_per_region, region_match=match,
            )
            selected_files = [item["heightmap"] for item in terrain["tiles"]]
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
        "regions": region_reports,
        "how_to_run": [
            "Copy this datapack folder into a Java world save's datapacks directory.",
            "Open the world and run /reload.",
            "Back up the world, then run /function bekiuz:build.",
        ],
        "limits": [
            "This is a connected sample from each administrative region, not a complete national map.",
            "Buildings are simplified footprints; only mapped OSM objects are included.",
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
