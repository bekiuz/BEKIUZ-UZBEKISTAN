#!/usr/bin/env python3
"""Build a reproducible Copernicus DEM tile plan from Uzbekistan boundaries."""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BUCKETS = {
    "GLO-90": ("copernicus-dem-90m", "30"),
    "GLO-30": ("copernicus-dem-30m", "10"),
}
DEFAULT_BOUNDARY = Path("map-data/raw/uzbekistan-adm1.geojson")
DEFAULT_OUTPUT = Path("map-data/processed/uzbekistan-dem-tile-plan.json")


def positions(value: Any):
    if (
        isinstance(value, list)
        and len(value) >= 2
        and isinstance(value[0], (int, float))
        and isinstance(value[1], (int, float))
    ):
        yield float(value[0]), float(value[1])
    elif isinstance(value, list):
        for child in value:
            yield from positions(child)


def tile_coordinate(value: int, axis: str) -> str:
    if axis == "lat":
        return f"{'N' if value >= 0 else 'S'}{abs(value):02d}"
    return f"{'E' if value >= 0 else 'W'}{abs(value):03d}"


def tile_name(lat: int, lon: int, resolution: str = "GLO-90") -> str:
    if resolution not in BUCKETS:
        raise ValueError(f"Unsupported resolution: {resolution}")
    _, token = BUCKETS[resolution]
    return (
        f"Copernicus_DSM_COG_{token}_"
        f"{tile_coordinate(lat, 'lat')}_00_"
        f"{tile_coordinate(lon, 'lon')}_00_DEM"
    )


def build_plan(data: dict, resolution: str = "GLO-90") -> dict:
    if resolution not in BUCKETS:
        raise ValueError(f"Unsupported resolution: {resolution}")
    if data.get("type") != "FeatureCollection" or not isinstance(data.get("features"), list):
        raise ValueError("Input must be a GeoJSON FeatureCollection.")

    coords = []
    for feature in data["features"]:
        geometry = feature.get("geometry") if isinstance(feature, dict) else None
        if not isinstance(geometry, dict):
            continue
        coords.extend(positions(geometry.get("coordinates", [])))
    if not coords:
        raise ValueError("No coordinate positions found in boundary GeoJSON.")

    west = min(point[0] for point in coords)
    south = min(point[1] for point in coords)
    east = max(point[0] for point in coords)
    north = max(point[1] for point in coords)

    # Tile IDs refer to the integer-degree southwest corner.
    min_lon, max_lon = math.floor(west), math.floor(east)
    min_lat, max_lat = math.floor(south), math.floor(north)
    bucket, _ = BUCKETS[resolution]
    base_url = f"https://{bucket}.s3.eu-central-1.amazonaws.com"
    tiles = []
    for lat in range(min_lat, max_lat + 1):
        for lon in range(min_lon, max_lon + 1):
            name = tile_name(lat, lon, resolution)
            key = f"{name}/{name}.tif"
            tiles.append({
                "southwest_corner": {"latitude": lat, "longitude": lon},
                "tile_id": name,
                "url": f"{base_url}/{key}",
            })

    return {
        "project": "BEKIUZ UZBEKISTAN",
        "dataset": "Copernicus DEM",
        "resolution": resolution,
        "coordinate_system": "EPSG:4326",
        "source": "https://registry.opendata.aws/copernicus-dem/",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "boundary_bbox": {
            "west": west, "south": south, "east": east, "north": north
        },
        "selection_method": "1-degree tiles intersecting the boundary bounding box",
        "note": "Bounding-box selection may include tiles outside Uzbekistan. Check tile availability before downloading.",
        "tile_count": len(tiles),
        "tiles": tiles,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundary", type=Path, default=DEFAULT_BOUNDARY)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--resolution", choices=sorted(BUCKETS), default="GLO-90")
    args = parser.parse_args()

    try:
        data = json.loads(args.boundary.read_text(encoding="utf-8"))
        plan = build_plan(data, args.resolution)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Created {plan['tile_count']} {args.resolution} tile references: {args.output}")
        print("This step creates a plan only; it does not download raster files.")
        return 0
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
