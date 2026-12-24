#!/usr/bin/env python3
"""Этап 2: Расписание выезда -> data/dispatch.json (для демо — ранг №1).

ВНИМАНИЕ: data/reference/schedule_raw.txt — УСТАРЕВШАЯ версия расписания
(заменяется клиентом). Скрипт — для демо.

Как разбирается таблица (в .doc ячейки разделены \\x07, строки — цепочкой \\x07\\x07+):
  - блок = «Подразделение пожарной охраны» … «Итого по видам»;
  - в блоке первая строка: ПСЧ + описание района;
  - далее строки из пар (подразделение, время); колонки: №1, №1-бис, №2, №3, №4, №5, АСР;
    неполные строки прижаты к правому краю колонок №1…№5 (проверено по строке «Всего:
    4 7 11 15 18 25 7» — совпадает с числом единиц в колонках);
  - ранг №1 = колонка 0.
Городские блоки (6 районов) идут в dispatch.json; договорные (охраняемые объекты),
ПЧ-6 (Абагур) и 9 ПСЧ (Ту Листвяги) — пропускаются.

Вход:  data/reference/schedule_raw.txt
Выход: data/dispatch.json
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "reference" / "schedule_raw.txt"
OUT = ROOT / "data" / "dispatch.json"
VERSION = "2026-12-24"

# район в тексте -> id района в districts.json
DISTRICT_PATTERNS = [
    ("Центральный район", "central"),
    ("Кузнецкий район", "kuznetskiy"),
    ("Куйбышевский район", "kuybyshevskiy"),
    ("Орджоникидзевский район", "ordzhonikidzevskiy"),
    ("Ново-ильинский район", "novoilinskiy"),
    ("Заводской район", "zavodskoy"),
]


def parse_minutes(s):
    m = re.search(r"(\d+)", s)
    return int(m.group(1)) if m else None


def parse_blocks(raw):
    starts = [m.start() for m in re.finditer("Подразделение пожарной охраны", raw)]
    blocks = []
    for k, s in enumerate(starts):
        e = raw.find("Итого по видам", s)
        blk = raw[s:e if e > 0 else s + 6000]
        rows = re.split(r"\x07{2,}", blk)
        name = desc = ""
        pairs = []
        for r in rows:
            cells = [c.replace("\r", " ").replace("\n", " ").strip() for c in r.split("\x07")]
            cells = [c for c in cells if c]
            if not cells:
                continue
            if any(x in c for c in cells for x in ("Привлекаемые", "Расчетное", "Перечень", "Подразделение", "Номер (ранг)")):
                continue
            ps, i = [], 0
            while i < len(cells):
                if i + 1 < len(cells) and "мин" in cells[i + 1] and "мин" not in cells[i]:
                    ps.append((cells[i], parse_minutes(cells[i + 1])))
                    i += 2
                else:
                    i += 1
            if not name and re.match(r"^\d*\s*(ПСЧ|ПЧ|ДПК)", cells[0]):
                name = cells[0]
                desc = " ".join(c for c in cells[1:] if "мин" not in c)
            if ps:
                pairs.append(ps)
        blocks.append({"n": k, "name": name, "desc": desc, "pairs": pairs})
    return blocks


def rank1(rows):
    """Колонка ранга №1 (индекс 0). Строки с 7 парами: 0..5=ранги, 6=АСР; с <=6: сдвиг вправо."""
    out = []
    for ps in rows:
        n = len(ps)
        start = 0 if n >= 7 else 6 - n  # индекс колонки первой пары
        if start <= 0:
            out.append({"vehicle": ps[0][0], "time_min": ps[0][1]})
    return out


def main() -> int:
    raw = SRC.read_text(encoding="utf-8")
    blocks = parse_blocks(raw)

    districts = {}
    skipped = []
    for b in blocks:
        if "Охраняемый объект" in b["desc"] or "ПЧ-6" in b["name"] or b["name"].startswith("9 ПСЧ"):
            skipped.append({"name": b["name"], "desc": b["desc"][:80]})
            continue
        did = next((d for pat, d in DISTRICT_PATTERNS if pat.lower() in b["desc"].lower()), None)
        if not did:
            skipped.append({"name": b["name"], "desc": b["desc"][:80]})
            continue
        psc = b["name"].split()[0] + " ПСЧ"
        r1 = [x for x in rank1(b["pairs"]) if x["time_min"] is not None]
        area = re.sub(r"\s+", " ", b["desc"]).strip()
        districts.setdefault(did, {}).setdefault(psc, []).append({"area": area, "rank1": r1})

    out = {
        "version": VERSION,
        "date": VERSION,
        "source": "data/reference/schedule_raw.txt (расписание выезда — УСТАРЕВШЕЕ, будет заменено)",
        "note": "ранг №1 (первый выезд); остальные ранги №1-бис…№5 в демо не выгружаются",
        "districts": {
            did: [{"psc": psc, "parts": parts} for psc, parts in sorted(pscs.items())]
            for did, pscs in sorted(districts.items())
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    for did, entries in out["districts"].items():
        for e in entries:
            print(f"{did:20s} {e['psc']:7s} частей={len(e['parts'])}  rank1(1-я часть)={[ (x['vehicle'], x['time_min']) for x in e['parts'][0]['rank1'] ]}")
    print("пропущены блоки:", len(skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
