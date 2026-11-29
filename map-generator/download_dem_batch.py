#!/usr/bin/env python3
"""Download a bounded, resumable batch of verified Uzbekistan Copernicus DEM tiles."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

DEFAULT_PLAN = Path("map-data/processed/uzbekistan-dem-available-tile-plan.json")
DEFAULT_OUTPUT = Path("map-data/raw/dem-batches/batch-001")
ATTRIBUTION = "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_one(tile: dict, output_dir: Path, resolution: str) -> dict:
    tile_id = tile.get("tile_id", "")
    url = tile.get("url", "")
    if not tile_id.startswith("Copernicus_DSM_COG_") or not url.startswith("https://"):
        raise ValueError("Invalid tile ID or non-HTTPS tile URL.")

    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"{tile_id}.tif"
    sidecar = target.with_suffix(".metadata.json")
    if target.is_file() and sidecar.is_file():
        existing = json.loads(sidecar.read_text(encoding="utf-8"))
        if existing.get("sha256") == sha256_file(target):
            return {**existing, "status": "already-downloaded"}

    temporary = target.with_suffix(".tif.part")
    digest = hashlib.sha256()
    size = 0
    request = Request(url, headers={"User-Agent": "BEKIUZ-UZBEKISTAN/0.1 terrain-data-prep"})
    try:
        with urlopen(request, timeout=90) as response, temporary.open("wb") as stream:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                stream.write(chunk)
                digest.update(chunk)
                size += len(chunk)
        with temporary.open("rb") as stream:
            header = stream.read(4)
        if len(header) != 4 or header[:2] not in (b"II", b"MM") or header[2:] not in (bytes((42, 0)), bytes((43, 0))):
            raise ValueError(f"{tile_id}: response is not a valid TIFF/BigTIFF file.")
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
        "size_bytes": size,
        "sha256": digest.hexdigest(),
        "attribution": ATTRIBUTION,
    }
    sidecar.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {**metadata, "status": "downloaded"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument("--offset", type=int, default=0, help="Zero-based tile offset for the next batch")
    args = parser.parse_args()

    if args.limit < 1 or args.limit > 20 or args.offset < 0:
        parser.error("--limit must be 1..20 and --offset must be >= 0")

    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        tiles = plan.get("tiles", [])
        if not tiles:
            raise ValueError("Verified tile plan is empty.")
        batch = tiles[args.offset:args.offset + args.limit]
        if not batch:
            raise ValueError("Batch offset is beyond the end of the verified tile plan.")

        results = []
        for tile in batch:
            result = download_one(tile, args.output_dir, plan["resolution"])
            results.append(result)
            print(f"{result['status']}: {result['tile_id']} ({result['size_bytes']} bytes)")

        summary = {
            "project": "BEKIUZ UZBEKISTAN",
            "resolution": plan["resolution"],
            "batch_offset": args.offset,
            "requested_limit": args.limit,
            "downloaded_count": sum(item["status"] == "downloaded" for item in results),
            "already_present_count": sum(item["status"] == "already-downloaded" for item in results),
            "next_offset": args.offset + len(batch),
            "total_verified_tiles": len(tiles),
            "tiles": results,
        }
        summary_path = args.output_dir / "batch-summary.json"
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Batch complete: {len(batch)} of {len(tiles)} verified tiles; next offset {summary['next_offset']}.")
        return 0
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
