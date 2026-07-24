# Guards — детекторы и eval

Машинная обратная связь harness: **PASS (exit 0)** или **FAIL (exit 1)**.

| Скрипт | Проверяет |
|--------|-----------|
| `verify_self_contained.py <dir>` | `project/src/` не ссылается наружу |
| `../control-plane/validate_wi.py <id>` | WI: ACL, state-machine, evidence 3–7 |
| `run_evals.py` | Все кейсы из `cases.yaml` |

Фикстуры: `examples/artifact-good/`, `examples/artifact-bad/`.

Ratchet-журнал: [`ratchet-log.md`](ratchet-log.md).

Inferential-половина (там, где детектор бессилен): [`rubric-llm-judge.md`](rubric-llm-judge.md) — LLM-судья по рубрике для `signal_type: inferential`.
