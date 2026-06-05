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


def main() -> None:
    """Точка входа: запустить MCP-сервер по stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
