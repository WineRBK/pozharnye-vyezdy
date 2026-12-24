#!/usr/bin/env python3
"""Шаг 5а-2: черновик правил «улица + дом -> район/ПСЧ» по домам OSM.

Вход:
  data/raw/district_polygons.json  — полигоны 6 районов (out geom)
  data/raw/osm_houses.json         — дома с addr:street + addr:housenumber
  data/streets.json                — улицы (для списка неоднозначных названий)
  data/districts.json, data/kuybyshevsky_psc.json — ПСЧ района / улицы Куйбышевского
Выход:
  data/house_rules.json  — правила {street: {kind, ranges:[...], note}}
  data/house_rules_report.json — по каждой улице: сколько домов, что получилось, что не разобралось
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "house_rules.json"
REPORT = ROOT / "data" / "house_rules_report.json"
VERSION = "2026-12-24"

DISTRICT_BY_REL = {
    2689194: "central", 2689254: "kuznetskiy", 2689182: "kuybyshevskiy",
    2689224: "novoilinskiy", 2689255: "ordzhonikidzevskiy", 2689228: "zavodskoy",
}


def point_in_relation(pt, rel):
    """Even-odd по всем сегментам всех way'ов relation (outer + inner)."""
    lat, lon = pt
    inside = False
    for m in rel["members"]:
        geom = m.get("geometry")
        if not geom:
            continue
        for a, b in zip(geom, geom[1:]):
            y1, x1 = a["lat"], a["lon"]
            y2, x2 = b["lat"], b["lon"]
            if (y1 > lat) != (y2 > lat):
                x = (x2 - x1) * (lat - y1) / (y2 - y1) + x1
                if lon < x:
                    inside = not inside
    return inside


def house_number(s):
    m = re.match(r"\s*(\d+)", s or "")
    return int(m.group(1)) if m else None


def main() -> int:
    districts = json.loads((ROOT / "data" / "districts.json").read_text(encoding="utf-8"))["districts"]
    dmap = {d["id"]: d for d in districts}
    kuyb = json.loads((ROOT / "data" / "kuybyshevsky_psc.json").read_text(encoding="utf-8"))["psc"]
    streets = json.loads((ROOT / "data" / "streets.json").read_text(encoding="utf-8"))["streets"]

    multi = defaultdict(set)
    for s in streets:
        multi[s["name"]].add((s["district"], tuple(s["psc"])))
    candidates = {n for n, v in multi.items() if len(v) > 1}

    rels = json.loads((RAW / "district_polygons.json").read_text(encoding="utf-8"))
    rels = [(DISTRICT_BY_REL[r["id"]], r) for r in rels if r["id"] in DISTRICT_BY_REL]

    houses = json.loads((RAW / "osm_houses.json").read_text(encoding="utf-8"))
    by_street = defaultdict(list)
    for e in houses:
        st = e["tags"].get("addr:street", "")
        hn = e["tags"].get("addr:housenumber", "")
        if st in candidates and house_number(hn) is not None:
            lat = e.get("lat") or (e.get("center") or {}).get("lat")
            lon = e.get("lon") or (e.get("center") or {}).get("lon")
            if lat is not None and lon is not None:
                by_street[st].append((house_number(hn), hn, lat, lon))

    def district_of(lat, lon):
        for did, rel in rels:
            if point_in_relation((lat, lon), rel):
                return did
        return None

    rules = {}
    report = {}
    for st in sorted(candidates):
        hs = by_street.get(st, [])
        if not hs:
            report[st] = {"houses": 0, "result": "нет домов в OSM"}
            continue
        num_owner = defaultdict(set)
        unresolved = 0
        for num, raw, lat, lon in hs:
            did = district_of(lat, lon)
            if did is None:
                unresolved += 1
                continue
            psc = tuple(kuyb[st]) if did == "kuybyshevskiy" and st in kuyb else tuple(dmap[did]["psc"])
            num_owner[num].add((did, psc))
        if not num_owner:
            report[st] = {"houses": len(hs), "result": "не попал в полигоны"}
            continue
        # конфликты: один номер в разных частях
        conflicts = {n: v for n, v in num_owner.items() if len(v) > 1}
        owners = {n: next(iter(v)) for n, v in num_owner.items() if len(v) == 1}
        parts = set(owners.values())
        info = {"houses": len(hs), "numbers": len(num_owner), "conflicts": len(conflicts), "parts": [list(p) for p in parts]}
        if len(parts) == 1 and not conflicts:
            info["result"] = "одна часть — правило не нужно"
            report[st] = info
            continue

        # правило по чётности: все чётные -> A, все нечётные -> B
        even = {owners[n] for n in owners if n % 2 == 0}
        odd = {owners[n] for n in owners if n % 2 == 1}
        if len(even) == 1 and len(odd) == 1 and even != odd and not conflicts:
            ea, oa = next(iter(even)), next(iter(odd))
            rules[st] = {"kind": "parity", "ranges": [
                {"parity": "even", "district": ea[0], "psc": list(ea[1])},
                {"parity": "odd", "district": oa[0], "psc": list(oa[1])},
            ], "source": "OSM-черновик"}
            info["result"] = "чёт/нечёт"
            report[st] = info
            continue

        # правило по диапазонам: есть ли одна граница, после которой владелец другой
        nums = sorted(owners)
        cut = None
        for i in range(1, len(nums)):
            if owners[nums[i - 1]] != owners[nums[i]] and len({owners[x] for x in nums[:i]}) == 1 \
                    and len({owners[x] for x in nums[i:]}) == 1:
                cut = i
                break
        if cut and not conflicts:
            left, right = owners[nums[cut - 1]], owners[nums[cut]]
            rules[st] = {"kind": "ranges", "ranges": [
                {"from": nums[0], "to": nums[cut - 1], "district": left[0], "psc": list(left[1])},
                {"from": nums[cut], "to": nums[-1], "district": right[0], "psc": list(right[1])},
            ], "source": "OSM-черновик"}
            info["result"] = f"диапазоны: до {nums[cut - 1]} / с {nums[cut]}"
            report[st] = info
            continue

        info["result"] = "смешанно — нужен ручной разбор"
        info["sample"] = {str(n): list(owners[n]) for n in nums[:8]}
        report[st] = info

    OUT.write_text(json.dumps({
        "version": VERSION,
        "date": VERSION,
        "source": "черновик по домам OSM + полигоны районов OSM (на подтверждении у клиента)",
        "rules": rules,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    from collections import Counter
    print("улиц-кандидатов:", len(candidates))
    print("итог:", Counter(v["result"].split(":")[0] for v in report.values()))
    print("правил записано:", len(rules))
    for st, r in rules.items():
        print("  ", st, r["kind"], [(x.get("parity"), x.get("from"), x.get("to"), x["district"], x["psc"]) for x in r["ranges"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
