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

The default batch is six 1° tiles. The first CI run downloads batch 1 and stores
it as a GitHub Actions artifact. Raw GeoTIFF files are not committed to Git.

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

1. Download all available GLO-90 tiles in bounded batches.
2. Validate tile CRS, dimensions, bounds, nodata, and checksums.
3. Clip and mosaic tiles to the national administrative boundary.
4. Reproject to the selected Minecraft world projection and scale.
5. Generate region-sized heightmaps and terrain chunks.
6. Export a Java Edition test world, then plan Bedrock conversion.

GLO-90 is the baseline. Higher-resolution GLO-30 tiles may be substituted only
where the official public index confirms availability. Copernicus DEM is a
surface model, not guaranteed bare-earth terrain; preserve its attribution.
