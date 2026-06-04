#!/usr/bin/env python3
"""
Валидатор лендинга против контракта системы (см. reference/landing-contract.md).

Использование:
    python3 check_landing.py <путь-к-html> [<путь> ...]

Коды выхода: 0 — нет ERROR (WARN допустимы); 1 — есть ERROR; 2 — файл не найден.
"""
import json
import re
import sys

# Плейсхолдеры аналитики/верификации — их разрешено оставлять незаполненными.
ALLOWED_PLACEHOLDERS = {"METRIKA_ID", "GA4_ID", "YANDEX_VERIFICATION", "GOOGLE_VERIFICATION"}


def has_meta(html, attr, val):
    return re.search(rf'<meta\b[^>]*\b{attr}=["\']{re.escape(val)}["\']', html, re.I) is not None


def check(path):
    errors, warns = [], []
    try:
        html = open(path, encoding="utf-8").read()
    except FileNotFoundError:
        print(f"  ✗ файл не найден: {path}")
        return None

    def err(m): errors.append(m)
    def warn(m): warns.append(m)

    # --- doctype / lang / charset / viewport ---
    if not re.match(r'\s*<!doctype html>', html, re.I):
        warn("нет <!doctype html> в начале")
    if not re.search(r'<html\b[^>]*\blang=', html, re.I):
        err("нет атрибута lang у <html>")
    if not re.search(r'<meta\b[^>]*charset=', html, re.I):
        err("нет <meta charset>")
    if not has_meta(html, "name", "viewport"):
        err("нет <meta name=viewport>")

    # --- title / description ---
    m = re.search(r'<title>(.*?)</title>', html, re.S | re.I)
    if not m or not m.group(1).strip():
        err("нет непустого <title>")
    else:
        n = len(m.group(1).strip())
        if n > 60:
            warn(f"<title> длинноват: {n} симв. (цель ≤60, Google обрежет)")
    md = re.search(r'<meta\b[^>]*name=["\']description["\'][^>]*content=["\'](.*?)["\']', html, re.S | re.I)
    if not md:
        err("нет <meta name=description>")
    elif len(md.group(1).strip()) > 160:
        warn(f"description длинноват: {len(md.group(1).strip())} симв. (цель ≤160)")

    # --- canonical / robots ---
    if not re.search(r'<link\b[^>]*rel=["\']canonical["\']', html, re.I):
        err("нет <link rel=canonical>")
    if not has_meta(html, "name", "robots"):
        warn("нет <meta name=robots>")

    # --- Open Graph / Twitter ---
    for p in ("og:title", "og:description", "og:url", "og:image"):
        if not has_meta(html, "property", p):
            err(f"нет Open Graph: {p}")
    if not has_meta(html, "name", "twitter:card"):
        warn("нет twitter:card")

    # --- маркер сборки ---
    if not re.search(r'build:[\w-]+', html):
        err("нет маркера сборки вида build:<slug>-landing-v1 (нужен для CI smoke)")

    # --- структура заголовков ---
    h1 = len(re.findall(r'<h1\b', html, re.I))
    if h1 == 0:
        err("нет <h1>")
    elif h1 > 1:
        err(f"должен быть ровно один <h1>, найдено {h1}")

    # --- инвариант статики: нет внешних CSS/JS на критпути ---
    ext_scripts = re.findall(r'<script\b[^>]*\bsrc=["\']([^"\']+)["\']', html, re.I)
    if ext_scripts:
        err(f"внешние <script src> на критпути ({len(ext_scripts)}): {ext_scripts[:3]} "
            f"— инвариант: весь JS инлайн (аналитика грузится динамически из inline-кода)")
    ext_css = re.findall(r'<link\b[^>]*rel=["\']stylesheet["\']', html, re.I)
    if ext_css:
        err(f"внешний <link rel=stylesheet> ({len(ext_css)}) — инвариант: CSS инлайн в <style>")

    # --- JSON-LD ---
    blocks = re.findall(r'<script\b[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I)
    if not blocks:
        warn("нет JSON-LD (Schema.org)")
    else:
        for i, b in enumerate(blocks, 1):
            try:
                json.loads(b.strip())
            except json.JSONDecodeError as e:
                err(f"невалидный JSON-LD в блоке #{i}: {e}")

    # --- незаполненные контентные плейсхолдеры ---
    ph = set(re.findall(r'\{\{([A-Za-z0-9_]+)\}\}', html))
    leftover = sorted(ph - ALLOWED_PLACEHOLDERS)
    if leftover:
        err(f"незаполненные плейсхолдеры контента: {leftover}")

    # --- картинки без alt ---
    imgs = re.findall(r'<img\b[^>]*>', html, re.I)
    noalt = [i for i in imgs if not re.search(r'\balt=', i, re.I)]
    if noalt:
        warn(f"<img> без alt: {len(noalt)} (нужен alt, для декоративных alt=\"\")")

    # --- отчёт ---
    status = "FAIL" if errors else "OK"
    print(f"\n[{status}] {path}")
    for e in errors:
        print(f"  ✗ ERROR: {e}")
    for w in warns:
        print(f"  ! WARN:  {w}")
    if not errors and not warns:
        print("  ✓ контракт соблюдён, замечаний нет")
    elif not errors:
        print(f"  ✓ ошибок нет ({len(warns)} предупреждений)")
    return len(errors) == 0


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    results = [check(p) for p in argv[1:]]
    if any(r is None for r in results):
        return 2
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
