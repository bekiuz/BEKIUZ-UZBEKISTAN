#!/usr/bin/env python3
"""Download one verified Copernicus DEM tile for a small terrain prototype."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

DEFAULT_PLAN = Path("map-data/processed/uzbekistan-dem-available-tile-plan.json")
DEFAULT_OUTPUT_DIR = Path("map-data/raw/dem-samples")


def find_tile(plan: dict, latitude: float, longitude: float) -> dict:
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError("Latitude/longitude are outside valid geographic ranges.")
    target_lat, target_lon = math.floor(latitude), math.floor(longitude)
    for tile in plan.get("tiles", []):
        corner = tile.get("southwest_corner", {})
        if corner.get("latitude") == target_lat and corner.get("longitude") == target_lon:
            return tile
    raise ValueError(
        f"No verified {plan.get('resolution')} tile covers "
        f"latitude {latitude}, longitude {longitude}."
    )


def download_tile(tile: dict, output_dir: Path, resolution: str) -> dict:
    tile_id = tile.get("tile_id", "")
    url = tile.get("url", "")
    if not tile_id.startswith("Copernicus_DSM_COG_") or not url.startswith("https://"):
        raise ValueError("Tile entry is missing a valid Copernicus tile ID or HTTPS URL.")

    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"{tile_id}.tif"
    temporary = target.with_suffix(".tif.part")
    digest = hashlib.sha256()
    total = 0
    request = Request(url, headers={"User-Agent": "BEKIUZ-UZBEKISTAN/0.1 terrain-data-prep"})
    try:
        with urlopen(request, timeout=60) as response, temporary.open("wb") as stream:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                stream.write(chunk)
                digest.update(chunk)
                total += len(chunk)
        with temporary.open("rb") as stream:
            header = stream.read(4)
        if len(header) != 4 or header[:2] not in (b"II", b"MM") or header[2:] not in (bytes((42, 0)), bytes((43, 0))):
            raise ValueError("Downloaded file does not have a valid TIFF/BigTIFF header.")
        temporary.replace(target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    metadata = {
        "project": "BEKIUZ UZBEKISTAN",
        "dataset": "Copernicus DEM",
        "resolution": resolution,
        "tile_id": tile_id,
        "source_url": url,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "file": target.name,
        "size_bytes": total,
        "sha256": digest.hexdigest(),
        "note": "One sample tile only; not a complete Uzbekistan terrain mosaic.",
        "attribution": "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved",
    }
    metadata_path = target.with_suffix(".metadata.json")
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--latitude", type=float, default=41.3, help="Sample point latitude (default: Tashkent area)")
    parser.add_argument("--longitude", type=float, default=69.2, help="Sample point longitude (default: Tashkent area)")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        tile = find_tile(plan, args.latitude, args.longitude)
        metadata = download_tile(tile, args.output_dir, plan["resolution"])
        print(f"Downloaded sample: {metadata['tile_id']}")
        print(f"Size: {metadata['size_bytes']} bytes")
        print(f"SHA-256: {metadata['sha256']}")
        print(f"Saved: {args.output_dir / metadata['file']}")
        return 0
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
