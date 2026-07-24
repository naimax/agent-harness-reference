# Registry — человекочитаемый индекс Work Item

Проекция над `work-items/*.yaml`. Источник истины — сами WI-файлы; эта таблица только
удобна для чтения и не может менять owner/state.

| WI | Тип | source -> owner -> target | State | Назначение |
|---|---|---|---|---|
| [WI-2026-01-10-001](work-items/WI-2026-01-10-001.yaml) | feature-handoff | product-fabric -> dev_factory -> dev_factory | in_progress | Валидная фикстура handoff |
| [WI-2026-01-10-002](work-items/WI-2026-01-10-002-broken.yaml) | distribution-handoff | design-fabric -> marketing-fabric | done | Битая фикстура (валидатор отклоняет) |

Пересобрать/проверить: `python3 control-plane/validate_wi.py`.
