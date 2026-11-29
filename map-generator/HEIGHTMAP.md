# First terrain heightmap

After the verified Tashkent-area Copernicus DEM sample is downloaded, create a compact
16-bit grayscale heightmap:

```bash
python -m pip install numpy rasterio pillow
python map-generator/build_heightmap.py
```

The default output is a 256 × 256 PNG under `map-data/processed/dem-samples/`,
plus a JSON sidecar containing the elevation range, average elevation, valid-pixel
percentage, bounds, CRS, and source checksum.

Pixel values map linearly from the recorded minimum to maximum elevation in metres.
The metadata sidecar is required to decode the image back into approximate elevations.
No-data pixels are encoded as zero. The output is a small terrain-data prototype,
not yet a Minecraft world or a full Uzbekistan map.
