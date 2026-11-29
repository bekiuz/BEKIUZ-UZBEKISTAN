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
