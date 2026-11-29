# Architecture

## Project goal

Recreate Uzbekistan as a geographically grounded Minecraft Java world first, with Bedrock export planned later. The scope is 12 regions, the Republic of Karakalpakstan, and Tashkent city.

## Data pipeline

1. **Administrative boundaries:** geoBoundaries ADM1 GeoJSON; validate 14 polygon features.
2. **Elevation:** Copernicus DEM GLO-90; plan and verify source tiles, download, mosaic, and clip to Uzbekistan.
3. **Terrain tiles:** reproject elevation into one national Lambert Conformal Conic CRS and encode tile-local 16-bit heightmaps.
4. **Mapped features:** Geofabrik's Uzbekistan OpenStreetMap extract; export roads, buildings, shops, amenities, waterways, transport and points of interest.
5. **Minecraft placement:** project OSM geometries into the same national coordinates and write tile-local object manifests.
6. **World export:** convert heightmaps and object manifests into real Java Edition chunks, roads and structures. This stage is not complete yet.

## Repository boundaries

- `map-data/raw/`: downloaded source files; ignored by Git.
- `map-data/processed/`: generated rasters, GeoJSON and placement manifests; ignored by Git.
- `map-generator/`: reproducible download, validation, reprojection and conversion scripts.
- `minecraft-mod/`: planned Java Edition integration.
- `bedrock-addon/`: planned Bedrock export.
- `docs/`: architecture, source licensing and operating notes.

## Coordinate and scale policy

Keep source geometry in WGS84 (EPSG:4326). Reproject all regions and OSM features into the single Uzbekistan Lambert Conformal Conic CRS stored in `config/world.json` before measuring distances or converting coordinates to Minecraft blocks. The current terrain baseline is Copernicus GLO-90 at 30 metres per horizontal block. GLO-90 is approximately 90-metre source data; resampling it to 30-metre blocks does not create additional geographic detail.

## Data and licensing

- OpenStreetMap-derived data is ODbL. Preserve `© OpenStreetMap contributors` attribution and review share-alike obligations before distributing derived databases.
- Copernicus DEM attribution must remain with redistributed terrain.
- geoBoundaries license metadata must be retained with each downloaded boundary release.
- Do not scrape Google Maps or commit third-party copyrighted game assets.

## Reliability rules

- Every pipeline stage must validate that it produced non-empty, structurally valid output.
- CI must fail if the boundary count is wrong, a raster has no valid pixels, no heightmap tiles are generated, or a placement manifest is empty unexpectedly.
- Large downloads and generated outputs belong in expiring workflow artifacts, not Git commits.
- OSM coverage may be incomplete; missing mapped features do not prove real-world absence.
