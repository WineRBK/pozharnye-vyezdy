#!/usr/bin/env python3
"""Этап 3а: скопировать JSON-справочники из data/ в docs/data/ (их читает страница).

Единственный источник правды — data/; docs/data/ — копия для GitHub Pages (источник /site).
Запуск: python3 scripts/sync_site_data.py
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ["streets.json", "districts.json", "dispatch.json", "house_rules.json"]


def main() -> int:
    dst = ROOT / "docs" / "data"
    dst.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        src = ROOT / "data" / f
        shutil.copyfile(src, dst / f)
        print(f"sync {f}: {(dst / f).stat().st_size // 1024} КБ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
