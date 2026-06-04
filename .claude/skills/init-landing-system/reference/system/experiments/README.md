# experiments/ — эксперименты и аудит-журнал

Рабочие данные A/B-экспериментов и сквозная «память об изменениях». Ведётся скиллами
`landing-experiment` и `landing-journal`; **в сборку сайта не входит** (не деплоится).

## Что здесь

- `journal.jsonl` — **источник правды аудита**: append-only, по JSON-строке на событие
  (`ts`, `actor`, `landing`, `experiment`, `event`, `summary`, `details`, `git`). Не редактировать
  вручную — только через `log_event.py`.
- `journal.md` — та же лента, читаемая людьми (автогенерируется).
- `<experiment-id>/experiment.md` — карточка эксперимента (гипотеза, варианты, метрики, план,
  результат). Шаблон — в `.claude/skills/landing-experiment/reference/experiment-design.md`.

## Аудит

История неизменяема: append-only журнал + git (хеш коммита в каждой записи). Ошиблись — добавляем
корректирующую запись (`note`), старые не переписываем. Просмотр:

```bash
python3 .claude/skills/landing-journal/scripts/show_history.py [--landing <slug>] [--experiment <id>]
```
