#!/usr/bin/env python3
"""Этап 4г: проверка опубликованного сайта на GitHub Pages.

Проверяет: страница отдаётся (200) и содержит поле ввода; search.js отдаётся;
data/streets.json и data/dispatch.json отдаются и совпадают по размеру с локальными.
Ждёт сборку Pages до WAIT_SEC (по умолчанию 180 с).

Запуск: python3 scripts/check_pages.py [--wait 180]
"""
import argparse
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://winerbk.github.io/pozharnye-vyezdy/"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "pozharnye-vyezdy-check"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode()


def check_once():
    errors = []
    st, body = get(BASE)
    if st != 200:
        errors.append(f"GET {BASE} -> {st}")
        return errors
    if b'id="q"' not in body:
        errors.append("в index.html нет id=\"q\"")
    st, _ = get(BASE + "search.js")
    if st != 200:
        errors.append(f"GET search.js -> {st}")
    for f in ("streets.json", "dispatch.json", "districts.json"):
        st, body = get(BASE + "data/" + f)
        local = (ROOT / "data" / f).stat().st_size
        if st != 200:
            errors.append(f"GET data/{f} -> {st}")
        elif len(body) != local:
            errors.append(f"data/{f}: размер на сайте {len(body)} != локально {local}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait", type=int, default=180)
    args = ap.parse_args()
    t0 = time.time()
    while True:
        errors = check_once()
        if not errors:
            print(f"OK: сайт доступен {BASE} (проверено за {int(time.time() - t0)} с)")
            return 0
        if time.time() - t0 >= args.wait:
            print("НЕ ГОТОВО:")
            for e in errors:
                print("  -", e)
            return 1
        time.sleep(10)


if __name__ == "__main__":
    sys.exit(main())
