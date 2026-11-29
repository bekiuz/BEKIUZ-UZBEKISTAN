#!/usr/bin/env python3
"""Download and extract Uzbekistan OpenStreetMap features with Osmium Tool.

Source data is the Geofabrik Uzbekistan country extract. Raw PBF and generated
GeoJSON are intentionally kept out of Git and should be published as workflow
artifacts or project releases with the required OSM attribution.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SOURCE_URL = "https://download.geofabrik.de/asia/uzbekistan-latest.osm.pbf"
CHECKSUM_URL = SOURCE_URL + ".md5"
USER_AGENT = "BEKIUZ-UZBEKISTAN-map-generator/0.1 (https://github.com/bekiuz/BEKIUZ-UZBEKISTAN)"
DEFAULT_DIR = Path("map-data/raw/osm")
DEFAULT_OUTPUT = Path("map-data/processed/osm/uzbekistan-features.geojson")
FILTERS = (
    "nwr/shop",
    "nwr/amenity",
    "nwr/tourism",
    "nwr/leisure",
    "nwr/historic",
    "nwr/highway",
    "nwr/building",
    "nwr/public_transport",
    "nwr/railway",
    "nwr/waterway",
    "nwr/aeroway",
    "nwr/place",
    "nwr/natural",
    "nwr/landuse",
)


def download(url: str, destination: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(request, timeout=90) as response, destination.open("wb") as output:
        shutil.copyfileobj(response, output)


def md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_md5(text: str) -> str:
    token = text.strip().split()[0].lower()
    if len(token) != 32 or any(char not in "0123456789abcdef" for char in token):
        raise ValueError("Geofabrik returned an invalid MD5 checksum file.")
    return token


def run_osmium(pbf: Path, output: Path, osmium: str = "osmium") -> None:
    filtered = pbf.with_name(pbf.stem + "-features.osm.pbf")
    command_filter = [osmium, "tags-filter", str(pbf), *FILTERS, "-o", str(filtered), "--overwrite"]
    subprocess.run(command_filter, check=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    command_export = [osmium, "export", str(filtered), "-o", str(output), "--overwrite"]
    subprocess.run(command_export, check=True)
    filtered.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--osmium", default="osmium")
    parser.add_argument("--skip-download", action="store_true")
    args = parser.parse_args()

    pbf = args.raw_dir / "uzbekistan-latest.osm.pbf"
    checksum_path = args.raw_dir / "uzbekistan-latest.osm.pbf.md5"
    try:
        if not args.skip_download:
            print(f"Downloading Uzbekistan OSM extract: {SOURCE_URL}")
            download(SOURCE_URL, pbf)
            download(CHECKSUM_URL, checksum_path)
            expected = expected_md5(checksum_path.read_text(encoding="utf-8"))
            actual = md5_file(pbf)
            if actual != expected:
                raise ValueError(f"OSM PBF checksum mismatch: expected {expected}, got {actual}")
            print(f"Verified source checksum: {actual}")
        elif not pbf.is_file():
            raise FileNotFoundError(f"OSM PBF not found: {pbf}")

        if shutil.which(args.osmium) is None:
            raise RuntimeError("Osmium Tool is required. Install it with: sudo apt-get install osmium-tool")
        run_osmium(pbf, args.output, args.osmium)

        try:
            data = json.loads(args.output.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Osmium output is not valid GeoJSON: {exc}") from exc
        if data.get("type") != "FeatureCollection" or not isinstance(data.get("features"), list):
            raise ValueError("Osmium output must be a GeoJSON FeatureCollection.")
        metadata = {
            "dataset": "OpenStreetMap Uzbekistan extract",
            "provider": "Geofabrik",
            "source_url": SOURCE_URL,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_md5": md5_file(pbf),
            "feature_count": len(data["features"]),
            "filters": list(FILTERS),
            "format": "GeoJSON",
            "coordinate_system": "EPSG:4326",
            "license": "Open Database License (ODbL)",
            "attribution": "© OpenStreetMap contributors",
            "attribution_url": "https://www.openstreetmap.org/copyright",
            "note": "Feature coverage depends on OpenStreetMap mapping completeness; absence of a feature does not prove that a real-world object does not exist.",
        }
        sidecar = args.output.with_suffix(".metadata.json")
        sidecar.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Exported {metadata['feature_count']} features to {args.output}")
        print(f"Metadata: {sidecar}")
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
