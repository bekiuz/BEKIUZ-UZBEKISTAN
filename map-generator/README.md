# Map data preparation

The first pipeline stage checks administrative boundary data before any Minecraft
terrain is generated.

## 1. Download the ADM1 file

The downloader requests the current geoBoundaries `gbOpen` Uzbekistan ADM1 metadata,
uses its published GeoJSON download URL, and stores both the geometry and original
metadata locally. The current API record reports 14 features and an ODbL 1.0 license;
check the saved metadata again before redistribution.

From the repository root, run:

```bash
python map-generator/download_admin_boundaries.py
```

The files are saved as `map-data/raw/uzbekistan-adm1.geojson` and
`map-data/raw/uzbekistan-adm1.metadata.json`. The raw data folder is intentionally
excluded from normal Git commits.

Do not commit large raw datasets unless the repository maintainers explicitly
choose a suitable storage and licensing approach.

## 2. Validate the file

From the repository root, run:

```bash
python map-generator/inspect_geojson.py map-data/raw/uzbekistan-adm1.geojson
python map-generator/validate_admin_boundaries.py map-data/raw/uzbekistan-adm1.geojson
```

The validator checks GeoJSON structure, the 14-feature count, polygon geometry,
and broad coordinate bounds. It is an initial quality gate, not a topology or
official-boundary accuracy certification.

## 3. Run tests

```bash
python -m unittest discover -s tests -v
```

## 4. Terrain source

Start with Copernicus DEM GLO-90 for a globally available baseline. Consider
GLO-30 only after confirming current account eligibility and download access.
Preserve the required attribution in distributed project materials.

## 5. Verify and download a first DEM sample

The pipeline checks planned tile names against the official Copernicus S3 tile index,
then downloads one GLO-90 sample tile around Tashkent:

```bash
python map-generator/plan_dem_tiles.py
python map-generator/verify_dem_tiles.py
python map-generator/download_dem_sample.py
```

The sample downloader selects the verified tile containing 41.3° N, 69.2° E.
It checks the TIFF header and records the source URL, UTC download time, file size,
SHA-256 checksum, and attribution in a metadata sidecar. The raster is stored under
`map-data/raw/dem-samples/` and is not committed to Git. GitHub Actions uploads it
as a temporary artifact for inspection.

This is deliberately one sample tile only. It is not the full Uzbekistan DEM mosaic
and does not yet generate Minecraft terrain.


## 6. Build the first heightmap

Install the processing dependencies and convert the downloaded sample:

```bash
python -m pip install -r requirements-map.txt
python map-generator/build_heightmap.py --size 256
```

The script writes a 256 × 256 16-bit PNG and a metadata JSON sidecar to
`map-data/processed/dem-samples/`. The sidecar records the elevation range and
georeferencing information needed to interpret the pixel values. GitHub Actions
runs this step automatically and includes both outputs in its artifact.
