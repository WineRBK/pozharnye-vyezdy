"""Этап 5: проверка data/house_rules.json (черновик правил по домам из OSM)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    return json.loads((ROOT / "data" / "house_rules.json").read_text(encoding="utf-8"))


def test_schema_and_refs():
    rules = load()["rules"]
    streets = {s["name"] for s in json.loads((ROOT / "data" / "streets.json").read_text(encoding="utf-8"))["streets"]}
    dmap = {d["id"]: d["psc"] for d in json.loads((ROOT / "data" / "districts.json").read_text(encoding="utf-8"))["districts"]}
    assert rules, "правил нет"
    for name, r in rules.items():
        assert name in streets, name
        assert r["kind"] in ("parity", "ranges"), name
        assert r["ranges"], name
        for x in r["ranges"]:
            assert x["district"] in dmap, (name, x)
            assert set(x["psc"]) <= set(dmap[x["district"]]), (name, x)
            if r["kind"] == "parity":
                assert x["parity"] in ("even", "odd"), (name, x)
            else:
                assert isinstance(x["from"], int) and isinstance(x["to"], int) and x["from"] <= x["to"], (name, x)


def test_ranges_do_not_overlap():
    for name, r in load()["rules"].items():
        if r["kind"] == "ranges":
            rs = sorted(r["ranges"], key=lambda x: x["from"])
            for a, b in zip(rs, rs[1:]):
                assert a["to"] < b["from"], name


def test_draft_marked_and_control():
    d = load()
    assert "черновик" in d["source"].lower()
    assert d["rules"]["проспект Курако"]["kind"] == "parity"
    assert "улица Кутузова" in d["rules"]
