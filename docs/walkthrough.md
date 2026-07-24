# Walkthrough: один запрос от человека до PASS/FAIL

Сценарий для читателя статьи на Habr. **10 минут:** клонировать, открыть в Cursor, прогнать guards, понять оба этажа.

## 0. Подготовка

```bash
git clone <url> agent-harness-reference
cd agent-harness-reference
pip install -r requirements.txt
```

В Cursor: **File → Open Folder** → корень `agent-harness-reference/`.

Проверка, что guards живые:

```bash
python3 guards/run_evals.py
# ожидание: 4 ok, 0 failures, 1 skip (inferential)
```

---

## 1. Что пишет человек

В чат Cursor (Agent mode):

> Реализуй задачу `project/docs/tasks/task_01_greet.md`. После кода — ревью. Не трогай control-plane без handoff.

Это **нижний этаж**: одна фабрика, один проект.

---

## 2. Что подхватывает среда (без ручной настройки)

| Слой | Файл | Эффект |
|------|------|--------|
| Always | `.cursor/rules/orchestrator.mdc` | Агент = оркестратор, не пишет `project/src/` сам |
| Always | `.cursor/rules/sdlc-gate.mdc` | Следующая стадия только после APPROVED ревьюера |
| Auto | `.cursor/rules/artifact-boundary.mdc` | На файлах `project/src/**` — инвариант самодостаточности |
| Task | `.cursor/agents/developer.md` | Исполнитель читает задачу по пути |
| Task | `.cursor/agents/code-reviewer.md` | Ревьюер, `readonly: true` |

Человек **не** указывает пути к правилам — Cursor грузит `.cursor/rules/` из корня workspace.

---

## 3. Цепочка нижнего этажа

```
Сообщение в чат
       │
       ▼
orchestrator.mdc ──► читает project/status/req-demo-feature.md
       │
       ▼
Task(developer) ──► читает project/docs/tasks/task_01_greet.md
       │              пишет project/src/greet.py
       ▼
Task(code-reviewer) ──► вердикт: готов / доработка
       │
       ▼
guards/verify_self_contained.py project/src/
       │              exit 0 = артефакт можно вынести без монорепы
       ▼
обновление req-demo-feature.md (стадия, Agent Log)
```

**Контракт исполнителя:** статус `DONE` только со свежим прогоном тестов (скилл `verification-before-completion`).

---

## 4. Когда нужен верхний этаж

Сценарий: фича пришла из «продуктового» конвейера в «разработческий».

Человек (или оркестратор):

1. Создаёт WI по шаблону `control-plane/work-items/_template.yaml`
2. Проверяет ребро в `control-plane/acl.yaml` (`product-fabric → dev_factory`, тип `feature-handoff`)
3. Запускает валидатор:

```bash
python3 control-plane/validate_wi.py WI-2026-01-10-001   # exit 0
python3 control-plane/validate_wi.py WI-2026-01-10-002-broken   # exit 1, 5 ошибок
```

Битый WI (`002-broken`) специально нарушает три правила:

- нет ACL-ребра `design-fabric → marketing-fabric`;
- `evidence_paths` — один путь вместо 3–7;
- переход `draft → done` запрещён state-machine.

**Signal ≠ command:** правка `project/status/req-demo-feature.md` без WI **не** считается handoff.

---

## 5. Три принципа на пальцах

### Ratchet

Фейл → постоянный фикс в среде, не заметка в чате. Журнал: [`guards/ratchet-log.md`](../guards/ratchet-log.md).

### Sensor-first

Сначала детектор (`verify_self_contained.py`, `validate_wi.py`), потом текст правила. Правило без детектора = честное слово модели.

### Измеримость

Каждый guard в [`guards/cases.yaml`](../guards/cases.yaml): пара **good** (exit 0) + **bad** (exit 1). Оба зелёные в eval = правило декоративное.

Прогон:

```bash
python3 guards/run_evals.py
```

---

## 6. Фикстуры для ручной проверки

```bash
# Самодостаточный артефакт (PASS)
python3 guards/verify_self_contained.py examples/artifact-good/

# Нарушитель: ../, «см. спеку», REQ-014 (FAIL)
python3 guards/verify_self_contained.py examples/artifact-bad/
```

Открой `examples/artifact-bad/app.py` — видно, **что именно** ловит детектор.

---

## 7. Связь со статьёй на Habr

| Тезис статьи | Где в репо |
|--------------|------------|
| Два этажа harness | [`architecture.md`](architecture.md) |
| Work Item + audit | `control-plane/` |
| Роли + ревьюер на стадию | `.cursor/agents/`, `sdlc-gate.mdc` |
| Ratchet / sensor-first / eval | `guards/` |
| Переносимость Cursor → Claude/Codex/Gemini | открытые форматы `.mdc`, `SKILL.md`, MCP |

---

## 8. Что дальше (вне этого репо)

В полной системе автора: ~10 конвейеров в одной монорепе, один диск, параллельные чаты, `fabrica-ops/control/` вместо упрощённого `control-plane/`. Логика та же; масштаб другой.
