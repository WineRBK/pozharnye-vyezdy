#!/usr/bin/env python3
"""Этап 0. Разведка данных OSM для проекта pozharnye-vyezdy.

Проверяет, можно ли взять из OpenStreetMap:
  1) границы внутригородских районов Новокузнецка (для «улица -> район»);
  2) список улиц города (way с highway=* и name).

Запуск: python3 scripts/recon_osm.py
Сырые ответы сохраняются в data/raw/.
"""
import json
import sys
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

OVERPASS = "https://overpass-api.de/api/interpreter"
UA = "pozharnye-vyezdy-recon/0.1 (student project)"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)


def overpass(query: str) -> dict:
    data = urllib.parse.urlencode({"data": query}).encode()
    req = urllib.request.Request(OVERPASS, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    # 1. Центр города
    q_city = '[out:json][timeout:30];node["place"="city"]["name"="Новокузнецк"];out 1;'
    city = overpass(q_city)["elements"]
    if not city:
        print("НЕ НАЙДЕН узел города Новокузнецк")
        return 1
    lat, lon = city[0]["lat"], city[0]["lon"]
    print(f"Город: Новокузнецк, lat={lat:.4f}, lon={lon:.4f}, node id={city[0]['id']}")

    # 2. Административные границы вокруг города (bbox +-0.35 град)
    bbox = f"{lat-0.35:.3f},{lon-0.45:.3f},{lat+0.35:.3f},{lon+0.45:.3f}"
    q_b = (
        "[out:json][timeout:90];"
        f'relation["boundary"="administrative"]({bbox});'
        "out tags;"
    )
    rb = overpass(q_b)["elements"]
    (RAW / "osm_boundaries.json").write_text(json.dumps(rb, ensure_ascii=False, indent=1))
    print(f"\nАдминистративных границ (relation) в bbox: {len(rb)}")
    for e in sorted(rb, key=lambda x: (str(x["tags"].get("admin_level", "")), x["tags"].get("name", ""))):
        t = e["tags"]
        print(f"  id={e['id']:>11}  admin_level={t.get('admin_level','-'):>2}  place={t.get('place','-'):>8}  {t.get('name','')}")

    # 3. Улицы: way с highway и name в bbox города
    q_s = (
        "[out:json][timeout:90];"
        f'way["highway"]["name"]({bbox});'
        "out tags;"
    )
    ws = overpass(q_s)["elements"]
    (RAW / "osm_streets.json").write_text(json.dumps(ws, ensure_ascii=False, indent=1))
    names = Counter(e["tags"]["name"] for e in ws)
    print(f"\nДорог/улиц (way с highway+name) в bbox: {len(ws)}, уникальных названий: {len(names)}")
    print("Топ-5 по числу сегментов:", names.most_common(5))
    print("Примеры названий:", ", ".join(sorted(names)[:15]))

    ok = bool(rb) and bool(names)
    print("\nИТОГ этапа 0:", "данные в OSM есть" if ok else "данных не хватает — нужен запасной путь")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
