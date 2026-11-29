#!/usr/bin/env bash
# Обновление кода на сервере: bash deploy/update.sh (обычным пользователем).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# data/dld/*.csv лежит в git, но на сервере его дополняет таймер. API DLD отдаёт только текущий год,
# поэтому серверный файл — единственная копия прошлых сделок. Сохраняем его, даём git обновить
# файл из репозитория, затем объединяем обе версии (ни одна сделка не теряется).
BACKUP="backup/dld-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP"
cp -p data/dld/*.csv data/dld/*.meta.json "$BACKUP"/ 2>/dev/null || true
git checkout -- data/dld 2>/dev/null || true

OLD_HEAD="$(git rev-parse HEAD)"
restore_data() {
  for f in "$BACKUP"/*.csv; do
    [ -e "$f" ] || continue
    python3 -m appraiser.dld.fetch --building "$(basename "$f" .csv)" --merge-from "$f" \
      || { echo "НЕ УДАЛОСЬ вернуть данные из $f — скопируйте файл в data/dld/ вручную." >&2; return 1; }
  done
}
if ! git pull --ff-only; then
  echo "git pull не удался. Возвращаю данные DLD, бот не перезапущен." >&2
  restore_data || true
  exit 1
fi
restore_data

if python3 -c 'import pytest' 2>/dev/null; then
  if ! python3 -m pytest -q; then
    echo "ТЕСТЫ НЕ ПРОШЛИ — бот НЕ перезапущен и работает на прежнем коде до перезапуска." >&2
    echo "Откат: git reset --hard $OLD_HEAD && bash deploy/update.sh" >&2
    exit 1
  fi
else
  echo "ВНИМАНИЕ: pytest не установлен, тесты пропущены (pip install pytest)."
fi

# Сверка данных с живым API DLD (без сети она не выполнится — тогда это тоже сигнал). Перезапуск бота
# не блокируем: код уже проверен тестами, а проблема данных видна в отчёте; итоговый код выхода — 3.
VERIFY_RC=0
python3 -m appraiser.dld.verify || VERIFY_RC=$?
if [ "$VERIFY_RC" -ne 0 ]; then
  echo "СВЕРКА С ИСТОЧНИКОМ НЕ ПРОЙДЕНА (код $VERIFY_RC): данные в data/dld/ расходятся с API DLD или API недоступен." >&2
  echo "Разберитесь по отчёту выше до того, как бот начнёт отвечать брокерам." >&2
fi

if ! git diff --quiet "$OLD_HEAD" HEAD -- deploy/; then
  echo "Изменились файлы deploy/: выполните bash deploy/install.sh, чтобы обновить systemd-юниты."
fi
sudo systemctl restart appraiser-bot.service
echo "Обновлено, бот перезапущен. Копия данных DLD: $BACKUP"
[ "$VERIFY_RC" -eq 0 ] || exit 3
