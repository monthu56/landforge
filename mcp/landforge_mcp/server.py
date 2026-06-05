#!/usr/bin/env python3
"""
MCP-сервер Landforge — выставляет систему генерации лендингов наружу как MCP.

Тонкая обёртка над детерминированными скриптами системы (`.claude/skills/*/scripts/*.py`):
каждый tool вызывает тот же CLI, что и соответствующий Claude Code скилл, через subprocess —
единственный источник логики остаётся в скриптах (ADR-0002). Транспорт — stdio.

Сервер работает ПОВЕРХ установленной в проект системы: скрипты и референсы ищутся в корне
репозитория пользователя (`.claude/skills/…`), корень определяется через git. Если системы нет —
поставьте её скиллом `init-landing-system` или задайте `LANDFORGE_PROJECT_ROOT`.
"""
import os
import subprocess
import sys
from pathlib import Path
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field

mcp = FastMCP("landforge")

# Относительные пути скриптов-скиллов от корня `.claude/skills/`.
SCRIPTS = {
    "check_landing": "new-landing/scripts/check_landing.py",
    "check_experiment": "landing-experiment/scripts/check_experiment.py",
    "check_ads": "landing-ads/scripts/check_ads.py",
    "log_event": "landing-journal/scripts/log_event.py",
    "show_history": "landing-journal/scripts/show_history.py",
    "build_utm": "landing-ads/scripts/build_utm.py",
}

# Референсы (read-only), выставляемые как resources.
REFS = {
    "contract": "new-landing/reference/landing-contract.md",
    "brief-schema": "new-landing/reference/brief-schema.md",
    "skeleton": "new-landing/reference/landing-skeleton.html",
}


def project_root() -> Path:
    """Корень проекта пользователя, где установлена система.

    Приоритет: env `LANDFORGE_PROJECT_ROOT` → git-репозиторий от CWD → CWD.
    """
    env = os.environ.get("LANDFORGE_PROJECT_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            text=True, stderr=subprocess.DEVNULL,
        ).strip()
        if out:
            return Path(out)
    except Exception:
        pass
    return Path.cwd()


def skills_dir(root: Path) -> Path:
    return root / ".claude" / "skills"


def run_script(key: str, args: list[str]) -> str:
    """Запустить скрипт-скилл с аргументами; вернуть его вывод + вердикт по коду выхода.

    Логики здесь нет — только маршалинг аргументов и сбор результата (ADR-0002).
    """
    root = project_root()
    sp = skills_dir(root) / SCRIPTS[key]
    if not sp.exists():
        return (
            f"✗ Скрипт системы не найден: {sp}\n"
            f"  Похоже, система Landforge не установлена в этом проекте.\n"
            f"  Поставьте её скиллом init-landing-system или укажите корень через "
            f"переменную окружения LANDFORGE_PROJECT_ROOT."
        )
    try:
        proc = subprocess.run(
            [sys.executable, str(sp), *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        return f"✗ Превышено время выполнения скрипта {SCRIPTS[key]} (60 с)."

    out = (proc.stdout or "").rstrip()
    err = (proc.stderr or "").rstrip()
    verdict = "ok" if proc.returncode == 0 else f"код выхода {proc.returncode}"
    parts = []
    if out:
        parts.append(out)
    if err:
        parts.append(f"[stderr]\n{err}")
    parts.append(f"— завершено: {verdict}")
    return "\n".join(parts)


def read_ref(key: str) -> str:
    fp = skills_dir(project_root()) / REFS[key]
    if not fp.exists():
        return f"(референс не найден: {fp} — установлена ли система Landforge?)"
    return fp.read_text(encoding="utf-8")


def read_skill(rel: str) -> str:
    """Прочитать произвольный файл из `.claude/skills/<rel>` (для prompts)."""
    fp = skills_dir(project_root()) / rel
    if not fp.exists():
        return f"(не найдено: {fp} — установлена ли система Landforge?)"
    return fp.read_text(encoding="utf-8")


def between_markers(text: str, marker: str = "=====") -> str:
    """Вернуть текст между первой парой строк-маркеров (интервьюер в brief-prompt.md обёрнут в `=====`).

    Матчим маркер только как отдельную строку целиком — иначе цепляемся за inline-упоминание
    `=====` в пояснительном тексте.
    """
    lines = text.splitlines()
    idx = [i for i, ln in enumerate(lines) if ln.strip() == marker]
    if len(idx) >= 2:
        return "\n".join(lines[idx[0] + 1:idx[1]]).strip()
    return text.strip()


# ----------------------------------------------------------------- tools

@mcp.tool()
def check_landing(
    paths: Annotated[list[str], Field(description="пути к HTML-файлам лендингов")],
) -> str:
    """Проверить лендинг(и) на соответствие контракту системы: один H1, canonical, Open Graph,
    JSON-LD, маркер сборки, отсутствие внешних CSS/JS на критическом пути и т.д.
    Возвращает отчёт; ненулевой код выхода означает наличие ERROR-замечаний."""
    return run_script("check_landing", list(paths))


@mcp.tool()
def check_experiment(
    file: Annotated[str, Field(description="путь к HTML лендинга с A/B")],
    experiment: Annotated[str, Field(description="id эксперимента (опц.) — проверит карточку и журнал")] = "",
) -> str:
    """Проверить корректность A/B-реализации на лендинге: стабильный cookie-сплит, передача
    варианта в аналитику, управляющий флаг и (опц.) карточку эксперимента + запись в журнале."""
    args = [file]
    if experiment:
        args += ["--experiment", experiment]
    return run_script("check_experiment", args)


@mcp.tool()
def check_ads(
    file: Annotated[str, Field(description="путь к JSON с объявлениями")],
    channel: Literal["yandex", "google"],
) -> str:
    """Проверить тексты объявлений на лимиты форматов рекламной системы (Яндекс или Google)."""
    return run_script("check_ads", [file, "--channel", channel])


@mcp.tool()
def log_event(
    event: Annotated[str, Field(description="тип: landing_created, variant_added, experiment_designed, launched, decided, rolled_out, changed, note …")],
    summary: Annotated[str, Field(description="краткое человекочитаемое описание")],
    landing: str = "",
    experiment: str = "",
    actor: str = "claude",
    details: Annotated[str, Field(description="доп. данные: текст или JSON-строка")] = "",
) -> str:
    """Записать событие в аудит-журнал системы (experiments/journal.jsonl + journal.md).
    «Память об изменениях»: каждое значимое действие по лендингу/эксперименту фиксируется."""
    args = ["--event", event, "--summary", summary, "--actor", actor]
    if landing:
        args += ["--landing", landing]
    if experiment:
        args += ["--experiment", experiment]
    if details:
        args += ["--details", details]
    return run_script("log_event", args)


@mcp.tool()
def show_history(landing: str = "", experiment: str = "", event: str = "", limit: int = 0) -> str:
    """Показать историю из аудит-журнала с фильтрами по лендингу / эксперименту / типу события."""
    args: list[str] = []
    if landing:
        args += ["--landing", landing]
    if experiment:
        args += ["--experiment", experiment]
    if event:
        args += ["--event", event]
    if limit > 0:
        args += ["--limit", str(limit)]
    return run_script("show_history", args)


@mcp.tool()
def build_utm(
    url: Annotated[str, Field(description="базовый URL лендинга (прод)")],
    campaign: Annotated[str, Field(description="slug кампании")],
    channels: str = "yandex,google",
    variants: Annotated[str, Field(description="A/B-варианты через запятую, напр. A,B (пусто — без разреза)")] = "",
) -> str:
    """Собрать UTM-ссылки на лендинг под каналы и A/B-варианты; сохраняет ads/<campaign>/utm.csv."""
    args = ["--url", url, "--campaign", campaign, "--channels", channels]
    if variants:
        args += ["--variants", variants]
    return run_script("build_utm", args)


@mcp.tool()
def landforge_doctor() -> str:
    """Диагностика подключения: где сервер ищет систему и какие скрипты/референсы найдены.
    Полезно при первичной настройке MCP-клиента."""
    root = project_root()
    sd = skills_dir(root)
    lines = [f"Корень проекта: {root}", f"Каталог скиллов: {sd}", "", "Скрипты (tools):"]
    for key, rel in SCRIPTS.items():
        ok = (sd / rel).exists()
        lines.append(f"  [{'✓' if ok else '✗'}] {key}  ({rel})")
    lines += ["", "Референсы (resources):"]
    for key, rel in REFS.items():
        ok = (sd / rel).exists()
        lines.append(f"  [{'✓' if ok else '✗'}] {key}  ({rel})")
    journal = root / "experiments" / "journal.jsonl"
    lines += ["", f"Журнал: [{'✓' if journal.exists() else '✗'}] {journal}", ""]
    found = all((sd / r).exists() for r in SCRIPTS.values())
    lines.append(
        "Итог: система найдена ✓" if found
        else "Итог: система НЕ найдена — поставьте через init-landing-system или задайте LANDFORGE_PROJECT_ROOT."
    )
    return "\n".join(lines)


# ------------------------------------------------------------- resources

@mcp.resource("landforge://contract")
def res_contract() -> str:
    """Контракт лендинга — обязательные требования (SEO / структура / доступность)."""
    return read_ref("contract")


@mcp.resource("landforge://brief-schema")
def res_brief_schema() -> str:
    """Схема брифа — единственный вход генератора лендинга."""
    return read_ref("brief-schema")


@mcp.resource("landforge://skeleton")
def res_skeleton() -> str:
    """Эталонный скелет лендинга (HTML с плейсхолдерами)."""
    return read_ref("skeleton")


@mcp.resource("landforge://journal")
def res_journal() -> str:
    """Текущий аудит-журнал (experiments/journal.jsonl) — память об изменениях."""
    fp = project_root() / "experiments" / "journal.jsonl"
    if not fp.exists():
        return "(журнал пуст: experiments/journal.jsonl не найден)"
    return fp.read_text(encoding="utf-8")


# --------------------------------------------------------------- prompts
# Генеративный слой (ADR-0002, Фаза 2). У сервера нет своей LLM — prompts отдают
# шаблон-инструкцию, а собирает лендинг модель хоста, опираясь на tools и resources.

@mcp.prompt(title="Интервью для брифа лендинга")
def brief_interview() -> str:
    """Провести интервью и собрать структурированный бриф — единственный вход генератора.
    Возвращает промпт-интервьюер системы (правдивость, блоки, формат вывода брифа)."""
    return between_markers(read_skill("new-landing/reference/brief-prompt.md"))


@mcp.prompt(title="Сгенерировать лендинг по брифу")
def generate_landing(brief: str) -> str:
    """Инструкция: собрать статический лендинг по готовому брифу, строго по контракту системы.
    Генерацию выполняет модель хоста; контракт и скелет — в resources, проверка — tool check_landing."""
    return (
        "Сгенерируй статический лендинг по приведённому ниже брифу.\n\n"
        "Жёсткие требования:\n"
        "- Возьми за основу скелет — ресурс `landforge://skeleton`.\n"
        "- Соблюдай контракт — ресурс `landforge://contract` (один H1, canonical, Open Graph, "
        "JSON-LD, маркер сборки; ноль внешних CSS/JS на критическом пути — CSS/JS инлайн).\n"
        "- Инвариант статики: контент в HTML, виден без JS.\n"
        "- Правдивость: не выдумывай факты, цифры, кейсы, отзывы, гарантии. Чего нет в брифе — не пиши.\n"
        "- Язык — русский, без лишних англицизмов.\n"
        "- Плейсхолдеры аналитики ({{METRIKA_ID}}, {{GA4_ID}}, {{YANDEX_VERIFICATION}}, "
        "{{GOOGLE_VERIFICATION}}) оставь как есть.\n\n"
        "После генерации прогони инструмент `check_landing` по файлу и устрани все ERROR. "
        "В `main` ничего не мёржь — человек в контуре.\n\n"
        "=== БРИФ ===\n" + brief
    )


@mcp.prompt(title="Чеклист запуска A/B-теста")
def ab_launch_checklist(landing: str = "", experiment: str = "") -> str:
    """Выдать чеклист безопасного запуска A/B-теста (правила A/B системы + трафик-гейт)."""
    head = "Чеклист запуска A/B-теста"
    if experiment:
        head += f" «{experiment}»"
    if landing:
        head += f" на лендинге {landing}"
    return (
        head + ":\n\n"
        "Перед запуском:\n"
        "- [ ] Прогнан `check_experiment` (стабильный cookie-сплит, вариант уходит в аналитику, "
        "флаг AB_ACTIVE) и `check_landing` (контракт).\n"
        "- [ ] Ровно одна переменная за тест; одновременно — только один активный тест.\n"
        "- [ ] Аналитика и цели настроены; вариант прокидывается в Метрику (`params`) и/или GA4.\n"
        "- [ ] Заведена карточка `experiments/<id>/experiment.md`; в журнале есть "
        "`experiment_designed` и `variant_added`.\n"
        "- [ ] Трафик-гейт: ≥100 визитов/день. Меньше — фоновый сплит без выводов или честный "
        "before/after.\n\n"
        "На старте:\n"
        "- [ ] Выставить `AB_ACTIVE=true`.\n"
        "- [ ] Длительность ≥ целого числа недель и критерий решения зафиксированы заранее.\n"
        "- [ ] Залогировать событие `launched`.\n\n"
        "Во время теста:\n"
        "- [ ] Honest stopping — не «подглядывать» и не останавливать раньше срока.\n"
        "- [ ] Победитель = primary-метрика выше без проседания guardrail.\n\n"
        "После: решение и раскат — за человеком; залогировать `decided`, при раскате — "
        "`rolled_out` (или `rolled_back`)."
    )


def main() -> None:
    """Точка входа: запустить MCP-сервер по stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
