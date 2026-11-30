#!/usr/bin/env python3
"""Project OSM objects into tile-local Minecraft coordinates matching terrain heightmaps."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import box, shape, mapping
from shapely.ops import transform as transform_geometry
from shapely.prepared import prep
from shapely.strtree import STRtree

CATEGORY_KEYS = ("shop", "amenity", "aeroway", "building", "highway", "tourism", "leisure", "historic", "public_transport", "railway", "waterway", "place", "natural", "landuse")


def category(tags: dict) -> str:
    if str(tags.get("mountain_pass", "")).lower() in ("yes", "true", "1"):
        return "mountain_pass"
    for key in CATEGORY_KEYS:
        if tags.get(key) not in (None, "", "no"):
            return key
    return "other"


def minecraft_style(tags: dict, kind: str) -> dict:
    """Suggest deterministic vanilla block styles for the later Java world exporter."""
    value = str(tags.get(kind) or "")
    if kind == "highway":
        road = {
            "motorway": ("minecraft:gray_concrete", 6),
            "trunk": ("minecraft:gray_concrete", 5),
            "primary": ("minecraft:gray_concrete", 4),
            "secondary": ("minecraft:gray_concrete", 3),
            "tertiary": ("minecraft:gray_concrete", 3),
            "residential": ("minecraft:gray_concrete", 2),
            "service": ("minecraft:gravel", 2),
            "track": ("minecraft:gravel", 2),
            "footway": ("minecraft:stone_bricks", 1),
            "path": ("minecraft:dirt_path", 1),
            "pedestrian": ("minecraft:stone_bricks", 2),
        }
        block, width = road.get(value, ("minecraft:gravel", 2))
        return {"surface_block": block, "width_blocks": width, "render_as": "road"}
    if kind == "building":
        return {"surface_block": "minecraft:stone_bricks", "wall_block": "minecraft:bricks",
                "roof_block": "minecraft:brick_slab", "height_blocks": 6,
                "render_as": "building_footprint"}
    if kind == "aeroway":
        if value in ("runway", "taxiway", "apron"):
            return {"surface_block": "minecraft:gray_concrete", "width_blocks": 8 if value == "runway" else 3, "render_as": "road"}
        return {"marker_block": "minecraft:iron_block", "render_as": "poi"}
    if kind == "mountain_pass":
        return {"marker_block": "minecraft:lodestone", "render_as": "poi", "landmark": "mountain_pass"}
    if kind == "place":
        return {"marker_block": "minecraft:oak_sign", "render_as": "poi", "landmark": value}
    if kind == "natural":
        if value in ("water", "wetland"):
            return {"surface_block": "minecraft:water", "render_as": "water"}
        return {"marker_block": "minecraft:moss_block", "render_as": "poi"}
    if kind == "landuse":
        block = "minecraft:gray_concrete" if value in ("industrial", "commercial", "retail") else "minecraft:grass_block"
        return {"surface_block": block, "render_as": "area"}
    if kind == "waterway":
        return {"surface_block": "minecraft:water", "render_as": "water"}
    if kind == "railway":
        return {"surface_block": "minecraft:rail", "render_as": "railway"}
    if kind == "shop":
        return {"marker_block": "minecraft:barrel", "render_as": "poi"}
    if kind == "amenity":
        marker = "minecraft:bookshelf" if value in ("school", "college", "university", "library") else "minecraft:lodestone"
        return {"marker_block": marker, "render_as": "poi"}
    if kind == "tourism":
        return {"marker_block": "minecraft:bell", "render_as": "poi"}
    if kind == "historic":
        return {"marker_block": "minecraft:chiseled_stone_bricks", "render_as": "poi"}
    if kind == "leisure":
        return {"surface_block": "minecraft:grass_block", "render_as": "area"}
    if kind == "public_transport":
        return {"marker_block": "minecraft:oak_sign", "render_as": "poi"}
    return {"marker_block": "minecraft:stone", "render_as": "poi"}


def safe_name(value: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", value.lower()).strip("-") or "tile"


def coordinates(value):
    if isinstance(value, list) and len(value) >= 2 and isinstance(value[0], (int, float)) and isinstance(value[1], (int, float)):
        yield float(value[0]), float(value[1])
    elif isinstance(value, list):
        for child in value:
            yield from coordinates(child)


def load_regions(boundaries: dict) -> list[dict]:
    config_path = Path(__file__).resolve().parents[1] / "config" / "world.json"
    world_config = json.loads(config_path.read_text(encoding="utf-8"))
    world_crs = world_config["terrain"]["world_projection"]["proj4"]
    transformer = Transformer.from_crs("EPSG:4326", world_crs, always_xy=True)
    regions = []
    for index, feature in enumerate(boundaries.get("features", []), 1):
        geometry = feature.get("geometry")
        if not geometry:
            continue
        props = feature.get("properties") or {}
        coords = list(coordinates(geometry.get("coordinates", [])))
        if not coords:
            continue
        # Every region and OSM feature uses the same national CRS for a continuous world grid.
        projected_region = transform_geometry(transformer.transform, shape(geometry))
        regions.append({
            "name": str(props.get("shapeName") or f"region-{index}"),
            "code": str(props.get("shapeISO") or f"UZ-{index:02d}"),
            "geometry": projected_region,
            "transformer": transformer,
            "crs": world_crs,
        })
    return regions


def block_geometry(geom, left: float, top: float, scale: float):
    def convert(x, y, z=None):
        bx, bz = (x - left) / scale, (top - y) / scale
        return (bx, bz) if z is None else (bx, bz, z)
    return transform_geometry(convert, geom)


def convert(osm_path: Path, boundary_path: Path, tile_index_path: Path, output_dir: Path) -> dict:
    osm = json.loads(osm_path.read_text(encoding="utf-8"))
    boundaries = json.loads(boundary_path.read_text(encoding="utf-8"))
    index = json.loads(tile_index_path.read_text(encoding="utf-8"))
    if osm.get("type") != "FeatureCollection":
        raise ValueError("OSM input must be a GeoJSON FeatureCollection.")
    regions, tiles = load_regions(boundaries), index.get("tiles", [])
    if not regions or not tiles:
        raise ValueError("Administrative regions and heightmap tiles are required.")

    # Index every terrain tile once across the whole country. The previous implementation
    # queried 14 separate region trees for every OSM feature, which made the national
    # conversion unnecessarily expensive.
    region_by_code = {region["code"]: region for region in regions}
    prepared_regions = {code: prep(region["geometry"]) for code, region in region_by_code.items()}
    tile_geometries = [
        box(tile["bounds_m"]["west"], tile["bounds_m"]["south"],
            tile["bounds_m"]["east"], tile["bounds_m"]["north"])
        for tile in tiles
    ]
    tile_tree = STRtree(tile_geometries)
    tile_features = defaultdict(list)
    processed = 0
    mapped = 0
    transformer = regions[0]["transformer"]

    for feature in osm.get("features", []):
        processed += 1
        if not feature.get("geometry"):
            continue
        try:
            geom_wgs = shape(feature["geometry"])
        except Exception:
            continue
        if geom_wgs.is_empty:
            continue
        props = feature.get("properties") or {}
        tags = {str(k): v for k, v in props.items() if v is not None}
        osm_type = str(props.get("osm_type") or props.get("type") or "feature")
        osm_id = str(props.get("osm_id") or props.get("id") or feature.get("id") or "")
        stable_id = f"{osm_type}/{osm_id}" if osm_id else "feature/" + hashlib.sha256(json.dumps({"geometry": feature["geometry"], "tags": tags}, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
        kind = category(tags)

        try:
            projected = transform_geometry(transformer.transform, geom_wgs)
        except Exception:
            continue

        # Query the national tile index once, then clip only against the tile's own ADM1.
        for candidate_index in tile_tree.query(projected):
            tile_index = int(candidate_index)
            tile = tiles[tile_index]
            region = region_by_code.get(tile["region_code"])
            if region is None or not prepared_regions[tile["region_code"]].intersects(projected):
                continue
            bounds = tile["bounds_m"]
            clipped = projected.intersection(tile_geometries[tile_index]).intersection(region["geometry"])
            if clipped.is_empty:
                continue
            local = block_geometry(clipped, bounds["west"], bounds["north"], float(tile["meters_per_block"]))
            tile_features[tile["file"]].append({
                "id": stable_id,
                "category": kind,
                "name": str(tags.get("name") or ""),
                "tags": tags,
                "minecraft": minecraft_style(tags, kind),
                "geometry_type": local.geom_type,
                "coordinates": mapping(local).get("coordinates"),
                "heightmap_tile": tile["file"],
                "region_code": region["code"],
            })
            mapped += 1

        if processed % 50000 == 0:
            print(f"OSM progress: processed={processed:,}, tile_feature_placements={mapped:,}", flush=True)

    print(f"OSM conversion complete: processed={processed:,}, tile_feature_placements={mapped:,}", flush=True)

    output_dir.mkdir(parents=True, exist_ok=True)
    tile_files = []
    for tile in tiles:
        stem = tile["file"].removesuffix("-heightmap.png")
        target = output_dir / f"{safe_name(stem)}-objects.json"
        records = tile_features.get(tile["file"], [])
        payload = {
            "schema_version": 1,
            "project": "BEKIUZ UZBEKISTAN",
            "tile": tile["file"],
            "region": tile["region"],
            "region_code": tile["region_code"],
            "coordinate_units": "tile-local Minecraft blocks (x/z)",
            "meters_per_block": tile["meters_per_block"],
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "source": "OpenStreetMap contributors via Geofabrik",
            "license": "ODbL",
            "attribution": "© OpenStreetMap contributors",
            "features": records,
        }
        target.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        tile_files.append({"file": target.name, "heightmap_tile": tile["file"], "feature_count": len(records)})
    summary = {
        "schema_version": 1,
        "source": "OpenStreetMap contributors via Geofabrik",
        "license": "ODbL",
        "attribution": "© OpenStreetMap contributors",
        "tile_count": len(tile_files),
        "feature_count": sum(item["feature_count"] for item in tile_files),
        "tiles": tile_files,
    }
    (output_dir / "objects-index.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--osm", type=Path, default=Path("map-data/processed/osm/uzbekistan-features.geojson"))
    parser.add_argument("--boundary", type=Path, default=Path("map-data/raw/uzbekistan-adm1.geojson"))
    parser.add_argument("--tile-index", type=Path, default=Path("map-data/processed/minecraft-heightmaps/tile-index.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("map-data/processed/minecraft-objects"))
    args = parser.parse_args()
    try:
        result = convert(args.osm, args.boundary, args.tile_index, args.output_dir)
        print(f"Mapped {result['feature_count']} OSM features into {result['tile_count']} heightmap tiles.")
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
