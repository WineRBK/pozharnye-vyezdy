"""Шаг 1г: контрольные адреса — справочник streets.json должен давать ожидаемые районы."""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def owners():
    streets = json.loads((ROOT / "data" / "streets.json").read_text(encoding="utf-8"))["streets"]
    o = defaultdict(set)
    for s in streets:
        o[s["name"]].add(s["district"])
    return o


def control():
    return json.loads((ROOT / "data" / "control_addresses.json").read_text(encoding="utf-8"))["addresses"]


def test_control_addresses():
    o = owners()
    bad = []
    for c in control():
        got = sorted(o.get(c["name"], set()))
        if got != sorted(c["districts"]):
            bad.append((c["name"], c["districts"], got))
    assert not bad, bad


def test_control_count_and_coverage():
    cs = control()
    assert 15 <= len(cs) <= 25
    ds = {d for c in cs for d in c["districts"]}
    assert ds == {"central", "kuznetskiy", "kuybyshevskiy", "ordzhonikidzevskiy", "novoilinskiy", "zavodskoy"}, ds
    assert sum(1 for c in cs if len(c["districts"]) > 1) >= 3
