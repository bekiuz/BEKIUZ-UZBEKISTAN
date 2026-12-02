#!/usr/bin/env python3
"""Export zoomed 3 m/block settlement previews from national OSM tile manifests.

The national map remains 30 m/block. This optional layer crops the densest mapped
64x64-block neighbourhood from each region's best available tile and redraws it
at 3 m/block. It is a local-scale OSM preview, not a surveyed or complete city.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

NAMESPACE = "bekiuz"
BASE_Y = 64


def walk_points(value):
    if isinstance(value, (list, tuple)) and len(value) >= 2 and isinstance(value[0], (int, float)) and isinstance(value[1], (int, float)):
        yield float(value[0]), float(value[1])
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from walk_points(child)


def geometry_centres(feature):
    points = list(walk_points(feature.get("coordinates") or []))
    if not points:
        return []
    xs, zs = zip(*points)
    return [((min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2)]


def choose_window(features, window_blocks=64):
    """Pick the square containing the most building centres; deterministic ties."""
    buildings = [f for f in features if f.get("category") == "building" or (f.get("tags") or {}).get("building")]
    centres = [p for f in buildings for p in geometry_centres(f)]
    if not centres:
        return None
    half = window_blocks / 2
    best = None
    for cx, cz in centres:
        left, top = cx - half, cz - half
        count = sum(left <= x < left + window_blocks and top <= z < top + window_blocks for x, z in centres)
        candidate = (count, -round(cz, 4), -round(cx, 4), left, top)
        if best is None or candidate[:3] > best[:3]:
            best = candidate
    return float(best[3]), float(best[4]), int(best[0])


def _draw_geom(draw, geom_type, coords, *, fill=1, outline=None, width=1, scale=10, left=0, top=0):
    def px(point):
        return (int(round((point[0] - left) * scale)), int(round((point[1] - top) * scale)))
    if geom_type == "Point":
        pts = list(walk_points(coords))
        if pts:
            x, z = px(pts[0])
            draw.ellipse((x, z, x + max(1, width), z + max(1, width)), fill=fill)
    elif geom_type == "LineString":
        pts = [px(p) for p in walk_points(coords)]
        if len(pts) >= 2:
            draw.line(pts, fill=fill, width=max(1, width), joint="curve")
    elif geom_type == "MultiLineString":
        for line in coords:
            _draw_geom(draw, "LineString", line, fill=fill, outline=outline, width=width, scale=scale, left=left, top=top)
    elif geom_type == "Polygon":
        if coords:
            outer = [px(p) for p in walk_points(coords[0])]
            if len(outer) >= 3:
                draw.polygon(outer, fill=fill, outline=outline)
            for ring in coords[1:]:
                hole = [px(p) for p in walk_points(ring)]
                if len(hole) >= 3:
                    draw.polygon(hole, fill=0, outline=0)
    elif geom_type == "MultiPolygon":
        for polygon in coords:
            _draw_geom(draw, "Polygon", polygon, fill=fill, outline=outline, width=width, scale=scale, left=left, top=top)


def _runs(mask):
    for z in range(mask.shape[0]):
        x = 0
        while x < mask.shape[1]:
            if not mask[z, x]:
                x += 1
                continue
            end = x + 1
            while end < mask.shape[1] and mask[z, end]:
                end += 1
            yield z, x, end - 1
            x = end


def _safe(value):
    return re.sub(r"[^a-z0-9_-]+", "-", str(value).lower()).strip("-") or "settlement"


def render_manifest(manifest_path: Path, output_dir: Path, window_blocks=64, detail_scale=10):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    features = manifest.get("features", [])
    window = choose_window(features, window_blocks)
    if window is None:
        return None
    left, top, building_count = window
    size = window_blocks * detail_scale
    road = Image.new("1", (size, size), 0)
    water = Image.new("1", (size, size), 0)
    buildings = Image.new("1", (size, size), 0)
    roofs = Image.new("1", (size, size), 0)
    counts = {"buildings": 0, "roads": 0, "water": 0}
    for feature in features:
        kind = feature.get("category")
        tags = feature.get("tags") or {}
        geom_type = feature.get("geometry_type", "")
        coords = feature.get("coordinates") or []
        points = list(walk_points(coords))
        if not points:
            continue
        xs, zs = zip(*points)
        if max(xs) < left or min(xs) > left + window_blocks or max(zs) < top or min(zs) > top + window_blocks:
            continue
        if kind == "building" or tags.get("building"):
            _draw_geom(ImageDraw.Draw(buildings), geom_type, coords, fill=0, outline=1, scale=detail_scale, left=left, top=top)
            _draw_geom(ImageDraw.Draw(roofs), geom_type, coords, fill=1, scale=detail_scale, left=left, top=top)
            counts["buildings"] += 1
        elif kind == "highway":
            _draw_geom(ImageDraw.Draw(road), geom_type, coords, fill=1, width=max(2, detail_scale // 2), scale=detail_scale, left=left, top=top)
            counts["roads"] += 1
        elif kind in ("waterway",) or (kind == "natural" and tags.get("natural") == "water"):
            _draw_geom(ImageDraw.Draw(water), geom_type, coords, fill=1, width=max(2, detail_scale // 2), scale=detail_scale, left=left, top=top)
            counts["water"] += 1

    commands = []
    for z, x1, x2 in _runs(np.asarray(road, dtype=bool)):
        commands.append(f"fill ~{x1} ~{BASE_Y+1} ~{z} ~{x2} ~{BASE_Y+1} ~{z} minecraft:gray_concrete")
    for z, x1, x2 in _runs(np.asarray(water, dtype=bool)):
        commands.append(f"fill ~{x1} ~{BASE_Y+1} ~{z} ~{x2} ~{BASE_Y+1} ~{z} minecraft:water")
    for z, x1, x2 in _runs(np.asarray(buildings, dtype=bool)):
        commands.append(f"fill ~{x1} ~{BASE_Y+1} ~{z} ~{x2} ~{BASE_Y+4} ~{z} minecraft:bricks")
    for z, x1, x2 in _runs(np.asarray(roofs, dtype=bool)):
        commands.append(f"fill ~{x1} ~{BASE_Y+5} ~{z} ~{x2} ~{BASE_Y+5} ~{z} minecraft:cut_sandstone")

    functions = output_dir / "data" / NAMESPACE / "functions" / "settlements"
    functions.mkdir(parents=True, exist_ok=True)
    stem = _safe(Path(manifest_path).stem.removesuffix("-objects"))
    part_calls = []
    max_commands = 7000
    for start in range(0, len(commands), max_commands):
        part = f"{stem}_{start // max_commands:03d}"
        (functions / f"{part}.mcfunction").write_text("\n".join(commands[start:start+max_commands]) + "\n", encoding="utf-8")
        part_calls.append(f"function {NAMESPACE}:settlements/{part}")
    (functions / f"{stem}.mcfunction").write_text("\n".join(part_calls) + ("\n" if part_calls else ""), encoding="utf-8")
    return {
        "source_manifest": manifest_path.name,
        "region": manifest.get("region"),
        "function": f"{NAMESPACE}:settlements/{stem}",
        "window_origin_tile_blocks": [round(left, 3), round(top, 3)],
        "window_blocks": window_blocks,
        "detail_scale_m_per_block": 30 / detail_scale,
        "minecraft_dimensions": [size, size],
        "selected_building_centres": building_count,
        "rendered_counts": counts,
        "commands": len(commands),
    }


def build(objects_dir: Path, output_dir: Path, window_blocks=64, detail_scale=10, max_per_region=1):
    index_path = objects_dir / "objects-index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    by_region = {}
    for item in index.get("tiles", []):
        path = objects_dir / item["file"]
        if not path.is_file():
            continue
        manifest = json.loads(path.read_text(encoding="utf-8"))
        region = str(manifest.get("region") or manifest.get("region_code") or "unknown")
        buildings = sum(1 for f in manifest.get("features", []) if f.get("category") == "building" or (f.get("tags") or {}).get("building"))
        if buildings:
            by_region.setdefault(region, []).append((buildings, path))
    output_dir.mkdir(parents=True, exist_ok=True)
    summaries = []
    for region, candidates in sorted(by_region.items()):
        for _, path in sorted(candidates, key=lambda item: (-item[0], item[1].name))[:max_per_region]:
            result = render_manifest(path, output_dir, window_blocks, detail_scale)
            if result:
                summaries.append(result)
    functions = output_dir / "data" / NAMESPACE / "functions"
    root = functions / "settlements"
    root.mkdir(parents=True, exist_ok=True)
    # Each preview uses local (~) coordinates, so place regions in a separated grid
    # instead of stacking every settlement on the player's current location.
    spacing = window_blocks * detail_scale + 32
    columns = 4
    placements = []
    build_calls = []
    for index, item in enumerate(summaries):
        offset_x = (index % columns) * spacing
        offset_z = (index // columns) * spacing
        item["placement_offset_blocks"] = [offset_x, offset_z]
        build_calls.append(
            f"execute positioned ~{offset_x} ~ ~{offset_z} run function {item['function']}"
        )
        placements.append({
            "region": item["region"],
            "function": item["function"],
            "offset_blocks": [offset_x, offset_z],
        })
    (root / "build.mcfunction").write_text("\n".join(build_calls) + ("\n" if build_calls else ""), encoding="utf-8")
    report = {
        "project": "BEKIUZ UZBEKISTAN",
        "kind": "optional_zoomed_settlement_previews",
        "region_count": len({item["region"] for item in summaries}),
        "settlement_count": len(summaries),
        "detail_scale_m_per_block": 30 / detail_scale,
        "window_blocks_at_national_scale": window_blocks,
        "note": "Local OSM geometry is enlarged from the 30 m/block national coordinate grid. This is a visual settlement preview, not a full terrain-accurate city or a complete building inventory.",
        "placement_layout": {"columns": 4, "spacing_blocks": spacing, "items": placements},
        "settlements": summaries,
    }
    (output_dir / "SETTLEMENT_DETAIL_REPORT.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objects-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--window-blocks", type=int, default=64)
    parser.add_argument("--detail-scale", type=int, default=10, help="10 means 3 m per detail block")
    parser.add_argument("--max-per-region", type=int, default=1)
    args = parser.parse_args()
    if min(args.window_blocks, args.detail_scale, args.max_per_region) < 1:
        parser.error("window, scale and max-per-region must be positive")
    result = build(args.objects_dir, args.output_dir, args.window_blocks, args.detail_scale, args.max_per_region)
    print(json.dumps({"settlements": result["settlement_count"], "regions": result["region_count"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
