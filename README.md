# Бот-оценщик недвижимости (Dubai)

Брокер присылает в Telegram Oqood или Title Deed (PDF/фото) и за 1–2 минуты получает предварительный
диапазон цены по реальным сделкам DLD и список того, что дослать для точной оценки.
Первое здание — Burj Khalifa. Правила проекта — в `CLAUDE.md`. Только стандартная библиотека Python 3.11+.

## Деплой (Ubuntu VPS)

1. Создайте бота у @BotFather, скопируйте токен.
2. Установите Python 3.11+ и Claude Code (`claude`), войдите: запустите `claude` один раз.
3. `git clone <repo> && cd CheckPriceRealEstate`
4. `cp .env.example .env` и впишите `TELEGRAM_BOT_TOKEN`.
5. `bash deploy/install.sh` (под обычным пользователем, не root) — проверит python и claude, поставит systemd-юниты.
6. Напишите боту: он ответит вашим chat id. Впишите его в `ALLOWED_CHAT_IDS` в `.env`.
7. `sudo systemctl restart appraiser-bot`
8. Логи: `journalctl -u appraiser-bot -f`. Обновление: `bash deploy/update.sh`.
9. Данные DLD обновляются раз в неделю (`appraiser-dld.timer`); вручную: `python -m appraiser.dld.fetch`.

## Как добавить брокера

Брокер пишет боту любое сообщение и получает свой chat id. Добавьте его в `ALLOWED_CHAT_IDS`
(через запятую) и перезапустите бот. Пока chat id не в списке, бот отвечает только этим сообщением.

## Проверка вручную на 3 сделках

`python -m appraiser.dld.sample --n 3` выводит три случайные сделки из нашей базы. Найдите каждую
в DXB Interact (по номеру/дате/площади) и сверьте цену, площадь, дату. Если хоть одна не совпала — не запускайте.

## Бэктест

`python -m appraiser.backtest` прогоняет метод по прошлым сделкам и пишет `data/calibration.json`;
бот показывает эти цифры в ответе. Метод меняется только если новый вариант лучше (`docs/BACKTEST.md`).

## Без Telegram

```
python -m appraiser.cli --area-sqm 101.82 --bedrooms 1 --unit 4506
python -m appraiser.cli --file doc.pdf
python -m appraiser.cli sold --unit 4506 --price 3100000
python -m appraiser.cli accuracy
```

В боте: `/sold <юнит> <цена>`, `/accuracy`. Сверка реальных цен показывает, насколько можно доверять оценкам.

## Чек-лист перед запуском

- [ ] Данные DLD загружены, свежесть в ответе актуальна
- [ ] 3 сделки сверены с DXB Interact
- [ ] Бэктест выполнен, `data/calibration.json` есть, результат записан в `docs/BACKTEST.md`
- [ ] Прогнаны 3–5 реальных документов брокеров; прочитанные поля проверены глазами
- [ ] Бот запущен не от root, `.env` не в git, `ALLOWED_CHAT_IDS` заполнен
- [ ] В каждом ответе есть дисклеймер, число сделок и период
- [ ] Проверено: при малом числе аналогов бот пишет «данных недостаточно» без цифр
- [ ] Присланные файлы удаляются (`inbox/` пуст после обработки)
- [ ] Брокерам сказано: оценка предварительная, цена объявлений — не сделки

## Тесты

`python -m pytest -q` — без сети и без настоящего `claude`.
