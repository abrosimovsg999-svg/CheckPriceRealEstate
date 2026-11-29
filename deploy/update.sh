#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git pull --ff-only
python3 -m pytest -q || echo "ВНИМАНИЕ: тесты не прошли (или pytest не установлен)"
sudo systemctl restart appraiser-bot.service
echo "Обновлено, бот перезапущен."
