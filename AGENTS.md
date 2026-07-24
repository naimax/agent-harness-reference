# Agent Harness Reference — вход для coding-агента

**Назначение:** минимальный воспроизводимый пример двухэтажного harness (статья на Habr).

## Workspace

Открой **корень этого репозитория** в Cursor. Правила в `.cursor/rules/` подхватываются автоматически.

## Три зоны (не путать)

| Зона | Путь | Роль |
|------|------|------|
| Control plane | `control-plane/` | Верхний этаж: WI, ACL, handoff между конвейерами |
| Проект фабрики | `project/` | Нижний этаж: REQ, задача, `src/` |
| Guards | `guards/` | Детекторы + eval: PASS/FAIL на фикстурах |

## С чего начать

1. Прочитай [`docs/walkthrough.md`](docs/walkthrough.md) — один сквозной сценарий.
2. Прогони проверки: `pip install -r requirements.txt && python3 guards/run_evals.py`

## Оркестратор

Ты — оркестратор демо-проекта. Код в `project/src/` не пишешь сам — делегируешь `Task(developer)`.
Межфабричный переход — только через `control-plane/work-items/` + `validate_wi.py`.
