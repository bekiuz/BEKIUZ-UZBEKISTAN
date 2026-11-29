#!/usr/bin/env python3
"""Filter a DEM tile plan against the official Copernicus S3 tile index."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.request import urlopen

BUCKETS = {
    "GLO-90": "copernicus-dem-90m",
    "GLO-30": "copernicus-dem-30m",
}
DEFAULT_INPUT = Path("map-data/processed/uzbekistan-dem-tile-plan.json")
DEFAULT_OUTPUT = Path("map-data/processed/uzbekistan-dem-available-tile-plan.json")


def parse_tile_list(text: str) -> set[str]:
    """Extract canonical tile directory names from the bucket's tileList.txt."""
    pattern = re.compile(r"Copernicus_DSM_COG_(?:10|30)_[NS]\d{2}_00_[EW]\d{3}_00_DEM")
    return set(pattern.findall(text))


def filter_plan(plan: dict, tile_list_text: str) -> dict:
    resolution = plan.get("resolution")
    if resolution not in BUCKETS:
        raise ValueError(f"Unsupported resolution in plan: {resolution}")
    available_names = parse_tile_list(tile_list_text)
    if not available_names:
        raise ValueError("The official tile list contained no recognizable Copernicus tile names.")

    available = []
    missing = []
    for tile in plan.get("tiles", []):
        target = available if tile.get("tile_id") in available_names else missing
        target.append(tile)

    if not available:
        raise ValueError("No planned tiles are present in the official Copernicus bucket index.")

    return {
        **plan,
        "selection_method": "planned 1-degree tiles filtered against official Copernicus tileList.txt",
        "tile_count": len(available),
        "tiles": available,
        "availability_check": {
            "bucket": BUCKETS[resolution],
            "index": f"https://{BUCKETS[resolution]}.s3.amazonaws.com/tileList.txt",
            "available_tile_count": len(available),
            "missing_tile_count": len(missing),
            "missing_tile_ids": [tile.get("tile_id") for tile in missing],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    try:
        plan = json.loads(args.input.read_text(encoding="utf-8"))
        resolution = plan.get("resolution")
        if resolution not in BUCKETS:
            raise ValueError(f"Unsupported resolution in plan: {resolution}")
        index_url = f"https://{BUCKETS[resolution]}.s3.amazonaws.com/tileList.txt"
        with urlopen(index_url, timeout=45) as response:
            index_text = response.read().decode("utf-8")
        result = filter_plan(plan, index_text)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        check = result["availability_check"]
        print(f"Official index check: {check['available_tile_count']} available, {check['missing_tile_count']} missing.")
        print(f"Saved verified plan: {args.output}")
        return 0
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
