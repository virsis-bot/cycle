#!/usr/bin/env bash
# Глобальная установка. Сначала проверяем весь набор, затем добавляем недостающее.
set -euo pipefail
KIT="$(cd "$(dirname "$0")" && pwd)"
DEST="${HOME:?}/.claude"
cd "$KIT/global"
items=(skills/dev agents/*.md)
for parent in "$DEST/skills" "$DEST/agents"; do
  if [[ -L "$parent" || ( -e "$parent" && ! -d "$parent" ) ]]; then
    echo "Проверь каталог вручную: $parent" >&2
    exit 1
  fi
done
for item in "${items[@]}"; do
  target="$DEST/$item"
  if [[ -L "$target" ]] || { [[ -e "$target" ]] && ! diff -qr "$item" "$target" >/dev/null; }; then
    echo "Конфликт: $target. Сравни версии и перенеси свою копию перед установкой." >&2
    exit 1
  fi
done
mkdir -p "$DEST/skills" "$DEST/agents"
for item in "${items[@]}"; do
  target="$DEST/$item"
  if [[ ! -e "$target" ]]; then
    cp -R "$item" "$target"
    echo "Установлено: $target"
  fi
done
echo "Готово. Для проекта: bash \"$KIT/init-project.sh\""
