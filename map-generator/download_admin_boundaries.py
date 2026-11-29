#!/usr/bin/env python3
"""Download Uzbekistan ADM1 GeoJSON and its source metadata from geoBoundaries."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

API_URL = "https://www.geoboundaries.org/api/current/gbOpen/UZB/ADM1/"
EXPECTED_FEATURES = 14
DEFAULT_OUTPUT = Path("map-data/raw/uzbekistan-adm1.geojson")


def get_json(url: str) -> dict:
    request = Request(url, headers={"User-Agent": "BEKIUZ-UZBEKISTAN/0.1 (geographic data preparation)"})
    with urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT
    if len(sys.argv) > 2:
        print(
            "Usage: python map-generator/download_admin_boundaries.py [output.geojson]",
            file=sys.stderr,
        )
        return 2

    try:
        metadata = get_json(API_URL)
        download_url = metadata.get("gjDownloadURL")
        if not download_url:
            raise ValueError("geoBoundaries API response has no gjDownloadURL.")

        geojson = get_json(download_url)
        if geojson.get("type") != "FeatureCollection":
            raise ValueError("Downloaded file is not a GeoJSON FeatureCollection.")

        features = geojson.get("features")
        if not isinstance(features, list) or len(features) != EXPECTED_FEATURES:
            count = len(features) if isinstance(features, list) else "invalid"
            raise ValueError(f"Expected {EXPECTED_FEATURES} features; received {count}.")

        for index, feature in enumerate(features):
            geometry = feature.get("geometry") if isinstance(feature, dict) else None
            if not isinstance(geometry, dict) or geometry.get("type") not in {"Polygon", "MultiPolygon"}:
                raise ValueError(f"Feature {index} is missing polygon geometry.")

        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(geojson, ensure_ascii=False), encoding="utf-8")
        metadata_path = output.with_suffix(".metadata.json")
        metadata_path.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        print(f"Saved {len(features)} ADM1 features to: {output}")
        print(f"Saved source metadata to: {metadata_path}")
        print(f"Dataset year: {metadata.get('boundaryYearRepresented', 'not provided')}")
        print(f"License: {metadata.get('boundaryLicense', 'not provided')}")
        print(f"Source: {metadata.get('boundarySource', 'not provided')}")
        print("Next: python map-generator/validate_admin_boundaries.py " + str(output))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
