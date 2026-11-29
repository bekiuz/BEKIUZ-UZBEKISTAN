# Full-country DEM acquisition

The national terrain pipeline now downloads verified Copernicus GLO-90 tiles in
small, resumable batches. This is the first country-scale data acquisition
step; it does not yet create the final Minecraft world.

## Run a batch

After downloading and validating ADM1 boundaries and verifying the official
Copernicus tile index:

```bash
python map-generator/plan_dem_tiles.py
python map-generator/verify_dem_tiles.py
python map-generator/download_dem_batch.py --limit 6 --offset 0
```

The default batch is six 1° tiles. GitHub Actions iterates through the complete
verified plan in six-tile batches, then creates a clipped national GeoTIFF
mosaic. The final mosaic and metadata are published as a temporary artifact.
Raw source tiles are kept in the CI workspace and are not committed to Git.

To continue with the next batch, increase the offset by the number of verified
tiles processed (normally 6):

```bash
python map-generator/download_dem_batch.py --limit 6 --offset 6
```

The script:
- only accepts HTTPS URLs and canonical Copernicus tile IDs from the verified plan;
- streams downloads to temporary files and checks the TIFF/BigTIFF header;
- records byte size, SHA-256, source URL, resolution, and required attribution;
- skips a previously downloaded tile when its sidecar checksum still matches;
- writes batch-summary.json with the next offset and progress.

## Full-country roadmap

1. [x] Select polygon-intersecting GLO-90 tiles and verify public availability.
2. [x] Download verified tiles in resumable six-tile batches.
3. [x] Validate TIFF headers and record checksums and attribution.
4. [x] Clip and mosaic the tiles to the national administrative boundary.
5. [ ] Reproject to the selected Minecraft world projection and scale.
6. [ ] Generate region-sized heightmaps and terrain chunks.
7. [ ] Export a Java Edition test world, then plan Bedrock conversion.

GLO-90 is the baseline. Higher-resolution GLO-30 tiles may be substituted only
where the official public index confirms availability. Copernicus DEM is a
surface model, not guaranteed bare-earth terrain; preserve its attribution.
