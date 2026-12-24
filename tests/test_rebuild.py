"""Этап 6в: пересборка данных из data/raw воспроизводима (sha256 до/после)."""
import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
FILES = ["streets.json", "districts.json", "dispatch.json", "house_rules.json",
         "kuybyshevsky_psc.json", "control_addresses.json"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rebuild():
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "rebuild_all.py"), "--no-fetch"],
                          capture_output=True, text=True)


def test_rebuild_no_fetch_reproducible():
    if not (RAW / "osm_houses.json").exists() or not (RAW / "osm_district_streets.json").exists():
        pytest.skip("нет data/raw — сначала python3 scripts/rebuild_all.py (с загрузкой из OSM)")
    r = rebuild()
    assert r.returncode == 0, r.stdout + r.stderr
    first = {f: sha(ROOT / "data" / f) for f in FILES}
    r = rebuild()
    assert r.returncode == 0, r.stdout + r.stderr
    second = {f: sha(ROOT / "data" / f) for f in FILES}
    assert first == second
