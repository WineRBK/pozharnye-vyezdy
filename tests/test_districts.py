"""Шаг 1б: проверка data/districts.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXPECTED = {
    "central": ["1 ПСЧ"],
    "kuznetskiy": ["2 ПСЧ"],
    "kuybyshevskiy": ["3 ПСЧ", "8 ПСЧ"],
    "ordzhonikidzevskiy": ["4 ПСЧ"],
    "novoilinskiy": ["5 ПСЧ"],
    "zavodskoy": ["13 ПСЧ"],
}


def load():
    return json.loads((ROOT / "data" / "districts.json").read_text(encoding="utf-8"))


def test_six_districts():
    d = load()["districts"]
    assert len(d) == 6
    assert {x["id"] for x in d} == set(EXPECTED)


def test_psc_matches_boundaries_doc():
    for x in load()["districts"]:
        assert x["psc"] == EXPECTED[x["id"]], x["id"]


def test_fields_filled():
    for x in load()["districts"]:
        assert x["name"] and x["osm_area"] and x["psc"]
