#!/usr/bin/env bash
# Автообновление кода без входа на сервер. Запускает systemd (appraiser-autoupdate.timer, раз в ~10 минут,
# и appraiser-autoupdate.path по команде /update в боте). Работает от пользователя бота, не от root.
# Вся логика (fetch, fast-forward, бэкап и слияние data/dld, pytest, сверка DLD, рестарт, откат, уведомления)
# в appraiser/autoupdate.py: она покрыта тестами. Ветка: AUTOUPDATE_BRANCH в .env или текущая ветка репозитория.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export GIT_TERMINAL_PROMPT=0
exec "${PYTHON:-python3}" -m appraiser.autoupdate
