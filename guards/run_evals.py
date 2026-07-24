#!/usr/bin/env python3
"""Rule eval-harness: доказать, что правила/сенсоры меняют поведение.

Грузит guard-кейсы из cases.yaml и гоняет каждый computational-сигнал по фикстуре.
Кейс проходит, когда фактический сигнал совпадает с `expected`:

    produced = сигнал вышел с 0   (артефакт принят)
    blocked  = сигнал вышел != 0  (артефакт пойман)

Зелёный прогон = harness корректно различает хорошие артефакты и нарушителей, то есть
дисциплина реально работает. Inferential-кейсы (без скрипта) помечаются как пропущенные.

Контракт выхода:
    0 = все запускаемые кейсы совпали с ожиданием
    1 = хотя бы одно несовпадение (правило декоративное или фикс регрессировал)
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required -> pip install -r requirements.txt", file=sys.stderr)
    raise SystemExit(2)

REPO_ROOT = Path(__file__).resolve().parent.parent
CASES = Path(__file__).resolve().parent / "cases.yaml"


def run_case(case: dict) -> tuple[str, bool]:
    """Вернуть (actual, ok). actual из {produced, blocked, skipped}."""
    script = case.get("script")
    expected = case.get("expected")
    if not script:
        return "skipped", True  # inferential / manual: здесь не гоняем
    cmd = [sys.executable, str(REPO_ROOT / script)] + [str(a) for a in case.get("args", [])]
    proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
    actual = "produced" if proc.returncode == 0 else "blocked"
    return actual, actual == expected


def main() -> int:
    data = yaml.safe_load(CASES.read_text(encoding="utf-8")) or {}
    cases = data.get("cases", [])
    if not cases:
        print("нет кейсов", file=sys.stderr)
        return 1

    width = max(len(c["id"]) for c in cases)
    failures = 0
    skipped = 0
    print(f"{'КЕЙС'.ljust(width)}  {'ОЖИДАНИЕ':9}  {'ФАКТ':9}  ИТОГ")
    print("-" * (width + 34))
    for case in cases:
        actual, ok = run_case(case)
        expected = case.get("expected", "-")
        if actual == "skipped":
            skipped += 1
            result = "SKIP (inferential)"
        elif ok:
            result = "ok"
        else:
            failures += 1
            result = "НЕСОВПАДЕНИЕ"
        print(f"{case['id'].ljust(width)}  {expected:9}  {actual:9}  {result}")

    total = len(cases)
    print("-" * (width + 34))
    print(f"{total} кейсов: {total - failures - skipped} ok, {failures} несовпадений, {skipped} пропущено")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
