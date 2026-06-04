#!/usr/bin/env python3
"""
Валидатор A/B-реализации на лендинге (см. reference/ab-implementation.md).

Использование:
    check_experiment.py <лендинг.html> [--experiment <id>]

Проверяет, что A/B сделан по правилам: стабильный cookie-сплит, передача варианта в аналитику,
наличие управляющего флага и (опц.) карточки эксперимента + записи в аудит-журнале.
Коды выхода: 0 — нет ERROR; 1 — есть ERROR; 2 — файл не найден.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def repo_root():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return os.getcwd()


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--experiment", default="")
    args = ap.parse_args(argv[1:])

    try:
        html = open(args.file, encoding="utf-8").read()
    except FileNotFoundError:
        print(f"  ✗ файл не найден: {args.file}")
        return 2

    errors, warns, infos = [], [], []

    # 1. Стабильный сплит (cookie + закрепление варианта)
    has_split = ("__abVariant" in html or re.search(r'\bpick\s*\(', html)) and \
                re.search(r'document\.cookie', html)
    if not has_split:
        errors.append("не найден стабильный cookie-сплит (pick()/__abVariant + document.cookie) "
                      "— вариант не закрепляется за посетителем")

    # 2. Передача варианта в аналитику
    to_metrika = re.search(r'ym\([^;]*params[^;]*ab', html, re.S) is not None
    to_ga = re.search(r'gtag\([^;]*ab', html, re.S) is not None
    if not (to_metrika or to_ga):
        errors.append("вариант не передаётся в аналитику (ожидается ym(...,'params',{ab:…}) "
                      "и/или gtag(...,{...ab...})) — не построить конверсию в разрезе вариантов")

    # 3. Имя теста и управляющий флаг
    if not re.search(r'\bTEST\s*=\s*["\']', html):
        warns.append("не задано имя теста (TEST=\"…\") — нужно для меток и журнала")
    if "AB_ACTIVE" not in html:
        warns.append("нет флага AB_ACTIVE — нечем включать/выключать применение варианта")
    if re.search(r'data-ab', html):
        infos.append("есть data-ab — можно использовать для анти-FOOC через CSS")

    # 4. Анти-клоакинг (грубая эвристика): подозрительный скрытый текст
    if re.search(r'display\s*:\s*none[^}]{0,40}(hidden|keyword)', html, re.I):
        warns.append("возможный скрытый контент рядом с display:none — проверь на клоакинг")

    # 5. Карточка эксперимента и запись в журнал
    if args.experiment:
        root = repo_root()
        card = os.path.join(root, "experiments", args.experiment, "experiment.md")
        if not os.path.exists(card):
            warns.append(f"нет карточки эксперимента: experiments/{args.experiment}/experiment.md")
        jsonl = os.path.join(root, "experiments", "journal.jsonl")
        logged = False
        if os.path.exists(jsonl):
            with open(jsonl, encoding="utf-8") as f:
                for line in f:
                    try:
                        if json.loads(line).get("experiment") == args.experiment:
                            logged = True
                            break
                    except json.JSONDecodeError:
                        continue
        if not logged:
            warns.append(f"в аудит-журнале нет записей по эксперименту '{args.experiment}' "
                         f"(залогируй experiment_designed)")
    else:
        infos.append("передай --experiment <id>, чтобы проверить карточку и журнал")

    status = "FAIL" if errors else "OK"
    print(f"\n[{status}] {args.file}" + (f"  (эксперимент: {args.experiment})" if args.experiment else ""))
    for e in errors:
        print(f"  ✗ ERROR: {e}")
    for w in warns:
        print(f"  ! WARN:  {w}")
    for i in infos:
        print(f"  · {i}")
    print("  напоминание: один активный тест за раз; трафик-гейт (≥100 визитов/день для выводов).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
