#!/usr/bin/env python3
"""Валидатор файлов данных по схемам data/schema/*.schema.json.

Мини-валидатор JSON Schema (без внешних зависимостей): type, required, properties,
additionalProperties, items, enum, minItems, maxItems, minLength, pattern, minimum.

Запуск: python3 scripts/validate_data.py  (exit 0 — всё ок, 1 — есть ошибки)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SCHEMA = DATA / "schema"
FILES = ["streets", "districts", "dispatch", "house_rules", "kuybyshevsky_psc", "control_addresses"]

TYPES = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool}


def _check(val, sch, path, errs):
    t = sch.get("type")
    if t:
        if t == "integer" and isinstance(val, bool):
            errs.append(f"{path}: ожидается integer")
            return
        if not isinstance(val, TYPES[t]):
            errs.append(f"{path}: ожидается {t}, получено {type(val).__name__}")
            return
    if "enum" in sch and val not in sch["enum"]:
        errs.append(f"{path}: {val!r} не из {sch['enum']}")
    if isinstance(val, str):
        if "minLength" in sch and len(val) < sch["minLength"]:
            errs.append(f"{path}: длина < {sch['minLength']}")
        if "pattern" in sch and not re.search(sch["pattern"], val):
            errs.append(f"{path}: {val!r} не подходит под {sch['pattern']}")
    if isinstance(val, (int, float)) and "minimum" in sch and val < sch["minimum"]:
        errs.append(f"{path}: {val} < {sch['minimum']}")
    if isinstance(val, dict):
        for r in sch.get("required", []):
            if r not in val:
                errs.append(f"{path}: нет обязательного поля {r}")
        props = sch.get("properties", {})
        for k, v in val.items():
            if k in props:
                _check(v, props[k], f"{path}.{k}", errs)
            elif "additionalProperties" in sch:
                ap = sch["additionalProperties"]
                if ap is False:
                    errs.append(f"{path}: лишнее поле {k}")
                elif isinstance(ap, dict):
                    _check(v, ap, f"{path}.{k}", errs)
    if isinstance(val, list):
        if "minItems" in sch and len(val) < sch["minItems"]:
            errs.append(f"{path}: элементов {len(val)} < {sch['minItems']}")
        if "maxItems" in sch and len(val) > sch["maxItems"]:
            errs.append(f"{path}: элементов {len(val)} > {sch['maxItems']}")
        if "items" in sch:
            for i, x in enumerate(val):
                _check(x, sch["items"], f"{path}[{i}]", errs)


def validate_instance(name, obj):
    sch = json.loads((SCHEMA / f"{name}.schema.json").read_text(encoding="utf-8"))
    errs = []
    _check(obj, sch, name, errs)
    return errs


def validate_file(name):
    return validate_instance(name, json.loads((DATA / f"{name}.json").read_text(encoding="utf-8")))


def main() -> int:
    ok = True
    for n in FILES:
        errs = validate_file(n)
        print(f"{n}: " + ("OK" if not errs else f"ОШИБОК {len(errs)}"))
        for e in errs[:10]:
            print("   -", e)
        ok = ok and not errs
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
