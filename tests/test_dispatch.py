"""Этап 2: проверка data/dispatch.json (ранг №1 по районам города)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DISPATCH = ROOT / "data" / "dispatch.json"
DISTRICTS = ROOT / "data" / "districts.json"

EXPECTED_FIRST_TIME = {  # первая машина 1-й части района: время прибытия из расписания
    ("central", "1 ПСЧ"): 8,
    ("kuznetskiy", "2 ПСЧ"): 9,
    ("kuybyshevskiy", "3 ПСЧ"): 10,
    ("kuybyshevskiy", "8 ПСЧ"): 8,
    ("ordzhonikidzevskiy", "4 ПСЧ"): 10,
    ("novoilinskiy", "5 ПСЧ"): 6,
    ("zavodskoy", "13 ПСЧ"): 8,
}
CENTRAL_RANK1 = [
    {"vehicle": "1АЦ 1 ПСЧ", "time_min": 8},
    {"vehicle": "1АЦ 1 ПСЧ", "time_min": 8},
    {"vehicle": "1АЦ 3 ПСЧ", "time_min": 10},
    {"vehicle": "1АЛ 3 ПСЧ", "time_min": 10},
]


def load():
    return json.loads(DISPATCH.read_text(encoding="utf-8"))


def test_build_runs():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_dispatch.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_all_districts_present_and_psc_valid():
    d = load()["districts"]
    dist = {x["id"]: x["psc"] for x in json.loads(DISTRICTS.read_text(encoding="utf-8"))["districts"]}
    assert set(d) == set(dist), (set(d), set(dist))
    for did, entries in d.items():
        assert entries, did
        got = [e["psc"] for e in entries]
        assert sorted(got) == sorted(dist[did]), (did, got, dist[did])


def test_parts_and_rank1_filled():
    for did, entries in load()["districts"].items():
        for e in entries:
            assert e["parts"], (did, e["psc"])
            for p in e["parts"]:
                assert p["area"], (did, e["psc"])
                assert p["rank1"], (did, e["psc"])
                for r in p["rank1"]:
                    assert isinstance(r["vehicle"], str) and r["vehicle"].strip()
                    assert isinstance(r["time_min"], int) and r["time_min"] > 0


def test_first_times_match_schedule():
    d = load()["districts"]
    for (did, psc), t in EXPECTED_FIRST_TIME.items():
        entry = next(e for e in d[did] if e["psc"] == psc)
        assert entry["parts"][0]["rank1"][0]["time_min"] == t, (did, psc)


def test_central_full_rank1():
    d = load()["districts"]
    entry = next(e for e in d["central"] if e["psc"] == "1 ПСЧ")
    assert entry["parts"][0]["rank1"] == CENTRAL_RANK1
