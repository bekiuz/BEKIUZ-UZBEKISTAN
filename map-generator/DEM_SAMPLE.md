# DEM sample download

The terrain pipeline first downloads only one small validation tile around Tashkent.
This checks that the official tile index, generated URL, and actual COG object agree
before any larger regional download is attempted.

From the repository root:

```bash
python map-generator/plan_dem_tiles.py
python map-generator/verify_dem_tiles.py
python map-generator/download_dem_sample.py
```

The sample defaults to latitude 41.3, longitude 69.2 (Tashkent area), and uses GLO-90.
It downloads one verified Cloud Optimized GeoTIFF into
`map-data/raw/dem-samples/`, then writes a metadata sidecar with source URL,
download time, byte size, SHA-256 checksum, and attribution.

The raster is intentionally excluded from Git. GitHub Actions uploads it as a
short-lived artifact for inspection. This is only a sample download, not the full
country mosaic and not yet a Minecraft world.

Copernicus DEM is a digital surface model: it can include vegetation and buildings
in addition to terrain. Preserve the attribution in distributed project materials.
