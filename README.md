# 🇺🇿 BEKIUZ UZBEKISTAN

A geographically grounded Minecraft project recreating Uzbekistan: its regions, terrain, cities, roads, rivers, landmarks, nature, and gameplay.

> **Project status:** Foundation / early development. This repository currently contains architecture and data-preparation tooling; it does not yet ship a playable Minecraft mod or a complete Uzbekistan map.

## Vision

Build a large, explorable Uzbekistan experience with a shared geographic data pipeline for:

- **Minecraft Java Edition** — primary development target.
- **Minecraft Bedrock Edition** — planned follow-up using exported, compatible world/add-on assets.

The map scope includes the Republic of Karakalpakstan, all 12 regions, and Tashkent city.

## Architecture

| Component | Responsibility |
| --- | --- |
| `minecraft-mod/` | Java Edition mod and in-game integration |
| `map-data/` | Source geographic datasets and attribution |
| `map-generator/` | Convert geographic data into game-ready terrain and features |
| `assets/` | Textures, models, sounds, and structures |
| `bedrock-addon/` | Future Bedrock export and add-on |
| `docs/` | Design, data policy, coordinate and scale decisions |

## Geographic data principles

1. Preserve source attribution and each dataset's license.
2. Keep source data separate from generated files.
3. Record source, date, coordinate reference system, and processing steps.
4. Use real elevation data for terrain; do not invent elevation values.
5. Treat map scale and playable-area boundaries as explicit configuration.
6. Do not commit large raw geographic datasets or copyrighted game assets without permission.

Potential sources include OpenStreetMap for mapped features and Copernicus DEM for elevation. Check the relevant license and attribution requirements before redistributing derived datasets. See [DATA_SOURCES.md](docs/DATA_SOURCES.md).

## Getting started

The geographic pipeline validates all 14 administrative boundaries, plans and downloads verified Copernicus GLO-90 tiles, and mosaics them into a national DEM. A separate workflow converts the mosaic into a shared-grid Minecraft terrain tile set. Large datasets are published as temporary GitHub Actions artifacts. See [map-generator/FULL_COUNTRY_DEM.md](map-generator/FULL_COUNTRY_DEM.md) and [map-generator/MINECRAFT_HEIGHTMAPS.md](map-generator/MINECRAFT_HEIGHTMAPS.md).

The repository now includes repeatable workflows for administrative boundaries, Copernicus DEM terrain inputs, OpenStreetMap features, projected terrain heightmaps, and tile-local OSM placement. The OSM import now also requests airport/aeroway, settlement/place, natural-feature, and land-use tags so runways, terminals, towns, mountain-pass tags, and other mapped landmarks can be included. A Java OSM datapack exporter and a Toshkent pilot workflow have been added; the pilot is not yet validated in-game. Large datasets remain temporary GitHub Actions artifacts. A first terrain-only Java datapack prototype is available from [the prototype workflow run](https://github.com/bekiuz/BEKIUZ-UZBEKISTAN/actions/runs/46282561434). To test it, unzip the artifact, copy the datapack folder into a Java world save's `datapacks/` directory, run `/reload`, then `/function bekiuz:build`. Use a backed-up test world. This is not yet a complete Toshkent build or the full Uzbekistan world.

## Development roadmap

- [x] Repository foundation and architecture
- [x] Geographic data policy and source register
- [x] First GeoJSON inspection utility
- [x] Select a documented map projection and world scale
- [x] Acquire and validate Uzbekistan boundary data
- [x] Build a reproducible Copernicus DEM tile plan from national boundaries
- [x] Verify Copernicus DEM tile availability and download one Tashkent-area sample tile
- [x] Generate the first 16-bit heightmap from the Tashkent-area DEM sample
- [x] Download and mosaic all required GLO-90 elevation tiles into a national DEM
- [x] Generate and validate projected 16-bit terrain heightmap tiles for Minecraft
- [x] Export and validate a one-tile Minecraft Java Edition terrain datapack prototype
- [ ] Convert terrain heightmaps into Java Edition chunks and a playable test world
- [ ] Create the first playable test region
- [ ] Convert mapped OSM roads, buildings, shops, waterways, airports, settlements, and mountain passes into validated tile-local placement manifests
- [ ] Validate the Toshkent Java pilot with roads, buildings, airports, shops, and landmarks in-game
- [ ] Expand the same Minecraft placement pipeline to all regions, cities, and villages
- [ ] Add wildlife, NPCs, items, and AI gameplay systems
- [ ] Plan Bedrock compatibility and release packaging

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Keep changes modular, documented, and reproducible.

## License

The project code is initially licensed under the MIT License. Geographic datasets and third-party assets retain their own licenses; see [DATA_SOURCES.md](docs/DATA_SOURCES.md).
