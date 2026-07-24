#!/usr/bin/env python3
"""Валидатор Work Item — вычислительный сенсор верхнего этажа harness.

Проверяет control-plane/work-items/WI-*.yaml против:
  - схемы (обязательные поля),
  - state-machine.yaml (допустимость перехода from_state -> to_state),
  - acl.yaml (допустимость смены owner_factory и wi_type на ребре),
  - guards (evidence_paths 3-7, blocked_by, done requires verification, target_factory).

Это уменьшенная, самодостаточная копия боевого fabrica-ops/control/validate-wi.py.
Каждое замечание в реальной фабрике когда-то было инцидентом -> строкой в ratchet-log
-> guard в этом валидаторе (принцип sensor-first: инвариант ловит машина, а не правило).

Запуск из корня репозитория:

    python3 control-plane/validate_wi.py            # все WI
    python3 control-plane/validate_wi.py WI-2026-01-10-001

Exit 0 — все WI валидны; exit 1 — есть ошибки. Требует PyYAML.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: нужен PyYAML (pip install pyyaml)", file=sys.stderr)
    sys.exit(2)

WI_ID_RE = re.compile(r"^WI-\d{4}-\d{2}-\d{2}-\d{3}$")

REQUIRED_TOP = (
    "id", "title", "type", "source_factory", "owner_factory", "target_factory",
    "state", "inputs", "acceptance", "blocked_by", "needs_user",
    "last_transition", "history",
)
REQUIRED_LT = ("at", "by", "transition", "summary", "evidence_paths")
REQUIRED_HIST = ("at", "by", "from_owner", "to_owner", "from_state", "to_state", "note")


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def load_yaml(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_acl_map(acl: dict) -> dict[tuple[str, str], set[str]]:
    out: dict[tuple[str, str], set[str]] = {}
    for edge in acl.get("edges", []):
        out.setdefault((edge["from"], edge["to"]), set()).update(edge.get("wi_types", []))
    return out


def evidence_len_ok(paths: object) -> bool:
    return isinstance(paths, list) and 3 <= len(paths) <= 7


def blocked_nonempty(blocked_by: object) -> bool:
    if isinstance(blocked_by, list):
        return len(blocked_by) > 0
    if isinstance(blocked_by, str):
        return bool(blocked_by.strip())
    return blocked_by is not None


def validate_wi(path, root, transitions, states, acl_map):
    errs: list[str] = []
    rel = path.relative_to(root)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"{rel}: ошибка парсинга YAML: {e}"]

    if not isinstance(data, dict):
        return [f"{rel}: верхний уровень должен быть mapping"]

    for key in REQUIRED_TOP:
        if key not in data:
            errs.append(f"{rel}: нет обязательного ключа `{key}`")
    if errs:
        return errs

    if not (isinstance(data["id"], str) and WI_ID_RE.match(data["id"])):
        errs.append(f"{rel}: id должен быть WI-YYYY-MM-DD-NNN, получено {data['id']!r}")

    if data["state"] not in states:
        errs.append(f"{rel}: недопустимый state {data['state']!r}; разрешены {sorted(states)}")

    st, ow, tg, wtype = (
        data["source_factory"], data["owner_factory"],
        data.get("target_factory"), data["type"],
    )

    allowed = acl_map.get((st, ow))
    if not allowed:
        errs.append(f"{rel}: нет ACL-ребра {st!r} -> {ow!r}")
    elif wtype not in allowed:
        errs.append(f"{rel}: type {wtype!r} не разрешён на ребре {st!r}->{ow!r}; разрешено {sorted(allowed)}")

    if ow != tg and not (isinstance(tg, str) and tg.strip()):
        errs.append(f"{rel}: owner_factory != target_factory требует непустой target_factory")

    if blocked_nonempty(data["blocked_by"]) and data["needs_user"] is not True:
        errs.append(f"{rel}: непустой blocked_by требует needs_user: true")
    if data["state"] == "blocked" and not blocked_nonempty(data["blocked_by"]):
        errs.append(f"{rel}: state=blocked требует непустой blocked_by")

    lt = data["last_transition"]
    if not isinstance(lt, dict):
        errs.append(f"{rel}: last_transition должен быть mapping")
    else:
        for k in REQUIRED_LT:
            if k not in lt:
                errs.append(f"{rel}: last_transition без `{k}`")
        if not evidence_len_ok(lt.get("evidence_paths")):
            errs.append(f"{rel}: last_transition.evidence_paths должен содержать 3-7 путей")

    hist = data["history"]
    if not isinstance(hist, list) or not hist:
        errs.append(f"{rel}: history должен быть непустым списком")
    else:
        for i, h in enumerate(hist):
            if not isinstance(h, dict):
                errs.append(f"{rel}: history[{i}] должен быть mapping")
                continue
            for k in REQUIRED_HIST:
                if k not in h:
                    errs.append(f"{rel}: history[{i}] без `{k}`")
            fs, ts = h.get("from_state"), h.get("to_state")
            if isinstance(fs, str) and isinstance(ts, str) and fs != ts:
                allowed_next = transitions.get(fs)
                if allowed_next is None:
                    errs.append(f"{rel}: history[{i}] неизвестный from_state {fs!r}")
                elif ts not in allowed_next:
                    errs.append(f"{rel}: history[{i}] недопустимый переход {fs!r} -> {ts!r}; разрешено {allowed_next!r}")
            fo, to = h.get("from_owner"), h.get("to_owner")
            if fo != to:
                if not (isinstance(tg, str) and tg.strip()):
                    errs.append(f"{rel}: history[{i}] смена owner {fo!r}->{to!r} требует target_factory")
                et = acl_map.get((fo, to))
                if not et:
                    errs.append(f"{rel}: history[{i}] смена owner {fo!r}->{to!r}: нет ACL-ребра")
                elif wtype not in et:
                    errs.append(f"{rel}: history[{i}] смена owner {fo!r}->{to!r}: type {wtype!r} не в {sorted(et)}")

    if data["state"] == "done":
        summ = lt.get("summary") if isinstance(lt, dict) else ""
        if not str(summ or "").strip():
            errs.append(f"{rel}: done требует непустой last_transition.summary (доказательство проверки)")

    return errs


def main() -> int:
    root = repo_root()
    sm = load_yaml(root / "control-plane/state-machine.yaml")
    acl = load_yaml(root / "control-plane/acl.yaml")
    states = set(sm.get("states", []))
    transitions = sm.get("transitions", {}) or {}
    acl_map = build_acl_map(acl)

    wi_dir = root / "control-plane/work-items"
    one_id = sys.argv[1] if len(sys.argv) > 1 else None
    paths = sorted(wi_dir.glob("WI-*.yaml"))
    if one_id:
        stem = one_id[:-5] if one_id.endswith(".yaml") else one_id
        paths = [p for p in paths if p.stem == stem]
        if not paths:
            print(f"ERROR: нет файла WI для {one_id!r}", file=sys.stderr)
            return 1

    all_errs: list[str] = []
    for p in paths:
        if p.name.startswith("_"):
            continue
        all_errs.extend(validate_wi(p, root, transitions, states, acl_map))

    for line in all_errs:
        print(line)
    if all_errs:
        print(f"--- validate_wi: {len(all_errs)} ошибк(и)", file=sys.stderr)
        return 1
    print(f"--- validate_wi: OK ({len(paths)} WI)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
