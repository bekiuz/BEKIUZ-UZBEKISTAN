# DEM tile planning

The DEM planner derives the bounding box from the downloaded Uzbekistan ADM1
GeoJSON and lists the 1° Copernicus DEM tiles that intersect that bounding box.
It defaults to GLO-90, which is the initial terrain baseline.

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
downloads; it does not download the raster files. Bounding-box selection can
include tiles outside the national boundary, and not every GLO-30 tile is
publicly released. Check availability before processing.

Copernicus DEM is a Digital Surface Model (DSM), so it can include vegetation
and built structures rather than bare-earth elevation. Keep the dataset
attribution and license terms with any redistributed derived terrain.
