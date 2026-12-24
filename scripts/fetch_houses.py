#!/usr/bin/env python3
"""Шаг 5а-1: выгрузка из OSM геометрии районов и домов с адресами (для черновика правил по домам).

Выход:
  data/raw/district_polygons.json — 6 районов (relation, out geom)
  data/raw/osm_houses.json        — объекты с addr:street + addr:housenumber (bbox города)

Запуск: python3 scripts/fetch_houses.py
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

OVERPASS = "https://overpass-api.de/api/interpreter"
UA = "pozharnye-vyezdy-recon/0.1 (student project)"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

DISTRICT_RELATIONS = [2689194, 2689254, 2689182, 2689224, 2689255, 2689228]
BBOX = "53.60,86.90,53.79,87.25"


def overpass(query: str) -> dict:
    data = urllib.parse.urlencode({"data": query}).encode()
    for attempt in (1, 2, 3, 4):
        try:
            req = urllib.request.Request(OVERPASS, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=240) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"  попытка {attempt}: {e}", file=sys.stderr)
            time.sleep(5)
    raise RuntimeError("Overpass не ответил")


def main() -> int:
    ids = ",".join(str(x) for x in DISTRICT_RELATIONS)
    els = overpass(f"[out:json][timeout:120];relation(id:{ids});out geom;")["elements"]
    (RAW / "district_polygons.json").write_text(json.dumps(els, ensure_ascii=False), encoding="utf-8")
    print(f"district_polygons: {len(els)} районов, {(RAW / 'district_polygons.json').stat().st_size // 1024} КБ")

    els = overpass(f'[out:json][timeout:240];nwr["addr:street"]["addr:housenumber"]({BBOX});out tags center;')["elements"]
    (RAW / "osm_houses.json").write_text(json.dumps(els, ensure_ascii=False), encoding="utf-8")
    print(f"osm_houses: {len(els)} объектов, {(RAW / 'osm_houses.json').stat().st_size // 1024} КБ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
