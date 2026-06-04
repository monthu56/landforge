#!/usr/bin/env python3
"""
Проверить тексты объявлений на лимиты форматов (см. reference/ad-formats.md).

Использование:
    check_ads.py <ads.json> --channel <yandex|google>

Формат входа — в reference/ad-formats.md. Коды выхода: 0 — ок; 1 — превышения; 2 — ошибка ввода.
Лимиты сверяй с актуальной справкой систем; правдивость текста — на ответственности человека.
"""
import argparse
import json
import sys

YANDEX = {"h1": 56, "h2": 30, "text": 81, "sitelinks": 30, "callouts": 25}
GOOGLE = {"headline": 30, "description": 90, "path": 15}


def L(s):
    return len(s or "")


def check_yandex(ads):
    errs = []
    for i, a in enumerate(ads, 1):
        for field, lim in (("h1", YANDEX["h1"]), ("h2", YANDEX["h2"]), ("text", YANDEX["text"])):
            if field in a and L(a[field]) > lim:
                errs.append(f"объявление #{i}: {field} {L(a[field])}>{lim}")
        for sl in a.get("sitelinks", []):
            if L(sl) > YANDEX["sitelinks"]:
                errs.append(f"объявление #{i}: быстрая ссылка «{sl}» {L(sl)}>{YANDEX['sitelinks']}")
        for c in a.get("callouts", []):
            if L(c) > YANDEX["callouts"]:
                errs.append(f"объявление #{i}: уточнение «{c}» {L(c)}>{YANDEX['callouts']}")
        if not a.get("h1"):
            errs.append(f"объявление #{i}: нет Заголовка 1")
    return errs


def check_google(ads):
    errs = []
    for i, a in enumerate(ads, 1):
        hs, ds = a.get("headlines", []), a.get("descriptions", [])
        if not (3 <= len(hs) <= 15):
            errs.append(f"объявление #{i}: headlines={len(hs)} (нужно 3–15)")
        if not (2 <= len(ds) <= 4):
            errs.append(f"объявление #{i}: descriptions={len(ds)} (нужно 2–4)")
        for h in hs:
            if L(h) > GOOGLE["headline"]:
                errs.append(f"объявление #{i}: headline «{h}» {L(h)}>{GOOGLE['headline']}")
        for d in ds:
            if L(d) > GOOGLE["description"]:
                errs.append(f"объявление #{i}: description {L(d)}>{GOOGLE['description']}")
        for pth in a.get("paths", []):
            if L(pth) > GOOGLE["path"]:
                errs.append(f"объявление #{i}: path «{pth}» {L(pth)}>{GOOGLE['path']}")
    return errs


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--channel", required=True, choices=["yandex", "google"])
    args = p.parse_args(argv[1:])

    try:
        data = json.load(open(args.file, encoding="utf-8"))
    except FileNotFoundError:
        print(f"  ✗ файл не найден: {args.file}")
        return 2
    except json.JSONDecodeError as e:
        print(f"  ✗ невалидный JSON: {e}")
        return 2

    ads = data.get("ads", [])
    if not ads:
        print("  ✗ нет объявлений (поле 'ads' пустое)")
        return 2

    errs = check_yandex(ads) if args.channel == "yandex" else check_google(ads)

    status = "FAIL" if errs else "OK"
    print(f"\n[{status}] {args.file} (канал: {args.channel}, объявлений: {len(ads)})")
    for e in errs:
        print(f"  ✗ {e}")
    if not errs:
        print("  ✓ лимиты соблюдены (правдивость текста проверь вручную)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
