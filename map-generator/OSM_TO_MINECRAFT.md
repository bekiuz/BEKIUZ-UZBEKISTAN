# Mapping OpenStreetMap objects to Minecraft tiles

After the terrain workflow successfully publishes `uzbekistan-terrain-heightmaps`, GitHub Actions automatically starts the **Map OSM objects to Minecraft tiles** workflow. The OSM input is downloaded from the latest verified country-import artifact. Manual dispatch is also available for selecting specific successful run IDs.

The converter reads the shared Uzbekistan Lambert Conformal Conic projection from `config/world.json`, matching the terrain tile grid. It projects each OSM geometry, clips it to the administrative region and heightmap tile, then writes tile-local Minecraft x/z coordinates and preserves OSM tags and attribution.

Output: `map-data/processed/minecraft-objects/`. Each heightmap tile gets a
matching `*-objects.json` file and `objects-index.json` summarizes coverage.
These are placement manifests, not yet Minecraft block/chunk files. A later
world-exporter stage must interpret tags into approved block palettes and
write Java Edition chunks.

Install dependencies and run locally:

```bash
python -m pip install pyproj shapely
python map-generator/map_osm_to_minecraft.py --osm PATH_TO_OSM_GEOJSON --boundary PATH_TO_ADM1_GEOJSON --tile-index PATH_TO_TILE_INDEX
```

OSM-derived output is licensed under ODbL and must retain `© OpenStreetMap contributors` attribution. Feature completeness depends on community mapping.
