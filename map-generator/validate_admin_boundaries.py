#!/usr/bin/env python3
"""Validate the first-level administrative boundary GeoJSON for Uzbekistan."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

EXPECTED_FEATURES = 14
UZBEKISTAN_BOUNDS = (55.0, 36.0, 74.0, 47.0)
POLYGON_TYPES = {"Polygon", "MultiPolygon"}


def positions(value: Any):
    if (
        isinstance(value, list)
        and len(value) >= 2
        and isinstance(value[0], (int, float))
        and isinstance(value[1], (int, float))
    ):
        yield value
    elif isinstance(value, list):
        for child in value:
            yield from positions(child)


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Cannot read valid JSON: {exc}"]

    if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
        return ["Root must be a GeoJSON FeatureCollection."]

    features = data.get("features")
    if not isinstance(features, list):
        return ["FeatureCollection.features must be an array."]
    if len(features) != EXPECTED_FEATURES:
        errors.append(
            f"Expected {EXPECTED_FEATURES} ADM1 features "
            f"(12 regions + Karakalpakstan + Tashkent city), found {len(features)}."
        )

    all_positions = []
    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            errors.append(f"Feature {index} is not a GeoJSON Feature.")
            continue
        geometry = feature.get("geometry")
        if not isinstance(geometry, dict):
            errors.append(f"Feature {index} has no geometry.")
            continue
        if geometry.get("type") not in POLYGON_TYPES:
            errors.append(
                f"Feature {index} geometry must be Polygon or MultiPolygon."
            )
            continue
        feature_positions = list(positions(geometry.get("coordinates", [])))
        if not feature_positions:
            errors.append(f"Feature {index} has no coordinate positions.")
        all_positions.extend(feature_positions)

    if all_positions:
        west = min(float(p[0]) for p in all_positions)
        south = min(float(p[1]) for p in all_positions)
        east = max(float(p[0]) for p in all_positions)
        north = max(float(p[1]) for p in all_positions)
        min_lon, min_lat, max_lon, max_lat = UZBEKISTAN_BOUNDS
        if not (
            min_lon <= west <= max_lon
            and min_lon <= east <= max_lon
            and min_lat <= south <= max_lat
            and min_lat <= north <= max_lat
        ):
            errors.append(
                "Coordinates fall outside the broad Uzbekistan sanity bounds: "
                f"{west:.4f}, {south:.4f}, {east:.4f}, {north:.4f}."
            )

    return errors


def main() -> int:
    if len(sys.argv) != 2:
        print(
            "Usage: python map-generator/validate_admin_boundaries.py <adm1.geojson>",
            file=sys.stderr,
        )
        return 2

    path = Path(sys.argv[1])
    errors = validate(path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"OK: {path} contains {EXPECTED_FEATURES} valid ADM1 polygon features.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
