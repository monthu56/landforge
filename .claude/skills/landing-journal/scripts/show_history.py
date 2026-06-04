#!/usr/bin/env python3
"""
Показать историю из аудит-журнала (`experiments/journal.jsonl`).

Использование:
    show_history.py [--landing <slug>] [--experiment <id>] [--event <type>] [--limit N]

Без фильтров печатает всю ленту (старые → новые). Полезно для аудита: «что и когда
менялось по лендингу/эксперименту».
"""
import argparse
import json
import os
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
    p = argparse.ArgumentParser(description="Показать историю аудит-журнала.")
    p.add_argument("--landing", default="")
    p.add_argument("--experiment", default="")
    p.add_argument("--event", default="")
    p.add_argument("--limit", type=int, default=0, help="показать только последние N")
    args = p.parse_args(argv[1:])

    jsonl = os.path.join(repo_root(), "experiments", "journal.jsonl")
    if not os.path.exists(jsonl):
        print("журнал пуст (experiments/journal.jsonl не найден)")
        return 0

    rows = []
    with open(jsonl, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if args.landing and r.get("landing") != args.landing:
                continue
            if args.experiment and r.get("experiment") != args.experiment:
                continue
            if args.event and r.get("event") != args.event:
                continue
            rows.append(r)

    if args.limit > 0:
        rows = rows[-args.limit:]

    if not rows:
        print("нет записей под фильтр")
        return 0

    for r in rows:
        scope = "/".join(x for x in (r.get("landing", ""), r.get("experiment", "")) if x) or "—"
        g = f" ({r['git']})" if r.get("git") else ""
        det = r.get("details") or ""
        if isinstance(det, (dict, list)):
            det = json.dumps(det, ensure_ascii=False)
        det = f"  ↳ {det}" if det else ""
        print(f"{r.get('ts','?')}  [{r.get('event','?')}]  {scope}  — {r.get('summary','')}{g}{det}")
    print(f"\nвсего: {len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
