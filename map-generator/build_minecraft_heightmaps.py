#!/usr/bin/env python3
"""Create projected, region-aware Minecraft terrain heightmap tiles from the national DEM."""

from __future__ import annotations

import argparse
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from PIL import Image
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_geom


NODATA = -9999.0


def coordinate_pairs(value: Any):
    if isinstance(value, (list, tuple)) and len(value) >= 2 and all(
        isinstance(item, (int, float)) for item in value[:2]
    ):
        yield float(value[0]), float(value[1])
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from coordinate_pairs(child)


def utm_epsg(longitude: float, latitude: float) -> int:
    zone = max(1, min(60, int(math.floor((longitude + 180) / 6)) + 1))
    return (32600 if latitude >= 0 else 32700) + zone


def encode_heightmap(values: np.ndarray, valid: np.ndarray, minimum: float, maximum: float) -> np.ndarray:
    """Encode elevations consistently across every tile; zero is reserved for no-data."""
    encoded = np.zeros(values.shape, dtype=np.uint16)
    if not np.any(valid):
        return encoded
    if maximum <= minimum:
        encoded[valid] = 32768
    else:
        scaled = 1 + np.rint(
            np.clip((values[valid] - minimum) / (maximum - minimum), 0, 1) * 65534
        )
        encoded[valid] = scaled.astype(np.uint16)
    return encoded


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "region"


def _elevation_range(dataset: rasterio.io.DatasetReader) -> tuple[float, float]:
    minimum, maximum = float("inf"), float("-inf")
    for _, window in dataset.block_windows(1):
        values = dataset.read(1, window=window, masked=True)
        if values.count():
            minimum = min(minimum, float(values.min()))
            maximum = max(maximum, float(values.max()))
    if not math.isfinite(minimum) or not math.isfinite(maximum):
        raise ValueError("National DEM has no valid elevation pixels.")
    return minimum, maximum


def build_tiles(
    dem_path: Path,
    boundary_path: Path,
    output_dir: Path,
    tile_size_blocks: int = 512,
    meters_per_block: float = 30.0,
    limit: int | None = None,
) -> dict:
    if tile_size_blocks < 16:
        raise ValueError("tile_size_blocks must be at least 16.")
    if meters_per_block <= 0:
        raise ValueError("meters_per_block must be positive.")
    boundary = json.loads(boundary_path.read_text(encoding="utf-8"))
    if boundary.get("type") != "FeatureCollection":
        raise ValueError("Boundary input must be a GeoJSON FeatureCollection.")
    features = boundary.get("features", [])
    if not features:
        raise ValueError("Boundary input contains no features.")

    output_dir.mkdir(parents=True, exist_ok=True)
    tile_records = []
    diagnostics = {"regions_seen": 0, "candidate_tiles": 0, "inside_tiles": 0, "valid_tiles": 0}
    with rasterio.open(dem_path) as source:
        if source.crs is None:
            raise ValueError("National DEM must have a CRS.")
        minimum, maximum = _elevation_range(source)
        print(f"DEM diagnostics: CRS={source.crs}, bounds={source.bounds}, size={source.width}x{source.height}, nodata={source.nodata}")
        tile_span = tile_size_blocks * meters_per_block

        for feature_index, feature in enumerate(features, start=1):
            geometry = feature.get("geometry") or {}
            if geometry.get("type") not in ("Polygon", "MultiPolygon"):
                continue
            diagnostics["regions_seen"] += 1
            properties = feature.get("properties") or {}
            region_name = str(properties.get("shapeName") or f"region-{feature_index}")
            region_code = str(properties.get("shapeISO") or f"UZ-{feature_index:02d}")
            coords = list(coordinate_pairs(geometry.get("coordinates", [])))
            if not coords:
                continue
            center_lon = (min(p[0] for p in coords) + max(p[0] for p in coords)) / 2
            center_lat = (min(p[1] for p in coords) + max(p[1] for p in coords)) / 2
            target_epsg = utm_epsg(center_lon, center_lat)
            target_crs = f"EPSG:{target_epsg}"
            projected = transform_geom("EPSG:4326", target_crs, geometry)
            projected_coords = list(coordinate_pairs(projected.get("coordinates", [])))
            if not projected_coords:
                continue
            min_x = min(p[0] for p in projected_coords)
            min_y = min(p[1] for p in projected_coords)
            max_x = max(p[0] for p in projected_coords)
            max_y = max(p[1] for p in projected_coords)
            print(f"Region {region_code}: UTM={target_crs}, projected_bounds=({min_x:.1f},{min_y:.1f},{max_x:.1f},{max_y:.1f})")
            x_start = math.floor(min_x / tile_span)
            x_end = math.floor(max_x / tile_span)
            y_start = math.floor(min_y / tile_span)
            y_end = math.floor(max_y / tile_span)

            for tile_x in range(x_start, x_end + 1):
                for tile_y in range(y_start, y_end + 1):
                    diagnostics["candidate_tiles"] += 1
                    left = tile_x * tile_span
                    bottom = tile_y * tile_span
                    right = left + tile_span
                    top = bottom + tile_span
                    transform = from_origin(left, top, meters_per_block, meters_per_block)
                    shape = (tile_size_blocks, tile_size_blocks)
                    inside = geometry_mask(
                        [projected], out_shape=shape, transform=transform,
                        invert=True, all_touched=False,
                    )
                    if not inside.any():
                        continue
                    diagnostics["inside_tiles"] += 1
                    elevations = np.full(shape, NODATA, dtype=np.float32)
                    reproject(
                        source=rasterio.band(source, 1),
                        destination=elevations,
                        src_transform=source.transform,
                        src_crs=source.crs,
                        src_nodata=source.nodata,
                        dst_transform=transform,
                        dst_crs=target_crs,
                        dst_nodata=NODATA,
                        resampling=Resampling.bilinear,
                        init_dest_nodata=True,
                    )
                    valid = inside & np.isfinite(elevations) & (elevations != NODATA)
                    if not valid.any():
                        continue
                    diagnostics["valid_tiles"] += 1
                    encoded = encode_heightmap(elevations, valid, minimum, maximum)
                    filename = (
                        f"{_slug(region_code)}-{tile_x:+06d}-{tile_y:+06d}-heightmap.png"
                    )
                    image_path = output_dir / filename
                    Image.fromarray(encoded, mode="I;16").save(image_path, optimize=True)
                    tile_records.append({
                        "file": filename,
                        "region": region_name,
                        "region_code": region_code,
                        "crs": target_crs,
                        "tile_grid": {"x": tile_x, "y": tile_y},
                        "bounds_m": {"west": left, "south": bottom, "east": right, "north": top},
                        "width_blocks": tile_size_blocks,
                        "height_blocks": tile_size_blocks,
                        "meters_per_block": meters_per_block,
                        "valid_pixel_percent": round(float(valid.mean() * 100), 3),
                    })
            print(f"Processed {region_name} ({region_code})")

    print(f"Heightmap diagnostics: {diagnostics}")
    if not tile_records:
        raise ValueError(f"No terrain tiles were generated. Diagnostics: {diagnostics}. Check DEM CRS/coverage against the projected region polygons.")

    if limit is not None:
        # Limit is applied to the produced index, primarily for quick local smoke tests.
        tile_records = tile_records[:limit]
    index = {
        "project": "BEKIUZ UZBEKISTAN",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_dem": dem_path.name,
        "source_resolution": "Copernicus DEM GLO-90 (~90 m)",
        "source_elevation_range_m": {"minimum": minimum, "maximum": maximum},
        "height_encoding": "16-bit grayscale; zero=no-data; 1..65535 maps to the national elevation range",
        "tile_size_blocks": tile_size_blocks,
        "meters_per_block": meters_per_block,
        "projection_policy": "Each administrative region is processed in its own centroid-selected UTM zone; regions crossing zones are split only in later refinement.",
        "tile_count": len(tile_records),
        "tiles": tile_records,
        "attribution": "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved",
    }
    index_path = output_dir / "tile-index.json"
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return index


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dem", type=Path, default=Path("map-data/processed/uzbekistan-dem-mosaic.tif"))
    parser.add_argument("--boundary", type=Path, default=Path("map-data/raw/uzbekistan-adm1.geojson"))
    parser.add_argument("--output-dir", type=Path, default=Path("map-data/processed/minecraft-heightmaps"))
    parser.add_argument("--tile-size-blocks", type=int, default=512)
    parser.add_argument("--meters-per-block", type=float, default=30.0)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    try:
        index = build_tiles(
            args.dem, args.boundary, args.output_dir,
            args.tile_size_blocks, args.meters_per_block, args.limit,
        )
        print(f"Created {index['tile_count']} Minecraft-ready heightmap tiles in {args.output_dir}")
        return 0
    except (OSError, ValueError, json.JSONDecodeError, rasterio.errors.RasterioError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
