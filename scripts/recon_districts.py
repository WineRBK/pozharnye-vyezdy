#!/usr/bin/env python3
"""Этап 0, часть 2. Разведка: можно ли по OSM отнести улицу к району города.

Берём 6 внутригородских районов Новокузнецка (relation admin_level=9),
для каждого вытаскиваем улицы (way highway+name) внутри его полигона через
Overpass area, затем смотрим:
  - сколько уникальных улиц в каждом районе;
  - сколько улиц попадает в 2+ района (неоднозначные — им нужно правило по дому).

Запуск: python3 scripts/recon_districts.py
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

OVERPASS = "https://overpass-api.de/api/interpreter"
UA = "pozharnye-vyezdy-recon/0.1 (student project)"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

# Районы Новокузнецка (relation id из scripts/recon_osm.py)
DISTRICTS = {
    2689194: "Центральный",
    2689254: "Кузнецкий",
    2689182: "Куйбышевский",
    2689224: "Новоильинский",
    2689255: "Орджоникидзевский",
    2689228: "Заводской",
}


def overpass(query: str) -> dict:
    data = urllib.parse.urlencode({"data": query}).encode()
    req = urllib.request.Request(OVERPASS, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    by_district = {}
    for rid, name in DISTRICTS.items():
        q = (
            "[out:json][timeout:120];"
            f"area({3600000000 + rid})->.a;"
            'way["highway"]["name"](area.a);'
            "out tags;"
        )
        els = []
        for attempt in (1, 2, 3):
            try:
                els = overpass(q)["elements"]
                break
            except Exception as e:  # noqa: BLE001
                print(f"{name}: попытка {attempt} — {e}")
                time.sleep(5)
        names = sorted({e["tags"]["name"] for e in els})
        by_district[name] = names
        print(f"{name:18s} way={len(els):5d}  улиц={len(names):4d}")
        time.sleep(2)  # вежливость к серверу

    (RAW / "osm_district_streets.json").write_text(
        json.dumps(by_district, ensure_ascii=False, indent=1)
    )

    all_streets = {n for names in by_district.values() for n in names}
    owners = defaultdict(list)
    for d, names in by_district.items():
        for n in names:
            owners[n].append(d)
    ambiguous = {n: ds for n, ds in owners.items() if len(ds) > 1}

    print(f"\nВсего уникальных улиц в 6 районах: {len(all_streets)}")
    print(f"Улиц в 2+ районах (неоднозначные): {len(ambiguous)}")
    for n, ds in sorted(ambiguous.items(), key=lambda x: (-len(x[1]), x[0]))[:25]:
        print(f"  {n}  ->  {', '.join(ds)}")

    ok = all(len(v) > 100 for v in by_district.values())
    print("\nИТОГ:", "улицы по районам из OSM извлекаются" if ok else "проблема: часть районов пустая")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
