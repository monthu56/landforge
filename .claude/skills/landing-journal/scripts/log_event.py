#!/usr/bin/env python3
"""
Аудит-журнал изменений лендингов и экспериментов («память об изменениях»).

Источник правды — append-only `experiments/journal.jsonl` (по строке-JSON на событие);
для чтения людьми дублируется строкой в `experiments/journal.md`. Нижний слой аудита — git
(каждое событие фиксируется коммитом, его хеш кладётся в запись).

Использование:
    log_event.py --event <type> --summary "текст" \
        [--landing <slug>] [--experiment <id>] [--actor <кто>] [--details "<текст|json>"]

Типы событий (рекомендуемые; список не жёсткий):
    landing_created · variant_added · experiment_designed · launched · paused ·
    stats_collected · decided · rolled_out · rolled_back · changed · note
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

KNOWN_EVENTS = {
    "landing_created", "variant_added", "experiment_designed", "launched", "paused",
    "stats_collected", "decided", "rolled_out", "rolled_back", "changed", "note",
}


def repo_root():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return os.getcwd()


def git_hash():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return None


def main(argv):
    p = argparse.ArgumentParser(description="Записать событие в аудит-журнал.")
    p.add_argument("--event", required=True, help="тип события (см. KNOWN_EVENTS)")
    p.add_argument("--summary", required=True, help="краткое человекочитаемое описание")
    p.add_argument("--landing", default="", help="slug лендинга")
    p.add_argument("--experiment", default="", help="id эксперимента")
    p.add_argument("--actor", default="claude", help="кто внёс изменение")
    p.add_argument("--details", default="", help="доп. данные: текст или JSON")
    args = p.parse_args(argv[1:])

    if args.event not in KNOWN_EVENTS:
        print(f"! предупреждение: нестандартный тип события '{args.event}'", file=sys.stderr)

    details = args.details
    if details:
        try:
            details = json.loads(details)
        except json.JSONDecodeError:
            pass  # оставляем как текст

    now = datetime.now(timezone.utc)
    rec = {
        "ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "actor": args.actor,
        "landing": args.landing,
        "experiment": args.experiment,
        "event": args.event,
        "summary": args.summary,
        "details": details,
        "git": git_hash(),
    }

    root = repo_root()
    exp_dir = os.path.join(root, "experiments")
    os.makedirs(exp_dir, exist_ok=True)
    jsonl = os.path.join(exp_dir, "journal.jsonl")
    md = os.path.join(exp_dir, "journal.md")

    # источник правды
    with open(jsonl, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # человекочитаемая лента
    new_md = not os.path.exists(md)
    with open(md, "a", encoding="utf-8") as f:
        if new_md:
            f.write("# Журнал изменений (аудит)\n\n"
                    "Автособираемая лента событий по лендингам и экспериментам. "
                    "Источник правды — `journal.jsonl`. Не редактировать вручную.\n\n")
        scope = "/".join(x for x in (rec["landing"], rec["experiment"]) if x) or "—"
        ghash = f" _( {rec['git']} )_" if rec["git"] else ""
        det = ""
        if rec["details"]:
            det = f" — {rec['details'] if isinstance(rec['details'], str) else json.dumps(rec['details'], ensure_ascii=False)}"
        f.write(f"- {now:%Y-%m-%d %H:%M} UTC · **{rec['event']}** · {scope} · "
                f"{rec['summary']}{det}{ghash}\n")

    print(f"✓ записано: [{rec['event']}] {scope} — {rec['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
