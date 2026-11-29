# Architecture

## Goals

- Reconstruct Uzbekistan from real geographic datasets.
- Keep data acquisition, processing, and Minecraft integration separate.
- Support more than one Minecraft edition without coupling the source data to one mod loader.
- Make every generated output reproducible from documented inputs and configuration.

## Pipeline

```text
Official / open geographic sources
            |
            v
     map-data/source
            |
            v
  validation + normalization
            |
            v
 map-generator intermediate data
            |
       +----+----+
       |         |
       v         v
 Java world   Bedrock export
 generation   (future)
       |
       v
 in-game validation
```

## Repository boundaries

### Geographic source data

Store small, legally redistributable reference files in `map-data/`. Large rasters and extracts should remain outside Git or use an approved external storage/LFS strategy. Never mix raw source files with generated output.

### Map generator

The generator will eventually handle:

1. Dataset validation and metadata.
2. Reprojection into a documented metric coordinate system.
3. Elevation sampling and vertical scaling.
4. Raster-to-chunk conversion.
5. Roads, rivers, coastlines, and settlement placement.
6. Export manifests and source attribution.

The first utility only inspects GeoJSON. Terrain generation is intentionally not implemented until projection, scale, elevation source, and target Minecraft version are chosen.

### Minecraft integration

The Java mod will consume generated assets or data using a stable intermediate format. Keep the geographic pipeline independent from Fabric-specific code. The exact Minecraft/Fabric versions will be pinned in the mod module when the initial development target is verified.

### Bedrock

Bedrock support is a separate export target, not a promise that Java mod code will run on mobile. Shared terrain and structure data should be converted into Bedrock-compatible formats.

## Geographic scope

- Republic of Karakalpakstan
- Andijan, Bukhara, Fergana, Jizzakh, Kashkadarya, Khorezm, Namangan, Navoiy, Samarkand, Surkhandarya, Syrdarya, and Tashkent regions
- Tashkent city

Administrative boundaries and naming must follow a cited source dataset and its publication date.

## Scale and projection

Do not assume one Minecraft block equals one real-world metre. A full-country 1:1 map would be extremely large. Before world generation, decide:

- geographic projection / CRS,
- horizontal scale (metres per block),
- vertical exaggeration,
- world origin and coordinate transform,
- chunk and region tiling strategy.

The chosen values must be stored in a versioned configuration file and documented.

## Performance

- Process data by tiles rather than loading the entire country into memory.
- Generate only requested regions.
- Cache intermediate elevation and vector tiles.
- Keep source and generated data out of the mod runtime where possible.
- Test on modest hardware before increasing view distance or structure density.
