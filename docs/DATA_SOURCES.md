# Geographic data sources and attribution

This file is the source register. Add an entry for every dataset used in a released map.

## Candidate sources

| Dataset | Intended use | License / attribution notes |
| --- | --- | --- |
| OpenStreetMap | Roads, paths, waterways, mapped buildings, place names, and points of interest | OSM data is available under the ODbL. Provide required attribution and review share-alike obligations for adapted databases. |
| Copernicus DEM | Elevation and terrain shape | Check the exact product's access and reuse terms; record product version and attribution requirements. |
| Official administrative boundary datasets | Region and district boundaries | Confirm publisher, date, license, and redistribution permissions before use. |
| Project-created assets | Custom buildings, textures, models, and sounds | Record creator and asset license in the asset manifest. |

## OpenStreetMap import

The project imports the Geofabrik Uzbekistan country extract, which is derived from OpenStreetMap and is updated regularly:

- Download page: https://download.geofabrik.de/asia/uzbekistan/
- PBF source: https://download.geofabrik.de/asia/uzbekistan-latest.osm.pbf
- Format: OSM PBF, processed with Osmium Tool
- Extracted tags: shops, amenities, tourism, leisure, historic places, roads, buildings, public transport, railways, and waterways
- Output: `map-data/processed/osm/uzbekistan-features.geojson`
- Workflow artifact: `uzbekistan-osm-features`
- License: Open Database License (ODbL)
- Attribution: `© OpenStreetMap contributors`

Run locally on Linux after installing Osmium Tool:

```bash
sudo apt-get install osmium-tool
python map-generator/download_osm_features.py
```

Raw PBF and generated GeoJSON are excluded from Git. The dedicated GitHub Actions workflow downloads the full country extract, verifies its MD5 checksum, exports the selected feature classes, and stores the result as a 14-day artifact.

OSM coverage is community-mapped and may be incomplete or outdated. An object missing from OSM must not be treated as proof that it does not exist. Before distributing an OSM-derived database, review the ODbL obligations for the exact use.

## Required dataset metadata

For each imported dataset, record:

- dataset name and publisher,
- source URL,
- retrieval date,
- version / timestamp,
- license and attribution text,
- coordinate reference system (CRS),
- geographic coverage,
- processing steps,
- checksum where practical.

## OpenStreetMap attribution

When OSM-derived data is displayed or distributed, include an appropriate notice such as:

`© OpenStreetMap contributors`

Also provide a link to the OpenStreetMap copyright page in the project's distribution materials. This short notice is not a substitute for reviewing the ODbL obligations for the specific data use.

## Important

Do not assume that a dataset is public domain just because it can be downloaded for free. Do not commit third-party game assets, paid map tiles, or datasets with unclear redistribution rights. Keep source files and generated derivatives traceable.
