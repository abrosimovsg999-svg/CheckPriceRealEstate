#!/usr/bin/env bash
# Установка на чистый Ubuntu VPS. Запускать из склонированного репозитория обычным пользователем
# (не root и не через sudo): bash deploy/install.sh
# Скрипт сам вызовет sudo только для установки systemd-юнитов.
set -euo pipefail

WITH_LOCAL_BOT_API=0
for arg in "$@"; do
  case "$arg" in
    --with-local-bot-api) WITH_LOCAL_BOT_API=1 ;;
    *) echo "Неизвестный параметр: $arg (есть только --with-local-bot-api)" >&2; exit 1 ;;
  esac
done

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

# Необязательные помощники для редких форматов (не ошибка, если их нет: бот просит ZIP/PDF/JPG)
MISSING_PKGS=()
command -v libreoffice >/dev/null 2>&1 || command -v soffice >/dev/null 2>&1 \
  || MISSING_PKGS+=(libreoffice-writer libreoffice-calc libreoffice-impress)
command -v magick >/dev/null 2>&1 || command -v convert >/dev/null 2>&1 || MISSING_PKGS+=(imagemagick)
command -v heif-convert >/dev/null 2>&1 || MISSING_PKGS+=(libheif-examples)
command -v 7z >/dev/null 2>&1 || command -v 7za >/dev/null 2>&1 || command -v 7zz >/dev/null 2>&1 || MISSING_PKGS+=(p7zip-full)
command -v pdftoppm >/dev/null 2>&1 || MISSING_PKGS+=(poppler-utils)
if [ "${#MISSING_PKGS[@]}" -gt 0 ]; then
  echo "Необязательно: для .doc/.xls/.pptx, HEIC/TIFF, RAR/7z и огромных PDF не хватает: ${MISSING_PKGS[*]}"
  echo "  sudo apt install -y ${MISSING_PKGS[*]}"
  echo "  (без них бот работает: PDF, JPG, PNG, WEBP, DOCX и ZIP открываются штатно)"
fi

# pytest нужен автообновлению: без него оно не применяет новый код
if ! "$PYTHON" -c 'import pytest' 2>/dev/null; then
  echo "pytest не найден — ставлю python3-pytest (нужен автообновлению и deploy/update.sh)…"
  sudo apt-get install -y python3-pytest >/dev/null 2>&1 || echo "Не удалось поставить pytest: sudo apt install python3-pytest" >&2
fi
# git должен ходить в origin без пароля, иначе автообновление не сможет делать fetch
GIT_TERMINAL_PROMPT=0 git -C "$REPO" fetch origin >/dev/null 2>&1 \
  || echo "ВНИМАНИЕ: 'git fetch origin' без ввода пароля не работает — автообновление не получит код (нужен deploy key или сохранённый токен)." >&2

# sudo без пароля ровно для четырёх команд systemctl (перезапуск бота после обновления, проверка, запуск обновления)
case "$RUN_USER" in
  [a-z_]*) ;; *) echo "Неожиданное имя пользователя: $RUN_USER" >&2; exit 1 ;;
esac
case "$RUN_USER" in *[!a-z0-9_-]*) echo "Неожиданное имя пользователя: $RUN_USER" >&2; exit 1 ;; esac
SYSTEMCTL="$(command -v systemctl)"
SYSTEMCTL_REAL="$(readlink -f "$SYSTEMCTL")"
SUDOERS_TMP="$(mktemp)"
{
  echo "# Создано deploy/install.sh. Только эти команды, только для пользователя бота."
  for sc in $(printf '%s\n' "$SYSTEMCTL" "$SYSTEMCTL_REAL" | sort -u); do
    echo "$RUN_USER ALL=(root) NOPASSWD: $sc restart appraiser-bot.service, $sc is-active appraiser-bot.service, $sc status appraiser-bot.service, $sc start appraiser-autoupdate.service"
  done
} > "$SUDOERS_TMP"
if sudo visudo -cf "$SUDOERS_TMP" >/dev/null; then
  sudo install -m 0440 -o root -g root "$SUDOERS_TMP" /etc/sudoers.d/appraiser
else
  echo "Файл sudoers не прошёл visudo -c — не установлен. Автообновление не сможет перезапускать бота." >&2
fi
rm -f "$SUDOERS_TMP"

for f in appraiser-bot.service appraiser-dld.service appraiser-dld.timer appraiser-dld-verify.service appraiser-dld-verify.timer \
         appraiser-autoupdate.service appraiser-autoupdate.timer appraiser-autoupdate.path 'appraiser-notify@.service'; do
  sed -e "s#__REPO__#$REPO#g" -e "s#__USER__#$RUN_USER#g" -e "s#__CLAUDE_DIR__#$CLAUDE_DIR#g" \
      -e "s#__PYTHON__#$PYTHON#g" "$REPO/deploy/$f" | sudo tee "/etc/systemd/system/$f" >/dev/null
done
sudo systemctl daemon-reload
sudo systemctl enable --now appraiser-dld.timer appraiser-dld-verify.timer appraiser-autoupdate.timer appraiser-autoupdate.path
echo "Обновляю сделки DLD всех зданий (может занять несколько минут)…"
sudo systemctl start appraiser-dld.service || echo "Загрузка DLD не удалась — см. journalctl -u appraiser-dld" >&2
echo "Сверяю сохранённые сделки с живым API DLD…"
sudo systemctl start appraiser-dld-verify.service \
  || echo "СВЕРКА С ИСТОЧНИКОМ НЕ ПРОЙДЕНА — см. journalctl -u appraiser-dld-verify; до разбора бота не запускайте." >&2

# Без токена бот сразу завершится, а systemd будет перезапускать его по кругу: не запускаем.
if grep -Eq '^TELEGRAM_BOT_TOKEN=.+' "$REPO/.env"; then
  sudo systemctl enable appraiser-bot.service
  sudo systemctl restart appraiser-bot.service
  echo "Готово. Логи: journalctl -u appraiser-bot -f (или /logs в боте). Автообновление включено (раз в ~10 минут)."
else
  sudo systemctl enable appraiser-bot.service
  echo "TELEGRAM_BOT_TOKEN в .env пуст — бот не запущен."
  echo "Впишите токен и выполните: sudo systemctl restart appraiser-bot"
fi

# --- Файлы больше 20 МБ: локальный Telegram Bot API server (только с флагом --with-local-bot-api)
if [ "$WITH_LOCAL_BOT_API" -eq 1 ]; then
  BOTAPI_DIR="/var/lib/telegram-bot-api"
  BOTAPI_BIN="$(command -v telegram-bot-api || true)"
  if [ -z "$BOTAPI_BIN" ]; then
    cat <<'TXT'
Не найден бинарник telegram-bot-api. Автоматически ничего не ставлю. Два способа:
  1) Собрать из исходников (Ubuntu):
       sudo apt install -y make git zlib1g-dev libssl-dev gperf cmake g++
       git clone --recursive https://github.com/tdlib/telegram-bot-api.git && cd telegram-bot-api
       mkdir build && cd build && cmake -DCMAKE_BUILD_TYPE=Release .. && cmake --build . --target install
     затем запустите этот скрипт с --with-local-bot-api ещё раз.
  2) Docker-образ (вместо systemd-юнита; впишите api_id/api_hash):
       sudo mkdir -p /var/lib/telegram-bot-api && sudo chown "$(id -u):$(id -g)" /var/lib/telegram-bot-api
       docker run -d --name telegram-bot-api --restart always --user "$(id -u):$(id -g)" \
         -p 127.0.0.1:8081:8081 -v /var/lib/telegram-bot-api:/var/lib/telegram-bot-api \
         -e TELEGRAM_API_ID=<api_id> -e TELEGRAM_API_HASH=<api_hash> -e TELEGRAM_LOCAL=1 \
         aiogram/telegram-bot-api:latest
TXT
  elif ! grep -Eq '^TELEGRAM_API_ID=.+' "$REPO/.env" || ! grep -Eq '^TELEGRAM_API_HASH=.+' "$REPO/.env"; then
    echo "Впишите TELEGRAM_API_ID и TELEGRAM_API_HASH в .env (https://my.telegram.org -> API development tools)"
    echo "и запустите скрипт ещё раз с --with-local-bot-api."
  else
    sudo mkdir -p "$BOTAPI_DIR/tmp"
    sudo chown -R "$RUN_USER" "$BOTAPI_DIR"
    sed -e "s#__REPO__#$REPO#g" -e "s#__USER__#$RUN_USER#g" -e "s#__BOTAPI_BIN__#$BOTAPI_BIN#g" \
        -e "s#__BOTAPI_DIR__#$BOTAPI_DIR#g" "$REPO/deploy/telegram-bot-api.service" \
        | sudo tee /etc/systemd/system/telegram-bot-api.service >/dev/null
    sudo systemctl daemon-reload
    sudo systemctl enable --now telegram-bot-api.service
    cat <<TXT
Локальный Bot API запущен на 127.0.0.1:8081. Чтобы бот начал им пользоваться:
  1. ОДИН РАЗ выйдите из облачного API (иначе локальный сервер не получит обновления; повторный вход ~10 минут):
       curl "https://api.telegram.org/bot<ВАШ_ТОКЕН>/logOut"
  2. Впишите в $REPO/.env:
       TELEGRAM_API_BASE=http://127.0.0.1:8081
       TELEGRAM_LOCAL_MODE=1
       TELEGRAM_LOCAL_FILES_DIR=$BOTAPI_DIR
  3. sudo systemctl restart appraiser-bot
TXT
  fi
fi
