#!/usr/bin/env python3
"""Сенсор самодостаточности артефакта: детектор внешних крючков (нижняя граница).

Feedback-часть правила `self-contained-artifact`. Сканирует разворачиваемый артефакт
(файл или папку) на ссылки, которые разрешаются только внутри окружающего репозитория.

Это НИЖНЯЯ ГРАНИЦА by design: ловит явные выходы по путям и крючки «см. спеку». Доказать,
что смысл не утёк наружу, детектор не может — настоящая проверка остаётся семантической
(ревью-агент открывает артефакт в изоляции). Почему так — см. в самом правиле.

Контракт выхода:
    0 = PASS (внешних крючков не найдено)
    1 = FAIL (крючки найдены; причины напечатаны)
    2 = ошибка вызова
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt", ".py", ".js", ".ts", ".yaml", ".yml", ".json", ".toml", ".sh"}

HOOKS = [
    (re.compile(r"\.\./"), "выход по пути наверх (../)"),
    (re.compile(r"(?i)\bsee (the )?(spec|doc|document|plan|adr)\b"), "ссылка на внешний документ (EN)"),
    (re.compile(r"(?i)\bсм\.?\s+(спеку|спецификацию|док|документ|план|адр)\b"), "ссылка на внешний документ (RU)"),
    (re.compile(r"(?i)\b(REQ|FR|WI)-\d+"), "внешний id требования/work-item"),
    (re.compile(r"§\s*\d"), "ссылка на раздел (§N) другого документа"),
]


def scan_text(text: str) -> list[str]:
    found: list[str] = []
    for rx, label in HOOKS:
        if rx.search(text):
            found.append(label)
    return found


def iter_files(target: Path):
    if target.is_file():
        yield target
        return
    for p in sorted(target.rglob("*")):
        if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES:
            yield p


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: verify_self_contained.py <file-or-dir>", file=sys.stderr)
        return 2
    target = Path(argv[1])
    if not target.exists():
        print(f"not found: {target}", file=sys.stderr)
        return 2

    problems: list[tuple[str, str]] = []
    for f in iter_files(target):
        if f.suffix.lower() not in TEXT_SUFFIXES:
            continue
        for label in scan_text(f.read_text(encoding="utf-8", errors="ignore")):
            problems.append((str(f), label))

    if problems:
        print(f"FAIL {target}")
        for path, label in problems:
            print(f" - {path}: {label}")
        return 1
    print(f"PASS {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
