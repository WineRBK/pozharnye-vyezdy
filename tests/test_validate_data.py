"""Этап 6: схемы и валидатор файлов данных (правило C) + version/date (правило E)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SCHEMA = DATA / "schema"
FILES = ["streets", "districts", "dispatch", "house_rules", "kuybyshevsky_psc", "control_addresses"]


def test_schemas_exist():
    for n in FILES:
        assert (SCHEMA / f"{n}.schema.json").exists(), n


def test_validator_ok_on_data():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_data.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_validator_catches_bad_data():
    sys.path.insert(0, str(ROOT / "scripts"))
    import validate_data
    good = json.loads((DATA / "streets.json").read_text(encoding="utf-8"))
    assert validate_data.validate_instance("streets", good) == []
    bad = json.loads(json.dumps(good))
    bad["streets"][0]["district"] = "narnia"
    assert validate_data.validate_instance("streets", bad)
    bad2 = json.loads(json.dumps(good))
    bad2["streets"][0]["psc"] = []
    assert validate_data.validate_instance("streets", bad2)
    bad3 = json.loads(json.dumps(good))
    del bad3["date"]
    assert validate_data.validate_instance("streets", bad3)


def test_every_data_file_has_version_and_date():
    for n in FILES:
        d = json.loads((DATA / f"{n}.json").read_text(encoding="utf-8"))
        assert d.get("version"), n
        assert d.get("date") and len(d["date"]) == 10, n
