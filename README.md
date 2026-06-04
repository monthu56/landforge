# Landforge

Система генерации статических маркетинговых лендингов на базе **Claude Code skills**:
**создание → превью → публикация**, со встроенными SEO, аналитикой, A/B и аудитом изменений.
Лендинги — самодостаточные статические HTML-страницы (контент в разметке, ноль JS на критическом
пути → индексируемость и скорость). Без бэкенда, сборщика и тяжёлого тулинга.

## Что внутри (скиллы)

| Skill | Что делает |
|---|---|
| **`/new-landing`** | лендинг из брифа: контракт + скелет + валидатор `check_landing.py` |
| **`/landing-experiment`** | A/B-тест на одном URL (inline-сплит, без клоакинга), трекинг варианта, карточка теста |
| **`/landing-journal`** | аудит-журнал изменений (`experiments/journal.jsonl` + git) — «память об изменениях» |
| **`/landing-ads`** | рекламные материалы (UTM, тексты, ключи, экспорт для рекламных кабинетов) — артефакты |
| **`/init-landing-system`** | развернуть всю систему в другой существующий проект |

Вход генератора — **бриф** (единый формат + промпт-интервьюер для любой нейросети, см.
`.claude/skills/new-landing/reference/`).

## Требования

- **Claude Code** (скиллы исполняются в нём).
- Для деплоя: сервер с **Docker + Traefik** и двумя `nginx`-контейнерами (прод/staging), деплой
  через **GitHub Actions** по SSH. CI и nginx-конфиги — в комплекте (шаблоны с плейсхолдерами).

## Быстрый старт

**A. Использовать систему в этом репозитории**
```bash
# в Claude Code:
/new-landing          # сгенерировать лендинг из брифа
```

**B. Развернуть систему в свой существующий проект**
```bash
# 1) обновить снимок и поставить установщик глобально:
bash .claude/skills/init-landing-system/scripts/sync_templates.sh
bash .claude/skills/init-landing-system/scripts/install_user.sh
# 2) в своём проекте (Claude Code):
/init-landing-system  # спросит бренд/домены/slug и развернёт систему (merge-aware)
```

## Деплой (CI/CD)

`.github/workflows/deploy.yml` маршрутизирует по ветке:

| Ветка | Назначение | Индексация |
|---|---|---|
| `main` | прод | индексируется |
| `dev` | staging | `noindex` |
| любая другая | превью `…/{branch}` | `noindex` |

Инфраструктурные значения (домены, контейнеры, каталоги) — плейсхолдеры `{{…}}`, подставляются
`init-landing-system` или вручную (см. `.claude/skills/init-landing-system/reference/placeholders.md`).
Индексируется только прод (staging/превью закрыты `X-Robots-Tag: noindex` на уровне nginx).

## Структура

```
.claude/skills/      скиллы (new-landing, landing-experiment, landing-journal, landing-ads, init-landing-system)
.github/workflows/   CI: deploy.yml (branch-routed), cleanup-preview.yml
deploy/              nginx.{prod,staging}.conf (IaC, шаблоны)
docs/adr/            журнал архитектурных решений (README + template)
experiments/         A/B-эксперименты + аудит-журнал
CLAUDE.md            памятка для Claude Code
```

## Лицензия

[MIT](LICENSE).

## Вклад

Решения фиксируйте как ADR в [`docs/adr/`](docs/adr/) (шаблон — `docs/adr/template.md`).
Главный инвариант, который нельзя нарушать: лендинг остаётся **статическим HTML с контентом в
разметке и без JS на критическом пути**.
