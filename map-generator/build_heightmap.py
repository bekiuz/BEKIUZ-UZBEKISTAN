#!/usr/bin/env python3
"""Convert a Copernicus DEM sample into a compact 16-bit heightmap."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling

DEFAULT_INPUT_DIR = Path("map-data/raw/dem-samples")
DEFAULT_OUTPUT_DIR = Path("map-data/processed/dem-samples")
DEFAULT_SIZE = 256


def encode_elevations(values: np.ndarray, valid_mask: np.ndarray) -> tuple[np.ndarray, float, float]:
    """Scale valid elevation values to uint16 while keeping no-data pixels at zero."""
    valid = values[valid_mask]
    if valid.size == 0:
        raise ValueError("DEM contains no valid elevation pixels.")
    minimum = float(np.min(valid))
    maximum = float(np.max(valid))
    encoded = np.zeros(values.shape, dtype=np.uint16)
    if maximum > minimum:
        scaled = np.rint((values[valid_mask] - minimum) * (65535.0 / (maximum - minimum)))
        encoded[valid_mask] = np.clip(scaled, 0, 65535).astype(np.uint16)
    else:
        encoded[valid_mask] = 32768
    return encoded, minimum, maximum


def build_heightmap(source: Path, output_dir: Path, size: int = DEFAULT_SIZE) -> dict:
    if size < 16 or size > 2048:
        raise ValueError("Heightmap size must be between 16 and 2048 pixels.")
    if not source.is_file():
        raise FileNotFoundError(f"DEM sample not found: {source}")

    output_dir.mkdir(parents=True, exist_ok=True)
    with rasterio.open(source) as dataset:
        if dataset.count < 1:
            raise ValueError("DEM raster has no bands.")
        band = dataset.read(
            1,
            out_shape=(size, size),
            resampling=Resampling.average,
            masked=True,
        )
        values = np.asarray(band.filled(0), dtype=np.float64)
        valid_mask = ~np.ma.getmaskarray(band) & np.isfinite(values)
        encoded, minimum, maximum = encode_elevations(values, valid_mask)
        transform = dataset.transform * dataset.transform.scale(
            dataset.width / size, dataset.height / size
        )
        bounds = rasterio.transform.array_bounds(size, size, transform)
        crs = str(dataset.crs) if dataset.crs else None

    image_path = output_dir / f"{source.stem}-heightmap.png"
    Image.fromarray(encoded, mode="I;16").save(image_path, optimize=True)
    valid_values = values[valid_mask]
    metadata = {
        "project": "BEKIUZ UZBEKISTAN",
        "source_file": source.name,
        "heightmap_file": image_path.name,
        "width": size,
        "height": size,
        "encoding": "16-bit grayscale; 0-65535 maps linearly from min_elevation_m to max_elevation_m; zero pixels are no-data",
        "min_elevation_m": minimum,
        "max_elevation_m": maximum,
        "mean_elevation_m": float(np.mean(valid_values)),
        "valid_pixel_percent": round(float(valid_mask.mean() * 100), 3),
        "bounds": [float(value) for value in bounds],
        "crs": crs,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "note": "One resampled DEM sample near Tashkent; not a full Uzbekistan heightmap or Minecraft world.",
    }
    metadata_path = image_path.with_suffix(".metadata.json")
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--size", type=int, default=DEFAULT_SIZE)
    args = parser.parse_args()
    try:
        samples = sorted(args.input_dir.glob("*.tif"))
        if not samples:
            raise FileNotFoundError(f"No DEM TIFF samples found in {args.input_dir}")
        metadata = build_heightmap(samples[0], args.output_dir, args.size)
        print(f"Heightmap: {args.output_dir / metadata['heightmap_file']}")
        print(f"Elevation range: {metadata['min_elevation_m']:.1f}–{metadata['max_elevation_m']:.1f} m")
        print(f"Valid pixels: {metadata['valid_pixel_percent']}%")
        return 0
    except (OSError, ValueError, rasterio.errors.RasterioError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
