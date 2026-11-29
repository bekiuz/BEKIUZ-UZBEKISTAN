# DEM tile planning

The DEM planner reads the downloaded Uzbekistan ADM1 GeoJSON and selects 1°
Copernicus DEM tiles that intersect the actual Polygon/MultiPolygon boundaries.
It avoids downloading the many empty tiles that fall inside the national
bounding rectangle but outside the country. It defaults to GLO-90.

Run from the repository root after downloading boundaries:

```bash
python map-generator/plan_dem_tiles.py
```

Optional higher-resolution public dataset selection:

```bash
python map-generator/plan_dem_tiles.py --resolution GLO-30
```

The output is written to `map-data/processed/uzbekistan-dem-tile-plan.json`.
Each entry includes the tile ID and public HTTPS COG URL. This tool only plans
downloads; it does not download raster files. Boundary-touching tiles may
include a small amount of terrain outside the country, which is expected.
Not every GLO-30 tile is publicly released; check availability before processing.

Copernicus DEM is a Digital Surface Model (DSM), so it can include vegetation
and built structures rather than bare-earth elevation. Keep the dataset
attribution and license terms with any redistributed derived terrain.
