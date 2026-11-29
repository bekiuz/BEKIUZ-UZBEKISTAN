# Map data preparation

The first pipeline stage checks administrative boundary data before any Minecraft terrain is generated.

## 1. Download the ADM1 file

The downloader requests the current geoBoundaries `gbOpen` Uzbekistan ADM1 metadata, uses its published GeoJSON download URL, and stores both the geometry and original metadata locally. The current API record reports 14 features and an ODbL 1.0 license; check the saved metadata again before redistribution.

```bash
python map-generator/download_admin_boundaries.py
```

The files are saved as `map-data/raw/uzbekistan-adm1.geojson` and `map-data/raw/uzbekistan-adm1.metadata.json`. The raw data folder is intentionally excluded from normal Git commits.

## 2. Validate boundaries

```bash
python map-generator/inspect_geojson.py map-data/raw/uzbekistan-adm1.geojson
python map-generator/validate_admin_boundaries.py map-data/raw/uzbekistan-adm1.geojson
python -m unittest discover -s tests -v
```

## 3. Import real-world objects and roads from OpenStreetMap

The free Geofabrik Uzbekistan extract supplies the OSM data for the entire country. The importer verifies the source checksum, uses Osmium Tool to extract shops, amenities, buildings, roads, tourism/leisure/historic places, public transport, railways, and waterways, then exports GeoJSON.

```bash
sudo apt-get install osmium-tool
python map-generator/download_osm_features.py
```

Output: `map-data/processed/osm/uzbekistan-features.geojson` and a metadata sidecar. Raw and processed data are not committed to Git; run the **Import Uzbekistan OpenStreetMap data** GitHub Actions workflow and download its artifact. OSM coverage can be incomplete. Include `© OpenStreetMap contributors` attribution and follow the ODbL.

## 4. Terrain data

Use Copernicus DEM GLO-90 for the national baseline. GLO-30 may be considered only after confirming current provider access. The DEM pipeline plans and downloads the tiles intersecting all Uzbekistan ADM1 polygons, builds a national mosaic, and generates projected 16-bit Minecraft heightmap tiles.

See [MINECRAFT_HEIGHTMAPS.md](MINECRAFT_HEIGHTMAPS.md) for heightmap details and [DATA_SOURCES.md](../docs/DATA_SOURCES.md) for licensing and attribution.
