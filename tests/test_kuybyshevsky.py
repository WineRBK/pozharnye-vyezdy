"""Шаг 1д-3: проверка разделения Куйбышевского района на 3 ПСЧ (восток) и 8 ПСЧ (запад).

Контрольные улицы — по описанию Приложения №4 (что относится к 3 ПСЧ, что к 8 ПСЧ).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STREETS = ROOT / "data" / "streets.json"
REPORT = ROOT / "data" / "kuybyshevsky_split_report.json"

CONTROL = {
    # 8 ПСЧ — запад/северо-запад (в т.ч. «включая все строения по ул. 375 км»)
    "улица 375 км": ["8 ПСЧ"],
    "Кирзаводская улица": ["8 ПСЧ"],
    "Богатырская улица": ["8 ПСЧ"],
    "Бунгурская улица": ["8 ПСЧ"],
    "Садопарковая улица": ["8 ПСЧ"],
    "Листвянское шоссе": ["8 ПСЧ"],
    # улицы-границы 3 ПСЧ (Приложение №4) — Куйбышевская часть = 3 ПСЧ
    "проспект Курако": ["3 ПСЧ"],
    "Транспортная улица": ["3 ПСЧ"],
    "улица Циолковского": ["3 ПСЧ"],
    "улица Кутузова": ["3 ПСЧ"],
    "проспект Дружбы": ["3 ПСЧ"],
    "Октябрьский проспект": ["3 ПСЧ"],
    "Кондомское шоссе": ["3 ПСЧ"],
    # 3 ПСЧ — восток (Редаково, Точилино, Абагурский разъезд)
    "улица Точилино": ["3 ПСЧ"],
    "улица Верхне-Редаково": ["3 ПСЧ"],
    "на Абагурский": ["3 ПСЧ"],
}


def kuyb():
    return [s for s in json.loads(STREETS.read_text(encoding="utf-8"))["streets"]
            if s["district"] == "kuybyshevskiy"]


def sports():
    return {x["name"] for x in json.loads(REPORT.read_text(encoding="utf-8"))["sports"]}


def test_single_psc_or_sport():
    sp = sports()
    for s in kuyb():
        if s["name"] in sp:
            assert s["psc"] == ["3 ПСЧ", "8 ПСЧ"], s
        else:
            assert s["psc"] in (["3 ПСЧ"], ["8 ПСЧ"]), s


def test_control_streets():
    by = {s["name"]: s["psc"] for s in kuyb()}
    bad = {k: by.get(k) for k, v in CONTROL.items() if by.get(k) != v}
    assert not bad, bad


def test_both_parts_nonempty():
    psc = [s["psc"] for s in kuyb()]
    assert sum(1 for x in psc if x == ["3 ПСЧ"]) >= 50
    assert sum(1 for x in psc if x == ["8 ПСЧ"]) >= 50


def test_sports_are_minority():
    assert len(sports()) <= 60, len(sports())


def test_other_districts_untouched():
    d = json.loads((ROOT / "data" / "districts.json").read_text(encoding="utf-8"))["districts"]
    dp = {x["id"]: x["psc"] for x in d}
    for s in json.loads(STREETS.read_text(encoding="utf-8"))["streets"]:
        if s["district"] != "kuybyshevskiy":
            assert s["psc"] == dp[s["district"]], s


def test_rebuild_keeps_split():
    """Пересборка build_streets.py не должна терять разделение 3/8 ПСЧ."""
    import subprocess
    import sys
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_streets.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    by = {s["name"]: s["psc"] for s in kuyb()}
    for k, v in CONTROL.items():
        assert by.get(k) == v, (k, by.get(k))
