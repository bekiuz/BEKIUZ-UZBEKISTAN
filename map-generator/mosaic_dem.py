#!/usr/bin/env python3
"""Mosaic verified Copernicus DEM tiles and clip the result to Uzbekistan."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.mask import mask
from rasterio.merge import merge


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def mosaic_tiles(tile_paths: list[Path], boundary: dict, output_path: Path) -> dict:
    if not tile_paths:
        raise ValueError("No DEM tiles were supplied.")
    if boundary.get("type") != "FeatureCollection":
        raise ValueError("Boundary input must be a GeoJSON FeatureCollection.")

    shapes = [
        feature["geometry"]
        for feature in boundary.get("features", [])
        if isinstance(feature, dict) and isinstance(feature.get("geometry"), dict)
    ]
    if not shapes:
        raise ValueError("Boundary GeoJSON contains no polygon geometries.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_name(output_path.stem + ".unclipped.tif")
    nodata = -9999.0

    try:
        with rasterio.open(tile_paths[0]) as first:
            target_crs = first.crs
            target_resolution = first.res
        if target_crs is None:
            raise ValueError("DEM tiles must have a defined CRS.")

        sources = []
        try:
            for path in sorted(tile_paths):
                dataset = rasterio.open(path)
                if dataset.crs != target_crs:
                    dataset.close()
                    raise ValueError(f"Mixed CRS detected in DEM tile: {path.name}")
                sources.append(dataset)

            merge(
                sources,
                nodata=nodata,
                dtype="float32",
                res=target_resolution,
                dst_path=temporary_path,
                dst_kwds={
                    "driver": "GTiff",
                    "compress": "deflate",
                    "predictor": 3,
                    "tiled": True,
                    "blockxsize": 256,
                    "blockysize": 256,
                    "BIGTIFF": "IF_SAFER",
                    "nodata": nodata,
                },
                mem_limit=64,
                method="first",
            )
        finally:
            for dataset in sources:
                dataset.close()

        with rasterio.open(temporary_path) as source:
            clipped, transform = mask(
                source, shapes, crop=True, nodata=nodata, filled=True
            )
            # This output is single-band; remove singleton band/axis dimensions
            # so Rasterio receives a plain (height, width) array for write(..., 1).
            clipped = np.squeeze(clipped)
            if clipped.ndim != 2:
                raise ValueError(f"Expected a 2D single-band mosaic, got shape {clipped.shape}.")
            profile = source.profile.copy()
            profile.update(
                driver="GTiff",
                height=clipped.shape[0],
                width=clipped.shape[1],
                transform=transform,
                dtype="float32",
                count=1,
                nodata=nodata,
                compress="deflate",
                predictor=3,
                tiled=True,
                blockxsize=256,
                blockysize=256,
                BIGTIFF="IF_SAFER",
            )
            with rasterio.open(output_path, "w", **profile) as destination:
                destination.write(clipped.astype(np.float32), 1)
                factors = [
                    factor for factor in (2, 4, 8, 16)
                    if min(clipped.shape) // factor >= 1
                ]
                if factors:
                    destination.build_overviews(factors, Resampling.average)
                    destination.update_tags(ns="rio_overview", resampling="average")
        temporary_path.unlink(missing_ok=True)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    minimum = float("inf")
    maximum = float("-inf")
    valid_pixels = 0
    with rasterio.open(output_path) as result:
        for _, window in result.block_windows(1):
            values = result.read(1, window=window, masked=True)
            if values.count():
                minimum = min(minimum, float(values.min()))
                maximum = max(maximum, float(values.max()))
                valid_pixels += int(values.count())
        if not valid_pixels:
            raise ValueError("Clipped national mosaic contains no valid elevation pixels.")
        bounds = result.bounds
        metadata = {
            "project": "BEKIUZ UZBEKISTAN",
            "dataset": "Copernicus DEM GLO-90",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_tile_count": len(tile_paths),
            "source_tile_files": [path.name for path in sorted(tile_paths)],
            "crs": result.crs.to_string(),
            "bounds": {
                "west": bounds.left, "south": bounds.bottom,
                "east": bounds.right, "north": bounds.top,
            },
            "width_pixels": result.width,
            "height_pixels": result.height,
            "pixel_size": list(result.res),
            "valid_pixel_count": valid_pixels,
            "minimum_elevation_m": minimum,
            "maximum_elevation_m": maximum,
            "nodata": nodata,
            "file": output_path.name,
            "size_bytes": output_path.stat().st_size,
            "sha256": sha256_file(output_path),
            "attribution": "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved",
            "note": "DEM clipped to the national ADM1 boundary union. GLO-90 is approximately 90 m class data.",
        }

    metadata_path = output_path.with_suffix(".metadata.json")
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tiles-dir", type=Path, default=Path("map-data/raw/dem-batches/full-country"))
    parser.add_argument("--boundary", type=Path, default=Path("map-data/raw/uzbekistan-adm1.geojson"))
    parser.add_argument("--output", type=Path, default=Path("map-data/processed/uzbekistan-dem-mosaic.tif"))
    args = parser.parse_args()
    try:
        tile_paths = sorted(args.tiles_dir.glob("Copernicus_DSM_COG_*.tif"))
        boundary = json.loads(args.boundary.read_text(encoding="utf-8"))
        metadata = mosaic_tiles(tile_paths, boundary, args.output)
        print(
            f"Created national DEM mosaic: {metadata['width_pixels']}x{metadata['height_pixels']} px, "
            f"{metadata['source_tile_count']} tiles, "
            f"elevation {metadata['minimum_elevation_m']:.1f}..{metadata['maximum_elevation_m']:.1f} m."
        )
        print(f"Saved: {args.output}")
        return 0
    except (OSError, json.JSONDecodeError, ValueError, rasterio.errors.RasterioError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
