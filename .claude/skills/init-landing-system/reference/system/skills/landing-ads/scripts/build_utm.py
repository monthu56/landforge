#!/usr/bin/env python3
"""
Сгенерировать UTM-ссылки на лендинг под каналы и A/B-варианты (см. reference/utm-scheme.md).

Использование:
    build_utm.py --url <base> --campaign <slug> [--channels yandex,google] [--variants A,B]

Печатает таблицу и сохраняет ads/<campaign>/utm.csv. utm_term — макрос {keyword} (его
подставляет рекламная система), остальные UTM — статические.
"""
import argparse
import csv
import os
import subprocess
import sys
from urllib.parse import urlencode, urlsplit


def repo_root():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return os.getcwd()


def build_url(url, campaign, channel, variant):
    params = [("utm_source", channel), ("utm_medium", "cpc"), ("utm_campaign", campaign)]
    if variant:
        params.append(("utm_content", variant))
    q = urlencode(params)
    q += "&utm_term={keyword}"  # макрос подставит рекламная система — не кодируем
    sep = "&" if urlsplit(url).query else "?"
    return url + sep + q


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True, help="базовый URL лендинга (прод)")
    p.add_argument("--campaign", required=True, help="slug кампании")
    p.add_argument("--channels", default="yandex,google")
    p.add_argument("--variants", default="", help="через запятую, напр. A,B (пусто — без разреза)")
    args = p.parse_args(argv[1:])

    channels = [c.strip() for c in args.channels.split(",") if c.strip()]
    variants = [v.strip() for v in args.variants.split(",") if v.strip()] or [""]

    rows = []
    for ch in channels:
        for v in variants:
            rows.append((ch, v or "—", build_url(args.url, args.campaign, ch, v)))

    out_dir = os.path.join(repo_root(), "ads", args.campaign)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "utm.csv")
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["channel", "variant", "url"])
        w.writerows(rows)

    print(f"UTM-ссылки (кампания: {args.campaign}):\n")
    for ch, v, url in rows:
        print(f"  [{ch} / {v}]  {url}")
    print(f"\n✓ сохранено: {os.path.relpath(out, repo_root())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
