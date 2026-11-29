#!/usr/bin/env bash
# Установка на чистый Ubuntu VPS. Запускать из склонированного репозитория: bash deploy/install.sh
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
RUN_USER="${SUDO_USER:-$(id -un)}"
if [ "$RUN_USER" = "root" ]; then
  echo "Запустите под обычным пользователем (не root): бот не должен работать от root." >&2; exit 1
fi
python3 - <<'PY' || { echo "Нужен python3 >= 3.11" >&2; exit 1; }
import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)
PY
command -v claude >/dev/null || { echo "Не найден claude. Установите Claude Code и выполните 'claude' для входа." >&2; exit 1; }
claude -p "ok" --output-format json >/dev/null 2>&1 || { echo "claude не авторизован: запустите 'claude' и войдите." >&2; exit 1; }
[ -f "$REPO/.env" ] || { cp "$REPO/.env.example" "$REPO/.env"; chmod 600 "$REPO/.env"; echo "Создан .env — впишите TELEGRAM_BOT_TOKEN и ALLOWED_CHAT_IDS."; }
mkdir -p "$REPO"/{units,log,inbox,data/dld}
CLAUDE_DIR="$(dirname "$(command -v claude)")"
for f in appraiser-bot.service appraiser-dld.service appraiser-dld.timer; do
  sed -e "s#__REPO__#$REPO#g" -e "s#__USER__#$RUN_USER#g" -e "s#__CLAUDE_DIR__#$CLAUDE_DIR#g" "$REPO/deploy/$f" \
    | sudo tee "/etc/systemd/system/$f" >/dev/null
done
sudo systemctl daemon-reload
sudo systemctl enable --now appraiser-dld.timer
sudo systemctl start appraiser-dld.service || echo "Первая загрузка DLD не удалась — см. journalctl -u appraiser-dld"
sudo systemctl enable --now appraiser-bot.service
echo "Готово. Логи: journalctl -u appraiser-bot -f"
