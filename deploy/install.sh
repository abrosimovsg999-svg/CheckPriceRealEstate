#!/usr/bin/env bash
# Установка на чистый Ubuntu VPS. Запускать из склонированного репозитория обычным пользователем
# (не root и не через sudo): bash deploy/install.sh
# Скрипт сам вызовет sudo только для установки systemd-юнитов.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ "$(id -u)" -eq 0 ]; then
  echo "Запустите под обычным пользователем, без sudo: бот не должен работать от root," >&2
  echo "а claude и .env должны принадлежать этому пользователю." >&2
  exit 1
fi
RUN_USER="$(id -un)"
case "$REPO" in
  *[!A-Za-z0-9/._-]*) echo "Путь к репозиторию содержит пробелы или спецсимволы: $REPO — перенесите в простой путь." >&2; exit 1 ;;
esac

PYTHON="$(command -v python3 || true)"
[ -n "$PYTHON" ] || { echo "Не найден python3." >&2; exit 1; }
"$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
  || { echo "Нужен python3 >= 3.11 (найден: $("$PYTHON" -V 2>&1))." >&2; exit 1; }

CLAUDE="$(command -v claude || true)"
[ -n "$CLAUDE" ] || { echo "Не найден claude. Установите Claude Code и выполните 'claude' для входа." >&2; exit 1; }
timeout 180 claude -p "ok" --output-format json >/dev/null 2>&1 \
  || { echo "claude не отвечает или не авторизован: запустите 'claude' и войдите." >&2; exit 1; }
CLAUDE_DIR="$(dirname "$CLAUDE")"

if [ ! -f "$REPO/.env" ]; then
  cp "$REPO/.env.example" "$REPO/.env"
  echo "Создан .env — впишите TELEGRAM_BOT_TOKEN и ALLOWED_CHAT_IDS."
fi
chmod 600 "$REPO/.env"
mkdir -p "$REPO/units" "$REPO/log" "$REPO/inbox" "$REPO/data/dld" "$REPO/backup"
chmod 700 "$REPO/inbox" "$REPO/units" "$REPO/log"

for f in appraiser-bot.service appraiser-dld.service appraiser-dld.timer; do
  sed -e "s#__REPO__#$REPO#g" -e "s#__USER__#$RUN_USER#g" -e "s#__CLAUDE_DIR__#$CLAUDE_DIR#g" \
      -e "s#__PYTHON__#$PYTHON#g" "$REPO/deploy/$f" | sudo tee "/etc/systemd/system/$f" >/dev/null
done
sudo systemctl daemon-reload
sudo systemctl enable --now appraiser-dld.timer
echo "Обновляю сделки DLD (может занять несколько минут)…"
sudo systemctl start appraiser-dld.service || echo "Загрузка DLD не удалась — см. journalctl -u appraiser-dld" >&2

# Без токена бот сразу завершится, а systemd будет перезапускать его по кругу: не запускаем.
if grep -Eq '^TELEGRAM_BOT_TOKEN=.+' "$REPO/.env"; then
  sudo systemctl enable appraiser-bot.service
  sudo systemctl restart appraiser-bot.service
  echo "Готово. Логи: journalctl -u appraiser-bot -f"
else
  sudo systemctl enable appraiser-bot.service
  echo "TELEGRAM_BOT_TOKEN в .env пуст — бот не запущен."
  echo "Впишите токен и выполните: sudo systemctl restart appraiser-bot"
fi
