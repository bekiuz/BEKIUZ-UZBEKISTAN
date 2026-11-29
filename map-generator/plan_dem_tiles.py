#!/usr/bin/env python3
"""Build a Copernicus DEM tile plan using actual Uzbekistan boundary polygons."""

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
EPSILON = 1e-10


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


def point_in_ring(point: tuple[float, float], ring: list) -> bool:
    x, y = point
    inside = False
    for index, current in enumerate(ring):
        previous = ring[index - 1]
        x1, y1 = float(previous[0]), float(previous[1])
        x2, y2 = float(current[0]), float(current[1])
        if ((y1 > y) != (y2 > y)):
            crossing_x = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < crossing_x:
                inside = not inside
    return inside


def point_in_polygon(point: tuple[float, float], rings: list) -> bool:
    return bool(rings) and point_in_ring(point, rings[0]) and not any(
        point_in_ring(point, hole) for hole in rings[1:]
    )


def orientation(a, b, c) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def on_segment(a, b, p) -> bool:
    return (
        min(a[0], b[0]) - EPSILON <= p[0] <= max(a[0], b[0]) + EPSILON
        and min(a[1], b[1]) - EPSILON <= p[1] <= max(a[1], b[1]) + EPSILON
    )


def segments_intersect(a, b, c, d) -> bool:
    o1, o2 = orientation(a, b, c), orientation(a, b, d)
    o3, o4 = orientation(c, d, a), orientation(c, d, b)
    if ((o1 > EPSILON and o2 < -EPSILON) or (o1 < -EPSILON and o2 > EPSILON)) and (
        (o3 > EPSILON and o4 < -EPSILON) or (o3 < -EPSILON and o4 > EPSILON)
    ):
        return True
    return (
        (abs(o1) <= EPSILON and on_segment(a, b, c))
        or (abs(o2) <= EPSILON and on_segment(a, b, d))
        or (abs(o3) <= EPSILON and on_segment(c, d, a))
        or (abs(o4) <= EPSILON and on_segment(c, d, b))
    )


def ring_intersects_tile(ring: list, west: int, south: int) -> bool:
    east, north = west + 1, south + 1
    corners = [
        (west, south), (east, south), (east, north), (west, north)
    ]
    rect_edges = list(zip(corners, corners[1:] + corners[:1]))
    points = [(float(p[0]), float(p[1])) for p in ring]
    if any(west - EPSILON <= x <= east + EPSILON and south - EPSILON <= y <= north + EPSILON for x, y in points):
        return True
    for index, a in enumerate(points):
        b = points[(index + 1) % len(points)]
        if any(segments_intersect(a, b, c, d) for c, d in rect_edges):
            return True
    return False


def polygon_intersects_tile(rings: list, west: int, south: int) -> bool:
    if not rings or not rings[0]:
        return False
    if any(ring_intersects_tile(ring, west, south) for ring in rings):
        return True
    corners = [
        (west + EPSILON * 10, south + EPSILON * 10),
        (west + 1 - EPSILON * 10, south + EPSILON * 10),
        (west + 1 - EPSILON * 10, south + 1 - EPSILON * 10),
        (west + EPSILON * 10, south + 1 - EPSILON * 10),
    ]
    return any(point_in_polygon(corner, rings) for corner in corners)


def geometry_polygons(geometry: dict) -> list[list]:
    kind = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if kind == "Polygon" and isinstance(coordinates, list):
        return [coordinates]
    if kind == "MultiPolygon" and isinstance(coordinates, list):
        return coordinates
    return []


def build_plan(data: dict, resolution: str = "GLO-90") -> dict:
    if resolution not in BUCKETS:
        raise ValueError(f"Unsupported resolution: {resolution}")
    if data.get("type") != "FeatureCollection" or not isinstance(data.get("features"), list):
        raise ValueError("Input must be a GeoJSON FeatureCollection.")

    polygons = []
    coords = []
    for feature in data["features"]:
        geometry = feature.get("geometry") if isinstance(feature, dict) else None
        if not isinstance(geometry, dict):
            continue
        for polygon in geometry_polygons(geometry):
            if not polygon or not polygon[0]:
                continue
            polygons.append(polygon)
            coords.extend(positions(polygon))
    if not coords:
        raise ValueError("No Polygon or MultiPolygon coordinate positions found.")

    west = min(point[0] for point in coords)
    south = min(point[1] for point in coords)
    east = max(point[0] for point in coords)
    north = max(point[1] for point in coords)

    bucket, _ = BUCKETS[resolution]
    base_url = f"https://{bucket}.s3.eu-central-1.amazonaws.com"
    tiles = []
    for lat in range(math.floor(south), math.floor(north) + 1):
        for lon in range(math.floor(west), math.floor(east) + 1):
            if not any(polygon_intersects_tile(polygon, lon, lat) for polygon in polygons):
                continue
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
        "boundary_bbox": {"west": west, "south": south, "east": east, "north": north},
        "selection_method": "1-degree tiles intersecting the actual Polygon/MultiPolygon boundaries",
        "note": "Tiles are selected against administrative polygons rather than the full national bounding box.",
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
        print(f"Created {plan['tile_count']} polygon-intersecting {args.resolution} tile references: {args.output}")
        print("This step creates a plan only; it does not download raster files.")
        return 0
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
