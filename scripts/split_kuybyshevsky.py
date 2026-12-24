#!/usr/bin/env python3
"""Шаг 1д-2. Разделить улицы Куйбышевского района на 3 ПСЧ (восток) и 8 ПСЧ (запад).

Основа — описание границ из Приложения №4:
  3 ПСЧ — восточная часть Куйбышевского района: вокзал, Редаково, Точилино, Абагурский разъезд.
  Граница: на западе — остановка на ул. 375 км, на север — по ж/д до Рабочего посёлка,
  по правому берегу р. Аба до пр. Курако; далее по пр. Курако, ул. Транспортная,
  ул. Циолковского, ул. Кутузова, пр. Дружбы, пр. Октябрьский, ш. Кондомское
  до КПП Абагурской фабрики; на восток — вдоль ж/д до Абагурского разъезда;
  на юг — по границе округа (Редаково, Точилино).
  8 ПСЧ — запад/северо-запад: Богатырская, Кирзаводская, Бунгур, Садопарковая,
  Листвянское шоссе, ул. 375 км (все строения), аэропорт.

Как работает:
  1) по геометрии OSM-ориентиров строится ломаная-разделитель (опорные точки берутся
     из самих улиц: ближайшие пары точек соседних ориентиров, устье Аба/Курако, конец
     Кондомского шоссе);
  2) полигон «3 ПСЧ» = всё, что южнее/восточнее этой ломаной (замыкание через юг);
  3) каждая улица Куйбышевского района относится по своим сегментам: доля длины
     внутри полигона > 0.8 → 3 ПСЧ, < 0.2 → 8 ПСЧ, иначе — спорная (список в отчёте);
  4) спорные остаются с двумя ПСЧ и уходят в PLAN.md «Хвосты».

Вход:  data/raw/kuybyshevsky_geom.json, data/streets.json
Выход: data/kuybyshevsky_psc.json (улица -> ПСЧ; применяется в scripts/build_streets.py),
       data/kuybyshevsky_split_report.json (спорные + статистика)
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEOM = ROOT / "data" / "raw" / "kuybyshevsky_geom.json"
OUT = ROOT / "data" / "kuybyshevsky_psc.json"
REPORT = ROOT / "data" / "kuybyshevsky_split_report.json"

KUYB = ["3 ПСЧ", "8 ПСЧ"]
# Западная граница 3 ПСЧ: меридиан чуть восточнее ул. 375 км и Кирзаводской (они — 8 ПСЧ)
LON_W = 87.0805
LAT_SOUTH = 53.60
LAT_NORTH_RAIL = 53.742  # широта района 375 км, откуда граница уходит по ж/д на север

# Порядок ориентиров северной границы 3 ПСЧ (по описанию Приложения №4)
CHAIN = [
    "проспект Курако",
    "Транспортная улица",
    "улица Циолковского",
    "улица Кутузова",
    "проспект Дружбы",
    "Октябрьский проспект",
    "Кондомское шоссе",
]
# bbox отсечения ориентиров (чтобы не взять одноимённые улицы других районов)
BBOX_LAT = (53.70, 53.79)
BBOX_LON = (87.03, 87.22)
NEAR_M = 120  # ближе этого к границе — спорная


def dist_m(a, b):
    """Расстояние между точками (lat, lon) в метрах (плоская аппроксимация)."""
    return math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 111320 * math.cos(math.radians(a[0])))


def seg_dist_m(p, a, b):
    """Расстояние от точки p до отрезка ab в метрах (локальная проекция)."""
    k = math.cos(math.radians(p[0]))
    px, py = p[1] * k, p[0]
    ax, ay = a[1] * k, a[0]
    bx, by = b[1] * k, b[0]
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy)) * 111320


def inside(pt, poly):
    """Ray casting: точка (lat, lon) внутри полигона [(lat, lon), ...]."""
    x, y = pt[1], pt[0]
    res = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i][1], poly[i][0]
        xj, yj = poly[j][1], poly[j][0]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            res = not res
        j = i
    return res


def load_points(geom, kind):
    """Собрать точки слоя по именам: {name: [(lat, lon), ...]} и полный список путей."""
    by_name = {}
    for e in geom[kind]:
        nm = e["tags"].get("name", "")
        pts = [(p["lat"], p["lon"]) for p in e["geometry"]]
        by_name.setdefault(nm, []).append(pts)
    return by_name


def filt(pts_list):
    return [[p for p in pts if BBOX_LAT[0] <= p[0] <= BBOX_LAT[1] and BBOX_LON[0] <= p[1] <= BBOX_LON[1]]
            for pts in pts_list]


def nearest_pair(a_pts, b_pts):
    best = None
    step = max(1, len(a_pts) // 200), max(1, len(b_pts) // 200)
    for i in range(0, len(a_pts), step[0]):
        for j in range(0, len(b_pts), step[1]):
            d = dist_m(a_pts[i], b_pts[j])
            if best is None or d < best[0]:
                best = (d, a_pts[i], b_pts[j])
    return best


def main() -> int:
    geom = json.loads(GEOM.read_text(encoding="utf-8"))

    # --- 1. Опорные точки разделителя ---
    lm = load_points(geom, "landmarks")
    chain_pts = {}
    for nm in CHAIN:
        pts_all = [p for pts in filt(lm[nm]) for p in pts]
        chain_pts[nm] = pts_all

    # Курако начинается от р. Аба: ближайшая точка Курако к реке
    river_pts = [(p["lat"], p["lon"]) for e in geom["rivers"] for p in e["geometry"]]
    d, p_river, p_kurako = nearest_pair(river_pts, chain_pts["проспект Курако"])
    anchors = [(LAT_NORTH_RAIL, LON_W), p_kurako]
    for a, b in zip(CHAIN, CHAIN[1:]):
        d, pa, pb = nearest_pair(chain_pts[a], chain_pts[b])
        anchors.append(pa)
    # восточный конец Кондомского шоссе (к КПП Абагурской фабрики)
    anchors.append(max(chain_pts["Кондомское шоссе"], key=lambda p: p[1]))
    # замыкание через юго-восток округа
    anchors += [(LAT_SOUTH, anchors[-1][1] + 0.05), (LAT_SOUTH, LON_W)]
    # чистим почти совпадающие соседние точки
    clean = [anchors[0]]
    for p in anchors[1:]:
        if dist_m(clean[-1], p) > 30:
            clean.append(p)
    anchors = clean

    print("Опорные точки разделителя (lat, lon):")
    for p in anchors:
        print(f"  {p[0]:.5f}, {p[1]:.5f}")

    # --- 2. Классификация улиц Куйбышевского района ---
    by_name = {}
    for e in geom["streets"]:
        by_name.setdefault(e["tags"]["name"], []).append(
            [(p["lat"], p["lon"]) for p in e["geometry"]])

    result, sports, stats = {}, [], {"3 ПСЧ": 0, "8 ПСЧ": 0}
    for name, ways in by_name.items():
        total = in3 = 0.0
        near = False
        for pts in ways:
            for a, b in zip(pts, pts[1:]):
                L = dist_m(a, b)
                total += L
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if inside(mid, anchors):
                    in3 += L
                if min(seg_dist_m(mid, anchors[i], anchors[i + 1]) for i in range(len(anchors) - 1)) < NEAR_M:
                    near = True
        share3 = in3 / total if total else 0.0
        if 0.2 <= share3 <= 0.8 or near:
            sports.append({"name": name, "share_3": round(share3, 2)})
            result[name] = KUYB
        elif share3 > 0.8:
            result[name] = ["3 ПСЧ"]
            stats["3 ПСЧ"] += 1
        else:
            result[name] = ["8 ПСЧ"]
            stats["8 ПСЧ"] += 1

    # Улицы-границы (по ним проходит северная граница 3 ПСЧ, Приложение №4) — их
    # Куйбышевская часть относится к 3 ПСЧ (не спорные)
    for nm in CHAIN:
        if nm in result:
            result[nm] = ["3 ПСЧ"]
            stats["3 ПСЧ"] += 1
            sports = [x for x in sports if x["name"] != nm]

    # --- 3. Сохранить карту улица -> ПСЧ (её применяет scripts/build_streets.py) ---
    OUT.write_text(json.dumps({"version": "2026-12-24", "date": "2026-12-24", "psc": result},
                              ensure_ascii=False, indent=1), encoding="utf-8")

    REPORT.write_text(json.dumps({
        "anchors": anchors,
        "stats": stats,
        "sports": sorted(sports, key=lambda x: x["name"]),
        "note": "спорные — ближе 120 м к разделителю или длина размазана между частями; оставлены с обоими ПСЧ",
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n3 ПСЧ: {stats['3 ПСЧ']} улиц, 8 ПСЧ: {stats['8 ПСЧ']} улиц, спорных: {len(sports)}")
    for s in sorted(sports, key=lambda x: x["name"]):
        print(f"  спорная: {s['name']} (доля 3 ПСЧ = {s['share_3']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
