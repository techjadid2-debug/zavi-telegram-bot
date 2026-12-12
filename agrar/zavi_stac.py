#!/usr/bin/env python3
"""Zavi: read-only Sentinel-2 L2A catalogue discovery (no API key)."""
import argparse
from datetime import date, datetime, timedelta, timezone
import json
import math
import sys
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CATALOGUES = {
    "main": "https://stac.dataspace.copernicus.eu/v1/search",
    "preview": "https://stac.opensearch.dataspace.copernicus.eu/v1/search",
}
COLLECTION = "sentinel-2-l2a"
QUVA_DEMO = (72.04, 40.51, 72.08, 40.55)


def search(bbox, start, end, limit=12, catalogue="main", opener=urlopen):
    """Return an ordered, bounded page of catalogue scenes, not field observations."""
    if len(bbox) != 4 or not all(math.isfinite(x) for x in bbox):
        raise ValueError("bbox to‘rtta chekli sondan iborat bo‘lishi kerak.")
    west, south, east, north = bbox
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("bbox tartibi: g‘arb janub sharq shimol.")
    if start > end or not 1 <= limit <= 50:
        raise ValueError("Sanalar tartibini va 1–50 oralig‘idagi limitni tekshiring.")
    params = urlencode({
        "collections": COLLECTION,
        "bbox": ",".join(str(x) for x in bbox),
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59.999Z",
        "sortby": "-datetime",
        "limit": limit,
    })
    req = Request(CATALOGUES[catalogue] + "?" + params,
                  headers={"Accept": "application/geo+json, application/json",
                           "User-Agent": "Zavi-STAC-Pilot/0.1"})
    with opener(req, timeout=25) as response:
        raw = response.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024:
        raise ValueError("Katalog javobi kutilganidan katta.")
    payload = json.loads(raw)
    if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection":
        raise ValueError("Katalog FeatureCollection qaytarmadi.")
    features = payload.get("features")
    if not isinstance(features, list):
        raise ValueError("Katalog javobida tasvirlar ro‘yxati yo‘q.")
    output = []
    for feature in features[:limit]:
        props = feature["properties"]
        item_id, stamp = feature["id"], props["datetime"]
        if (not isinstance(item_id, str) or not item_id or
                feature.get("collection") != COLLECTION or
                not isinstance(stamp, str)):
            raise ValueError("Tasvir identifikatori, to‘plami yoki sanasi noto‘g‘ri.")
        instant = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if not instant.tzinfo or not start <= instant.astimezone(timezone.utc).date() <= end:
            raise ValueError("Tasvir sanasi so‘ralgan oraliqda emas.")
        cloud = props.get("eo:cloud_cover")
        if type(cloud) not in (int, float) or not 0 <= cloud <= 100:
            cloud = None
        output.append((instant, {"id": item_id, "acquired_utc": stamp,
                                 "scene_cloud_percent": cloud}))
    output.sort(key=lambda scene: scene[0], reverse=True)
    return [scene for _, scene in output]


def main():
    parser = argparse.ArgumentParser(description="Sentinel‑2 L2A katalogidan tasvir qidirish")
    area = parser.add_mutually_exclusive_group(required=True)
    area.add_argument("--demo-quva", action="store_true", help="Quva hududi; haqiqiy dala chegarasi emas")
    area.add_argument("--bbox", type=float, nargs=4, metavar=("W", "S", "E", "N"))
    today = datetime.now(timezone.utc).date()
    parser.add_argument("--start", type=date.fromisoformat, default=today - timedelta(days=30))
    parser.add_argument("--end", type=date.fromisoformat, default=today)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--catalogue", choices=CATALOGUES, default="main")
    args = parser.parse_args()
    bbox = QUVA_DEMO if args.demo_quva else args.bbox
    try:
        scenes = search(bbox, args.start, args.end, args.limit, args.catalogue)
    except (URLError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Katalog qidiruvi bajarilmadi: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "source": CATALOGUES[args.catalogue], "collection": COLLECTION,
        "area_kind": "quva_demo_not_a_field" if args.demo_quva else "bounding_box",
        "bbox": bbox, "start_utc_date": str(args.start), "end_utc_date": str(args.end),
        "status": "scenes_found" if scenes else "no_scenes_found",
        "cloud_scope": "whole_scene_not_field", "scenes": scenes,
    }, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
