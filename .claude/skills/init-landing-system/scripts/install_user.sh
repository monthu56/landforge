#!/usr/bin/env bash
# Установить init-landing-system в user-level (~/.claude/skills/), чтобы вызывать /init-landing-system
# в любом проекте. Копирует весь skill вместе со снимком (reference/system/).
# Перед установкой стоит обновить снимок: scripts/sync_templates.sh.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"   # .claude/skills/init-landing-system
DST="$HOME/.claude/skills/init-landing-system"

if [ ! -d "$SRC/reference/system" ]; then
  echo "✗ снимок reference/system/ отсутствует — сначала запусти scripts/sync_templates.sh"; exit 1
fi

mkdir -p "$(dirname "$DST")"
rm -rf "$DST"
cp -R "$SRC" "$DST"

echo "✓ установлено: $DST"
echo "  теперь в любом проекте доступен skill /init-landing-system"
echo "  (обновляй снимок через sync_templates.sh в эталоне и переустанавливай при изменениях системы)"
