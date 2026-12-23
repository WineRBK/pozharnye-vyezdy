"""Шаг 1в: проверка data/streets.json (критерии приёмки 1–5)."""
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STREETS = ROOT / "data" / "streets.json"
DISTRICTS = ROOT / "data" / "districts.json"


def load():
    return json.loads(STREETS.read_text(encoding="utf-8"))


def district_psc():
    d = json.loads(DISTRICTS.read_text(encoding="utf-8"))["districts"]
    return {x["id"]: x["psc"] for x in d}


def test_build_runs():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_streets.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert STREETS.exists()


def test_unique_names_at_least_1100():
    names = {s["name"] for s in load()["streets"]}
    assert len(names) >= 1100, len(names)


def test_fields_nonempty():
    for s in load()["streets"]:
        assert s["name"].strip() and s["district"] and s["psc"]


def test_districts_and_psc_known():
    dp = district_psc()
    for s in load()["streets"]:
        assert s["district"] in dp, s
        assert s["psc"] and set(s["psc"]) <= set(dp[s["district"]]), s


def test_no_duplicate_pairs():
    pairs = [(s["name"], s["district"]) for s in load()["streets"]]
    assert len(pairs) == len(set(pairs))


def test_ambiguous_count():
    owners = defaultdict(set)
    for s in load()["streets"]:
        owners[s["name"]].add(s["district"])
    amb = [n for n, ds in owners.items() if len(ds) > 1]
    assert 65 <= len(amb) <= 75, len(amb)


def test_size_under_300kb():
    assert STREETS.stat().st_size < 300 * 1024
