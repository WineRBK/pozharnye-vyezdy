#!/usr/bin/env python3
"""Этап 1в: собрать data/streets.json из выгрузки OSM (data/raw/osm_district_streets.json).

Вход:  data/raw/osm_district_streets.json (ключ — osm_area района, значение — список названий улиц)
       data/districts.json (район -> id, ПСЧ)
       data/kuybyshevsky_psc.json (если есть) — карта улиц Куйбышевского района: 3 или 8 ПСЧ
Выход: data/streets.json — записи {name, district, psc}, отсортированные по названию.

Запуск: python3 scripts/build_streets.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "osm_district_streets.json"
DISTRICTS = ROOT / "data" / "districts.json"
OUT = ROOT / "data" / "streets.json"
KUYB_SPLIT = ROOT / "data" / "kuybyshevsky_psc.json"
VERSION = "2026-12-24"


def main() -> int:
    districts = json.loads(DISTRICTS.read_text(encoding="utf-8"))["districts"]
    by_osm_area = {d["osm_area"]: d for d in districts}
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    split = json.loads(KUYB_SPLIT.read_text(encoding="utf-8"))["psc"] if KUYB_SPLIT.exists() else {}

    streets = []
    seen = set()
    for osm_area, names in raw.items():
        d = by_osm_area.get(osm_area)
        if d is None:
            print(f"ПРОПУСК: нет района для osm_area={osm_area}", file=sys.stderr)
            continue
        for name in names:
            name = " ".join(name.split())
            key = (name, d["id"])
            if not name or key in seen:
                continue
            seen.add(key)
            psc = split.get(name, d["psc"]) if d["id"] == "kuybyshevskiy" else d["psc"]
            streets.append({"name": name, "district": d["id"], "psc": psc})

    streets.sort(key=lambda s: (s["name"], s["district"]))
    out = {
        "version": VERSION,
        "date": VERSION,
        "generated": VERSION,
        "source": "OpenStreetMap via Overpass (scripts/recon_osm.py, scripts/recon_districts.py)",
        "streets": streets,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"streets.json: {len(streets)} записей, {len({s['name'] for s in streets})} уникальных названий, {OUT.stat().st_size // 1024} КБ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
