#!/usr/bin/env python3
"""Шаг 1д-1. Выгрузка геометрии Куйбышевского района из OSM (Overpass).

Сохраняет data/raw/kuybyshevsky_geom.json:
  streets    — way'ы с highway+name внутри Куйбышевского района (с геометрией);
  landmarks  — линии-ориентиры границы 3/8 ПСЧ (пр. Курако, Транспортная, Циолковского,
               Кутузова, Дружбы, Октябрьский, Кондомское шоссе);
  railways   — ж/д пути в bbox района;
  rivers     — река Аба.

Запуск: python3 scripts/fetch_kuybyshevsky_geom.py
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

KUYBYSHEVSKY_RELATION = 2689182
AREA = 3600000000 + KUYBYSHEVSKY_RELATION
BBOX = "53.68,86.95,53.86,87.35"
LANDMARKS = [
    "проспект Курако",
    "Транспортная улица",
    "улица Циолковского",
    "улица Кутузова",
    "проспект Дружбы",
    "Октябрьский проспект",
    "Кондомское шоссе",
]


def overpass(query: str) -> dict:
    data = urllib.parse.urlencode({"data": query}).encode()
    for attempt in (1, 2, 3, 4):
        try:
            req = urllib.request.Request(OVERPASS, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"  попытка {attempt}: {e}", file=sys.stderr)
            time.sleep(5)
    raise RuntimeError("Overpass не ответил")


def main() -> int:
    out = {}

    q = ("[out:json][timeout:180];"
         f"area({AREA})->.a;"
         'way["highway"]["name"](area.a);'
         "out geom;")
    out["streets"] = overpass(q)["elements"]
    print(f"streets: {len(out['streets'])} way'ов")

    names = "|".join(LANDMARKS)
    q = ("[out:json][timeout:120];"
         f'(way["name"~"^({names})$"]({BBOX}););'
         "out geom;")
    out["landmarks"] = overpass(q)["elements"]
    found = {}
    for e in out["landmarks"]:
        found.setdefault(e["tags"]["name"], 0)
        found[e["tags"]["name"]] += 1
    print("landmarks:", {f"{k}": v for k, v in found.items()})
    print("не найдены:", [n for n in LANDMARKS if n not in found])

    q = ("[out:json][timeout:120];"
         f'(way["railway"="rail"]({BBOX}););'
         "out geom;")
    out["railways"] = overpass(q)["elements"]
    print(f"railways: {len(out['railways'])} way'ов")

    q = ("[out:json][timeout:120];"
         f'(way["waterway"]["name"="Аба"]({BBOX}););'
         "out geom;")
    out["rivers"] = overpass(q)["elements"]
    print(f"rivers (Аба): {len(out['rivers'])} way'ов")

    path = RAW / "kuybyshevsky_geom.json"
    path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"сохранено: {path.relative_to(ROOT)} ({path.stat().st_size // 1024} КБ)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
