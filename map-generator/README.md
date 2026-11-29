# Map data preparation

The first pipeline stage checks administrative boundary data before any Minecraft
terrain is generated.

## 1. Prepare the ADM1 file

Obtain an Uzbekistan ADM1 GeoJSON release from geoBoundaries. Confirm the release
metadata and license before using or redistributing it. The expected dataset has
14 first-level units: 12 regions, the Republic of Karakalpakstan, and Tashkent city.

Keep the original download at:

`map-data/raw/uzbekistan-adm1.geojson`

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
