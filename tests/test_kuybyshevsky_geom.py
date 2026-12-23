"""Шаг 1д-1: проверка выгрузки геометрии Куйбышевского района (data/raw/kuybyshevsky_geom.json)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEOM = ROOT / "data" / "raw" / "kuybyshevsky_geom.json"

LANDMARKS = {
    "проспект Курако", "Транспортная улица", "улица Циолковского", "улица Кутузова",
    "проспект Дружбы", "Октябрьский проспект", "Кондомское шоссе",
}


def load():
    return json.loads(GEOM.read_text(encoding="utf-8"))


def test_layers_exist():
    g = load()
    assert len(g["streets"]) >= 600
    assert len(g["railways"]) > 100
    assert len(g["rivers"]) >= 1


def test_all_landmarks_found():
    g = load()
    got = {e["tags"]["name"] for e in g["landmarks"]}
    assert got == LANDMARKS, LANDMARKS - got


def test_geometry_present():
    g = load()
    for e in g["streets"] + g["landmarks"] + g["rivers"]:
        assert len(e.get("geometry", [])) >= 2, e["id"]
