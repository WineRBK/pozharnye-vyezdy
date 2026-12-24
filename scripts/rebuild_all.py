#!/usr/bin/env python3
"""Пересборка всех данных проекта одной командой (правило E).

По умолчанию: скачать сырьё из OSM (scripts/fetch_*.py), затем собрать данные,
провалидировать по схемам и синхронизировать docs/data/.
С флагом --no-fetch: только пересборка из уже лежащего data/raw/ (сырьё в git не хранится).

Цепочка:
  fetch: recon_osm.py, recon_districts.py, fetch_kuybyshevsky_geom.py, fetch_houses.py
  build: split_kuybyshevsky.py -> build_streets.py -> build_dispatch.py -> build_house_rules.py
         -> validate_data.py -> sync_site_data.py

Запуск: python3 scripts/rebuild_all.py [--no-fetch]
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"

FETCH = ["recon_osm.py", "recon_districts.py", "fetch_kuybyshevsky_geom.py", "fetch_houses.py"]
BUILD = ["split_kuybyshevsky.py", "build_streets.py", "build_dispatch.py",
         "build_house_rules.py", "validate_data.py", "sync_site_data.py"]


def run(name):
    print(f"== {name}", flush=True)
    r = subprocess.run([sys.executable, str(SCRIPTS / name)])
    if r.returncode != 0:
        print(f"ОШИБКА: {name} вернул код {r.returncode}")
        sys.exit(r.returncode)


def main() -> int:
    no_fetch = "--no-fetch" in sys.argv[1:]
    for s in ([] if no_fetch else FETCH) + BUILD:
        run(s)
    print("Готово.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
