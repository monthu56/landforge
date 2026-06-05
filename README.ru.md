# Landforge

**Генерация, A/B-тесты, деплой и аудит статических лендингов — как набор Claude Code skills.**

[![License: MIT](https://img.shields.io/github/license/monthu56/landforge)](LICENSE)
[![Stars](https://img.shields.io/github/stars/monthu56/landforge?style=social)](https://github.com/monthu56/landforge/stargazers)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Built for Claude Code](https://img.shields.io/badge/built%20for-Claude%20Code-8A5CF6)](https://claude.com/claude-code)

[English](README.md) · 📖 **Русский**

Landforge — небольшая система **Claude Code skills**, которая проводит лендинг от брифа до
задеплоенной измеримой страницы: со встроенными SEO, аналитикой, A/B-тестами и аудит-журналом
изменений. Лендинги остаются **статическим HTML** (контент в разметке, ноль JS на критическом
пути) — быстрые и полностью индексируемые. Без сборщика, бэкенда и тяжёлого тулинга.

## Зачем

- **Статика, индексируемая by design.** Контент в HTML — роботы и соцсети видят реальный контент,
  а не пустой `<div id="root">`.
- **Бриф → страница.** Описываешь оффер — генератор собирает лендинг по контракту (SEO, JSON-LD,
  аналитика, A/B-каркас) и сам себя проверяет.
- **A/B на одном URL.** Inline-сплит, без клоакинга, вариант уходит в аналитику — SEO-безопасно.
- **Аудит.** Каждое изменение фиксируется (append-only журнал + git) — «память об изменениях».
- **Переносимость.** Вся система разворачивается в любой существующий проект одним скиллом.
- **Любой агент.** Инструментарий выставлен и как **MCP-сервер** — вызывайте из Cursor,
  Claude Desktop или своего агента, не только из Claude Code.
- **Без шага сборки.** Что редактируешь — то и публикуется.

## Скиллы

| Skill | Что делает |
|---|---|
| **`/new-landing`** | лендинг из брифа — контракт + скелет + валидатор `check_landing.py` |
| **`/landing-experiment`** | A/B-тест на одном URL (inline-сплит), трекинг варианта, карточка теста |
| **`/landing-journal`** | аудит-журнал всех изменений (`experiments/journal.jsonl` + git) |
| **`/landing-ads`** | рекламные материалы (UTM, тексты, ключи, экспорт для кабинетов) — артефакты |
| **`/init-landing-system`** | развернуть всю систему в другой существующий проект |

Вход генератора — **бриф** (единый формат + промпт-интервьюер для любой нейросети,
см. `.claude/skills/new-landing/reference/`).

## Использование из любого агента (MCP)

Кроме Claude Code, детерминированный инструментарий (валидаторы, аудит-журнал, UTM) выставлен как
**MCP-сервер** — его могут вызывать Cursor, Claude Desktop или ваш собственный агент. Tools —
тонкие обёртки над теми же скриптами (единый источник логики); контракт, схема брифа и скелет
отдаются как resources, а генеративные воркфлоу (интервью по брифу, генерация лендинга, чеклист
A/B) — как prompts. Сама генерация остаётся за моделью хоста.

```bash
pip install -e mcp     # затем направьте MCP-клиент на stdio-сервер `landforge-mcp`
```

Подробно — [`mcp/README.md`](mcp/README.md) и [ADR-0002](docs/adr/0002-mcp-server.md). Инвариант
статики не затронут: сервер — опциональный dev-инструмент, не часть рантайма лендинга.

## Быстрый старт

**A. Использовать систему в этом репозитории**
```text
# в Claude Code:
/new-landing          # сгенерировать лендинг из брифа
```

**B. Развернуть систему в свой существующий проект**
```bash
bash .claude/skills/init-landing-system/scripts/sync_templates.sh
bash .claude/skills/init-landing-system/scripts/install_user.sh
# затем в своём проекте (Claude Code):
/init-landing-system  # спросит бренд/домены/slug и развернёт систему (merge-aware)
```

## Требования

- **Claude Code** (скиллы исполняются в нём).
- *(опционально)* **Любой MCP-хост** (Claude Desktop, Cursor, свои агенты) — чтобы работать с
  инструментарием через встроенный MCP-сервер (`mcp/`, нужен Python ≥ 3.10), вместо/вместе с Claude Code.
- Для деплоя: сервер с **Docker + Traefik** и двумя `nginx`-контейнерами (прод/staging), деплой
  через **GitHub Actions** по SSH. CI и nginx-конфиги — в комплекте (шаблоны).

## Деплой

`.github/workflows/deploy.yml` маршрутизирует по ветке: `main` → прод (индексируется); `dev` →
staging (`noindex`); любая другая → превью `…/{branch}` (`noindex`). Инфра-значения — `{{плейсхолдеры}}`,
подставляются `init-landing-system`. Индексируется только прод.

## Вклад

PR приветствуются — см. [CONTRIBUTING.md](CONTRIBUTING.md) и [Кодекс поведения](CODE_OF_CONDUCT.md).
Единственное правило, которое нельзя нарушать: лендинг остаётся **статическим HTML с контентом в
разметке и без JS на критическом пути** ([ADR-0001](docs/adr/0001-static-html-invariant.md)).

## Лицензия

[MIT](LICENSE) © Александр Перебоев
