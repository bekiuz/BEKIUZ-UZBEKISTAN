#!/usr/bin/env python3
"""Validate basic GeoJSON structure and print feature and coordinate bounds.

This is a lightweight first-stage inspection tool. It does not reproject data,
validate topology, download datasets, or generate Minecraft terrain.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


def walk_positions(value: Any):
    """Yield [longitude, latitude, ...] coordinate positions recursively."""
    if (
        isinstance(value, list)
        and len(value) >= 2
        and all(isinstance(item, (int, float)) for item in value[:2])
    ):
        yield value
        return

    if isinstance(value, list):
        for item in value:
            yield from walk_positions(item)


def inspect_geojson(path: Path) -> int:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        print(f"ERROR: Cannot read file: {exc}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}", file=sys.stderr)
        return 1

    if not isinstance(data, dict):
        print("ERROR: GeoJSON root must be an object.", file=sys.stderr)
        return 1

    geojson_type = data.get("type")
    if geojson_type == "FeatureCollection":
        features = data.get("features")
        if not isinstance(features, list):
            print("ERROR: FeatureCollection.features must be an array.", file=sys.stderr)
            return 1
    elif geojson_type == "Feature":
        features = [data]
    else:
        print(
            "ERROR: Expected a GeoJSON FeatureCollection or Feature "
            f"(got {geojson_type!r}).",
            file=sys.stderr,
        )
        return 1

    positions = []
    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            print(f"WARNING: Feature {index} is not a valid Feature object.")
            continue
        geometry = feature.get("geometry")
        if geometry is None:
            continue
        if not isinstance(geometry, dict) or "coordinates" not in geometry:
            print(f"WARNING: Feature {index} has malformed geometry.")
            continue
        positions.extend(walk_positions(geometry["coordinates"]))

    print(f"File: {path}")
    print(f"GeoJSON type: {geojson_type}")
    print(f"Features: {len(features)}")
    print(f"Coordinate positions: {len(positions)}")

    if positions:
        longitudes = [float(position[0]) for position in positions]
        latitudes = [float(position[1]) for position in positions]
        print(
            "Bounds (longitude, latitude): "
            f"{min(longitudes):.6f}, {min(latitudes):.6f}, "
            f"{max(longitudes):.6f}, {max(latitudes):.6f}"
        )
    else:
        print("WARNING: No coordinate positions found.")

    return 0


def main() -> int:
    if len(sys.argv) != 2:
        print(
            "Usage: python map-generator/inspect_geojson.py <dataset.geojson>",
            file=sys.stderr,
        )
        return 2
    return inspect_geojson(Path(sys.argv[1]))


if __name__ == "__main__":
    raise SystemExit(main())
