# Agent Harness Reference

**Минимальный рабочий пример двухэтажного harness** — приложение к статье [«Harness engineering: как за год собрать фабрику из десятка конвейеров»](https://habr.com/ru/articles/1062822/) на Хабре.

Не фрагмент «для галочки», а репозиторий, который **клонируешь, открываешь в Cursor и проверяешь за 5 минут**.

## Для кого

Инженеры, которые уже гоняют coding-агентов в CI/CD и знают цену ложнозелёных проверок. Здесь — схема среды вокруг модели: роли, гейты, audit trail, детекторы.

## Как пользоваться

```bash
git clone https://github.com/naimax/agent-harness-reference.git && cd agent-harness-reference
pip install -r requirements.txt
python3 guards/run_evals.py    # 4 ok, 0 fail — guards работают
```

**Cursor:** File → Open Folder → **корень этого репо**. Правила из `.cursor/rules/` подхватятся сами.

**Дальше:** [`docs/walkthrough.md`](docs/walkthrough.md) — один сквозной сценарий от сообщения в чат до PASS/FAIL.

## Что внутри (три зоны, одна логика)

```
agent-harness-reference/     ← открываешь ЭТО в Cursor
│
├── .cursor/                 ← этаж 1: правила и субагенты (грузятся автоматически)
│   ├── rules/               orchestrator, sdlc-gate, artifact-boundary
│   └── agents/              developer, code-reviewer
│
├── project/                 ← этаж 1: один проект фабрики
│   ├── status/req-*.md      durable-состояние задачи
│   ├── docs/tasks/          постановка для developer
│   └── src/                 продуктовый код (агент пишет сюда)
│
├── control-plane/           ← этаж 2: WI, ACL, handoff между конвейерами
│   ├── acl.yaml
│   ├── validate_wi.py
│   └── work-items/
│
└── guards/                  ← детекторы + eval (ratchet, sensor-first, измеримость)
    ├── verify_self_contained.py
    ├── cases.yaml
    └── run_evals.py
```

| Вопрос | Ответ |
|--------|--------|
| Где workspace? | Корень репо. Один диск, один чат = один контур. |
| Что пишет человек? | Обычное сообщение в чат Cursor, см. walkthrough |
| Где harness? | `.cursor/` + `guards/` + `control-plane/` — не отдельная «магическая» папка |
| Чем отличается от продакшена автора? | Там ~10 конвейеров в одной монорепе; здесь один проект, два детектора |

## Три принципа (из статьи)

1. **Ratchet** — фейл → постоянный фикс. Журнал: [`guards/ratchet-log.md`](guards/ratchet-log.md).
2. **Sensor-first** — сначала `verify_self_contained.py` / `validate_wi.py`, потом текст правила.
3. **Измеримость** — `guards/run_evals.py`: good → exit 0, bad → exit 1. Оба зелёные = правило пустое.

## Быстрая проверка руками

```bash
# Продукт: самодостаточный vs нарушитель
python3 guards/verify_self_contained.py examples/artifact-good/    # 0
python3 guards/verify_self_contained.py examples/artifact-bad/     # 1

# Handoff: валидный vs битый WI
python3 control-plane/validate_wi.py WI-2026-01-10-001              # 0
python3 control-plane/validate_wi.py WI-2026-01-10-002-broken         # 1
```

## Документация

| Файл | Содержание |
|------|------------|
| [`docs/walkthrough.md`](docs/walkthrough.md) | **Начни здесь** — сценарий end-to-end |
| [`docs/architecture.md`](docs/architecture.md) | Два этажа, signal ≠ command |
| [`AGENTS.md`](AGENTS.md) | Вход для coding-агентов |
| [`control-plane/README.md`](control-plane/README.md) | WI, ACL, валидатор |

## Статьи серии

| Статья | Публикации |
|--------|------------|
| Harness engineering: как за год собрать фабрику из десятка конвейеров | [Хабр](https://habr.com/ru/articles/1062822/) |

Репозиторий растёт вместе с серией: каждая следующая статья добавляет слой.

## Лицензия

MIT — [`LICENSE`](LICENSE).
