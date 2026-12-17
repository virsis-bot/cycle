#!/usr/bin/env bash
# Подключение проекта: запускать ИЗ КОРНЯ проекта.
set -euo pipefail
KIT="$(cd "$(dirname "$0")" && pwd)"
P="$(pwd)"
for path in .claude .claude/hooks .claude/settings.json .gitignore; do
  if [ -L "$path" ]; then echo "Символическая ссылка: $path. Проверь вручную." >&2; exit 1; fi
done
echo "Проект: $P"

same() { [ -f "$1" ] && [ -f "$2" ] && cmp -s "$1" "$2"; }

copy_if_absent() {  # CLAUDE.md, verify.sh — их пишет пользователь, не трогаем
  if [ -e "$P/$1" ] || [ -L "$P/$1" ]; then echo "  пропуск (уже есть): $1"
  else mkdir -p "$(dirname "$P/$1")"; cp "$KIT/project/$1" "$P/$1"; echo "✓ $1"; fi
}

install_hook() {
  local rel="$1"
  local src="$KIT/project/$rel"
  local dst="$P/$rel"
  if [ -L "$dst" ]; then echo "Ссылка: $rel" >&2; exit 1; fi
  if same "$src" "$dst" && { [[ "$rel" == *.py ]] || [ -x "$dst" ]; }; then return 0; fi
  if [ -e "$dst" ]; then echo "! Сохранён локальный $rel. Сравни с $src вручную." >&2; return 0; fi
  cp "$src" "$dst"; chmod +x "$dst"; echo "✓ $rel"
}

copy_if_absent CLAUDE.md
copy_if_absent verify.sh
copy_if_absent stats.sh

mkdir -p "$P/.claude/hooks"
for h in verify-stop.sh guard.sh dev-mode.sh fingerprint.sh guard.py fingerprint.py; do
  install_hook ".claude/hooks/$h"
done

# В связанных деревьях каталог Git-хуков общий. В сторонние каталоги не пишем.
if [ "$(git rev-parse --show-prefix 2>/dev/null || echo outside)" = "" ]; then
  if git config --get core.hooksPath >/dev/null; then
    echo "! Настроен core.hooksPath. Подключи project/git-hooks/pre-push вручную." >&2
  else
    dst="$(git rev-parse --git-path hooks/pre-push)"
    src="$KIT/project/git-hooks/pre-push"
    if [ -e "$dst" ] || [ -L "$dst" ]; then
      if ! same "$src" "$dst" || [ ! -x "$dst" ]; then
        echo "! Сохранён $dst. Подключи проверку Cycle вручную." >&2
      fi
    else
      mkdir -p "$(dirname "$dst")"
      cp "$src" "$dst"
      chmod +x "$dst"
      echo "✓ $dst"
    fi
  fi
else
  echo "! Вне корня Git. Повтори установку в корне после git init." >&2
fi

python3 - "$P/.claude/settings.json" "$KIT/project/.claude/settings.dev-kit.json" <<'PY'
import json, os, sys, tempfile
dst, src = sys.argv[1], sys.argv[2]
cur = json.load(open(dst)) if os.path.exists(dst) else {}
add = json.load(open(src))
hooks = cur.setdefault("hooks", {})
for event, groups in add["hooks"].items():
    current = hooks.setdefault(event, [])
    for group in groups:
        for hook in group["hooks"]:
            if not any(h.get("command") == hook["command"]
                       for g in current for h in g.get("hooks", [])):
                current.append({**group, "hooks": [hook]})
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(dst) or ".")
with os.fdopen(fd, "w") as f:
    json.dump(cur, f, indent=2, ensure_ascii=False)
    f.write("\n")
os.replace(tmp, dst)
print("✓ .claude/settings.json (хуки Stop + PreToolUse + UserPromptSubmit)")
PY

# Служебные файлы — в .gitignore
touch "$P/.gitignore"
for line in ".claude/dev-mode" ".claude/.stop-attempts" ".claude/protect-tests" \
            ".claude/verify.json" ".claude/settings.local.json"; do
  grep -qxF "$line" "$P/.gitignore" || echo "$line" >> "$P/.gitignore"
done
echo "✓ .gitignore"

echo
echo "Осталось: 1) заполнить CLAUDE.md  2) раскомментировать команды в verify.sh"
echo "Проверка: ./verify.sh   Запуск: claude → /dev <задача>"
