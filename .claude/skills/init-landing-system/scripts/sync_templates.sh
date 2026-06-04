#!/usr/bin/env bash
# Обновить снимок reference/system/ из файлов ЭТОГО репозитория (системы лендингов).
# Снимок — то, что init_project.py разворачивает в целевой проект. Инфра-файлы
# (.github/workflows, deploy/nginx) уже содержат {{PLACEHOLDER}} — init подставит значения
# целевого проекта. Запускать после изменений в скиллах/CI/инфре.
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="$(cd "$SKILL_DIR/../../.." && pwd)"   # корень репо = на 3 уровня выше .claude/skills/<skill>
SYS="$SKILL_DIR/reference/system"

rm -rf "$SYS"
mkdir -p "$SYS/skills" "$SYS/github-workflows" "$SYS/deploy" "$SYS/docs-adr" "$SYS/experiments"

# Генераторные скиллы (без самого init — иначе рекурсия).
for s in new-landing landing-experiment landing-journal landing-ads; do
  cp -R "$REPO/.claude/skills/$s" "$SYS/skills/$s"
done

cp "$REPO/.github/workflows/"*.yml "$SYS/github-workflows/"
cp "$REPO/deploy/"*.conf "$SYS/deploy/"
cp "$REPO/docs/adr/template.md" "$SYS/docs-adr/template.md"
cp "$REPO/experiments/README.md" "$SYS/experiments/README.md"
cp "$REPO/.gitignore" "$SYS/gitignore"

echo "✓ снимок обновлён: $SYS"
find "$SYS" -type f | sed "s#$SYS/#  #" | sort
