# Java regional prototype

The regional export workflow creates one connected 512×512-block sample tile for each of Uzbekistan's 14 ADM1 regions. The tiles share the same national coordinate grid.

## Compatibility

- Minecraft Java Edition 1.21.2 (datapack format 48)
- Horizontal scale: 30 metres per block
- Each tile covers approximately 15.36 × 15.36 km
- Terrain source: Copernicus DEM GLO-90
- Mapped features: © OpenStreetMap contributors, ODbL

## Build and install

1. Open the repository's **Actions** tab.
2. Open **Build all-region Java datapack** and download the latest successful `bekiuz-uzbekistan-all-region-java-prototype` artifact.
3. Extract the ZIP. The extracted folder must contain `pack.mcmeta`, `data/`, and `REGIONS_BUILD_REPORT.json`.
4. Copy that folder into the `datapacks` directory of a new Java test world.
5. Open the test world and run `/reload`.
6. To build every regional sample, run `/function bekiuz:build`.

For a smaller first test, open `REGIONS_BUILD_REPORT.json`, take one tile's filename from `terrain_tiles[].heightmap`, remove the `-heightmap.png` suffix, then run:

- `/function bekiuz:tiles/<tile-stem>`
- `/function bekiuz:osm/<tile-stem>`

Back up the test world before running generated functions. Large builds can take time and may hit Minecraft's command-chain limit.

## Uzbek regional house styles

The Java exporter now assigns different vernacular material palettes by administrative region instead of using one generic brick house everywhere:

- Karakalpakstan: packed-earth/adobe walls and sandstone roofs
- Khorezm: mud-brick walls with red roofs and turquoise parapet accents
- Bukhara: fired-brick walls, pale sandstone roofs and blue accents
- Samarkand: brick walls, cut-sandstone roofs and blue accents
- Fergana, Namangan and Andijan: three separate courtyard-house palettes
- Tashkent city: more urban stone-brick and smooth-stone palette; Tashkent Region uses a separate mahalla palette
- Navoi, Jizzakh, Syrdarya, Kashkadarya and Surkhandarya: five separate desert, riverland and southern adobe palettes

Mapped building levels and building types influence the generated height. Polygon holes are preserved as open courtyards when the source mapping includes them. The style choice is deterministic, so the same building keeps its palette between builds.

**Important scale limit:** the national terrain currently uses 30 metres per block. That is too coarse for doors, windows, detailed ayvons and small courtyards. The regional palettes improve the broad look, but convincing Uzbek house models need a separate finer building-detail layer (or a higher-resolution urban world scale). The project must not claim detailed house geometry until that layer is implemented and tested in Minecraft.

## Scope and limitations

This artifact is a regional proof-of-pipeline, not a complete Uzbekistan world. It currently places one representative connected tile per region (14 tiles total), not every terrain tile. Buildings are simplified footprints, mapped objects only are present, and the 30 m/block scale makes small structures coarse. The next stage is to expand tile coverage and move the full-country build toward a chunk/world-generation mod instead of one enormous command datapack.

The generated report records region coverage, OSM feature counts, and source attribution.

## 14 regional Uzbek house models

The regional datapack also includes 14 optional, locally scaled courtyard-house templates, one for each administrative region. They include an entrance gate, doors, glazed windows, an ayvon with columns, a flat roof with a parapet, and an open central courtyard with a small water feature. Their wall, roof, accent and glazing palettes differ by region.

To inspect them in Java Edition, stand on a flat open area and run:

`/function bekiuz:houses/gallery`

The gallery is separate from the national terrain build and is not automatically placed over OSM building footprints. The national map is still 30 metres per block, so connecting full-size house models to each real building requires a later high-resolution settlement layer.


## Zoomed settlement detail previews

The regional build also creates an optional local-scale settlement preview for each region with mapped buildings. It selects the densest available 64×64-block neighbourhood from that region's OSM tile manifests and redraws the mapped roads, water and building footprints at 3 metres per Minecraft block. This is a separate zoomed preview, not an enlargement of the full national terrain.

After installing the regional datapack, run:

`/function bekiuz:settlements/build`

The generated report is `SETTLEMENT_DETAIL_REPORT.json`. It lists which regions had enough mapped building data, the selected source tile and feature counts. The preview uses a flat display base and simplified brick/sandstone shells; it does not yet reproduce detailed terrain, individual doors/windows, or every real building. OSM coverage varies by location, so a missing building in the preview does not mean it does not exist in real life.
