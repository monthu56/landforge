#!/usr/bin/env python3
"""
Развернуть систему генерации лендингов в существующем проекте.

Берёт снимок из reference/system/ + шаблоны из reference/templates/, подставляет
ИНФРАСТРУКТУРНЫЕ плейсхолдеры (whitelist) и раскладывает в целевой проект. Существующие файлы
по умолчанию НЕ затирает (merge-aware) — перечисляет их как пропущенные.

Использование:
    init_project.py --brand <name> --prod-domain <d> --staging-domain <d> --slug <slug> \
        [--prod-container ..] [--staging-container ..] [--prod-dir ..] [--staging-dir ..] \
        [--target <path>] [--force] [--dry-run]
"""
import argparse
import os
import shutil
import sys

INFRA_KEYS = ("BRAND", "PROD_DOMAIN", "STAGING_DOMAIN",
              "PROD_CONTAINER", "STAGING_CONTAINER", "PROD_DIR", "STAGING_DIR")

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYS = os.path.join(SKILL_DIR, "reference", "system")
TPL = os.path.join(SKILL_DIR, "reference", "templates")


def substitute(text, values):
    for k in INFRA_KEYS:
        text = text.replace("{{" + k + "}}", values[k])
    return text


def plan(target):
    """Список (src_abs, dst_rel) для развёртывания."""
    items = []
    for root, _, files in os.walk(os.path.join(SYS, "skills")):
        for fn in files:
            src = os.path.join(root, fn)
            rel = os.path.relpath(src, os.path.join(SYS, "skills"))
            items.append((src, os.path.join(".claude", "skills", rel)))
    for fn in os.listdir(os.path.join(SYS, "github-workflows")):
        items.append((os.path.join(SYS, "github-workflows", fn), os.path.join(".github", "workflows", fn)))
    for fn in os.listdir(os.path.join(SYS, "deploy")):
        items.append((os.path.join(SYS, "deploy", fn), os.path.join("deploy", fn)))
    items.append((os.path.join(SYS, "docs-adr", "template.md"), os.path.join("docs", "adr", "template.md")))
    items.append((os.path.join(SYS, "experiments", "README.md"), os.path.join("experiments", "README.md")))
    items.append((os.path.join(SYS, "gitignore"), ".gitignore"))
    items.append((os.path.join(TPL, "adr-README.md"), os.path.join("docs", "adr", "README.md")))
    items.append((os.path.join(TPL, "README.md.tmpl"), "README.md"))
    items.append((os.path.join(TPL, "CLAUDE.md.tmpl"), "CLAUDE.md"))
    return items


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--brand", required=True)
    p.add_argument("--prod-domain", required=True)
    p.add_argument("--staging-domain", required=True)
    p.add_argument("--slug", required=True, help="базовый slug проекта (для имён контейнеров/каталогов)")
    p.add_argument("--prod-container", default="")
    p.add_argument("--staging-container", default="")
    p.add_argument("--prod-dir", default="")
    p.add_argument("--staging-dir", default="")
    p.add_argument("--target", default=".")
    p.add_argument("--force", action="store_true", help="перезаписывать существующие файлы")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv[1:])

    prod_container = a.prod_container or f"{a.slug}-landing"
    staging_container = a.staging_container or f"new-{a.slug}-landing"
    values = {
        "BRAND": a.brand,
        "PROD_DOMAIN": a.prod_domain,
        "STAGING_DOMAIN": a.staging_domain,
        "PROD_CONTAINER": prod_container,
        "STAGING_CONTAINER": staging_container,
        "PROD_DIR": a.prod_dir or f"/root/{prod_container}",
        "STAGING_DIR": a.staging_dir or f"/root/{staging_container}",
    }

    target = os.path.abspath(a.target)
    if os.path.isdir(os.path.join(target, ".claude", "skills", "init-landing-system")):
        print("⚠ целевой каталог содержит сам init-landing-system (похоже, это эталон-источник).")
        print("  Разворачивай в ДРУГОЙ проект (--target) — иначе рискуешь перезаписать эталон.")
        if not a.force:
            return 2

    if not os.path.isdir(SYS):
        print(f"✗ снимок не найден: {SYS}\n  Сначала запусти scripts/sync_templates.sh в эталоне.")
        return 2

    written, skipped = [], []
    for src, rel in plan(target):
        dst = os.path.join(target, rel)
        if os.path.exists(dst) and not a.force:
            skipped.append(rel)
            continue
        if a.dry_run:
            written.append(rel)
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(src, encoding="utf-8") as f:
            content = substitute(f.read(), values)
        with open(dst, "w", encoding="utf-8") as f:
            f.write(content)
        if rel.endswith(".py") or rel.endswith(".sh"):
            os.chmod(dst, 0o755)
        written.append(rel)

    print(f"\n=== init-landing-system → {target} ===")
    print(f"параметры: brand={values['BRAND']} prod={values['PROD_DOMAIN']} staging={values['STAGING_DOMAIN']}")
    print(f"           контейнеры={prod_container}/{staging_container}\n")
    print(("[dry-run] было бы записано" if a.dry_run else "записано") + f" ({len(written)}):")
    for r in sorted(written):
        print(f"  + {r}")
    if skipped:
        print(f"\nпропущено (уже существует, не трогаю — добавь --force чтобы перезаписать) ({len(skipped)}):")
        for r in sorted(skipped):
            print(f"  · {r}")

    print("\nДальше вручную (см. README после развёртывания):")
    print(f"  1) сервер: контейнеры nginx {prod_container} и {staging_container} + Traefik-роуты на домены;")
    print(f"  2) DNS: {a.prod_domain} и {a.staging_domain} → сервер;")
    print("  3) GitHub-secrets: DEPLOY_HOST, DEPLOY_USER, DEPLOY_SSH_KEY, DEPLOY_KNOWN_HOSTS;")
    print("  4) первый лендинг: /new-landing; затем подставить реальные ID Метрики/верификаций.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
